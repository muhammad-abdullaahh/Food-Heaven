import hashlib
import hmac
import os
import random
import secrets
import string
from .database import db

PBKDF2_ITERATIONS = 100_000


def hash_password(password):
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(password, stored_hash):
    if not stored_hash or not stored_hash.startswith('pbkdf2_sha256$'):
        return False
    parts = stored_hash.split('$')
    if len(parts) != 4:
        return False
    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
    except (ValueError, TypeError):
        return False
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)
    return hmac.compare_digest(dk, expected)


# ── Auth & Users ─────────────────────────────────────────────────────────────

def register_user(username, email, password, full_name='', is_staff=False):
    username = username.strip()
    email = email.strip().lower()
    if not username or not email or not password:
        raise ValueError("Username, email, and password are required.")
    
    existing = db.fetchone("SELECT id FROM users WHERE username = ? OR email = ?", (username, email))
    if existing:
        raise ValueError("Username or email already exists.")
    
    pw_hash = hash_password(password)
    db.execute(
        "INSERT INTO users (username, email, password_hash, full_name, is_staff, is_active) VALUES (?, ?, ?, ?, ?, ?)",
        (username, email, pw_hash, full_name, bool(is_staff), True)
    )
    user = db.fetchone("SELECT id, username, email, full_name, is_staff, is_active FROM users WHERE username = ?", (username,))
    if user:
        user['is_staff'] = bool(user.get('is_staff', False))
    
    # Initialize loyalty points
    db.execute("INSERT INTO loyalty_points (user_id, points, tier) VALUES (?, 50, 'Silver')", (user['id'],))
    return user


def authenticate_user(username_or_email, password):
    ident = username_or_email.strip().lower()
    user = db.fetchone("SELECT * FROM users WHERE LOWER(username) = ? OR LOWER(email) = ?", (ident, ident))
    if not user:
        return None
    if not verify_password(password, user['password_hash']):
        return None
    if not user.get('is_active', True):
        return None
    return {
        'id': user['id'],
        'username': user['username'],
        'email': user['email'],
        'full_name': user.get('full_name', ''),
        'is_staff': bool(user.get('is_staff', False)),
    }


def get_user_by_id(user_id):
    user = db.fetchone("SELECT id, username, email, full_name, is_staff, is_active FROM users WHERE id = ?", (user_id,))
    if user:
        user['is_staff'] = bool(user.get('is_staff', False))
    return user


def ensure_admin():
    admin_user = os.environ.get('FOODHEAVEN_ADMIN_USERNAME', 'admin').strip() or 'admin'
    admin_pass = os.environ.get('FOODHEAVEN_ADMIN_PASSWORD', 'AdminPass123!').strip() or 'AdminPass123!'
    admin_email = os.environ.get('FOODHEAVEN_ADMIN_EMAIL', 'admin@foodheaven.com').strip() or 'admin@foodheaven.com'

    existing = db.fetchone("SELECT id FROM users WHERE is_staff = ? LIMIT 1", (True,))
    if not existing:
        pw_hash = hash_password(admin_pass)
        db.execute(
            "INSERT INTO users (username, email, password_hash, full_name, is_staff, is_active) VALUES (?, ?, ?, ?, ?, ?)",
            (admin_user, admin_email, pw_hash, 'Executive Chef Admin', True, True)
        )


# ── Menu Items ───────────────────────────────────────────────────────────────

def get_menu_items(category=None, search=None, only_available=True):
    sql = "SELECT * FROM menu_items WHERE 1=1"
    params = []
    if only_available:
        sql += " AND is_available = ?"
        params.append(True)
    if category and category.lower() != 'all':
        sql += " AND LOWER(category) = ?"
        params.append(category.strip().lower())
    if search:
        sql += " AND (name LIKE ? OR description LIKE ?)"
        like = f"%{search.strip()}%"
        params.extend([like, like])
    sql += " ORDER BY id ASC"
    return db.fetchall(sql, params)


def get_menu_item_by_id(item_id):
    return db.fetchone("SELECT * FROM menu_items WHERE id = ?", (item_id,))


def create_menu_item(name, description, price, category, image_url='', rating=4.5, is_available=True):
    db.execute(
        "INSERT INTO menu_items (name, description, price, category, image_url, rating, review_count, is_available) VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
        (name.strip(), description.strip(), float(price), category.strip(), image_url.strip(), float(rating), is_available)
    )
    return db.fetchone("SELECT * FROM menu_items WHERE name = ? ORDER BY id DESC LIMIT 1", (name.strip(),))


def update_menu_item(item_id, name, description, price, category, image_url='', is_available=True):
    db.execute(
        "UPDATE menu_items SET name = ?, description = ?, price = ?, category = ?, image_url = ?, is_available = ? WHERE id = ?",
        (name.strip(), description.strip(), float(price), category.strip(), image_url.strip(), is_available, item_id)
    )
    return get_menu_item_by_id(item_id)


def delete_menu_item(item_id):
    db.execute("DELETE FROM menu_items WHERE id = ?", (item_id,))
    return True


# ── Orders & Checkout ────────────────────────────────────────────────────────

def create_order(customer_name, customer_email, customer_phone, delivery_address, items, promo_code='', special_instructions='', payment_method='Cash on Delivery', user_id=None):
    if not items or not isinstance(items, list):
        raise ValueError("Order must contain at least one item.")
    
    subtotal = 0.0
    processed_items = []
    for item in items:
        m_id = item.get('id') or item.get('menu_item_id')
        qty = int(item.get('quantity', 1))
        if qty <= 0:
            continue
        menu_item = get_menu_item_by_id(m_id)
        if not menu_item:
            continue
        p = float(menu_item['price'])
        subtotal += p * qty
        processed_items.append({
            'menu_item_id': menu_item['id'],
            'item_name': menu_item['name'],
            'price': p,
            'quantity': qty,
            'customization': item.get('customization', '')
        })

    if not processed_items:
        raise ValueError("No valid menu items in cart.")

    delivery_fee = 5.0
    discount = 0.0
    if promo_code and promo_code.strip().upper() == 'SAVE10':
        discount = round(subtotal * 0.10, 2)
    
    tax = round(subtotal * 0.05, 2)
    total = round(subtotal + delivery_fee + tax - discount, 2)
    
    order_number = f"FH-{''.join(secrets.choice(string.digits) for _ in range(6))}"
    
    db.execute(
        """
        INSERT INTO orders (
            order_number, customer_name, customer_email, customer_phone, delivery_address,
            subtotal, delivery_fee, discount, tax, total, status, promo_code, special_instructions,
            payment_method, user_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?, ?, ?)
        """,
        (order_number, customer_name, customer_email, customer_phone, delivery_address,
         subtotal, delivery_fee, discount, tax, total, promo_code, special_instructions, payment_method, user_id)
    )
    
    order = db.fetchone("SELECT * FROM orders WHERE order_number = ?", (order_number,))
    order_id = order['id']
    
    for it in processed_items:
        db.execute(
            "INSERT INTO order_items (order_id, menu_item_id, item_name, price, quantity, customization) VALUES (?, ?, ?, ?, ?, ?)",
            (order_id, it['menu_item_id'], it['item_name'], it['price'], it['quantity'], it['customization'])
        )

    # Award loyalty points if user logged in
    if user_id:
        points_earned = int(total)
        db.execute("UPDATE loyalty_points SET points = points + ? WHERE user_id = ?", (points_earned, user_id))

    order['items'] = processed_items
    return order


def get_orders(user_id=None, limit=50):
    if user_id:
        orders = db.fetchall("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, limit))
    else:
        orders = db.fetchall("SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,))
    
    for o in orders:
        o['items'] = db.fetchall("SELECT * FROM order_items WHERE order_id = ?", (o['id'],))
    return orders


def get_order_by_number(order_number):
    order = db.fetchone("SELECT * FROM orders WHERE order_number = ?", (order_number,))
    if order:
        order['items'] = db.fetchall("SELECT * FROM order_items WHERE order_id = ?", (order['id'],))
    return order


def update_order_status(order_id, status):
    db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    return db.fetchone("SELECT * FROM orders WHERE id = ?", (order_id,))


# ── Reservations ─────────────────────────────────────────────────────────────

def create_reservation(customer_name, phone_number, email, reservation_date, reservation_time, party_size, special_requests='', is_premium=False):
    party_size = int(party_size)
    table_num = f"T-{random.randint(1, 25)}"
    est_cost = 50.0 * party_size if is_premium else 25.0 * party_size

    db.execute(
        """
        INSERT INTO reservations (
            customer_name, phone_number, email, reservation_date, reservation_time,
            party_size, table_number, reservation_type, special_requests, status,
            is_premium_table, estimated_cost
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Confirmed', ?, ?)
        """,
        (customer_name, phone_number, email, str(reservation_date), str(reservation_time),
         party_size, table_num, 'Premium' if is_premium else 'Standard', special_requests,
         is_premium, est_cost)
    )
    return db.fetchone("SELECT * FROM reservations WHERE customer_name = ? ORDER BY id DESC LIMIT 1", (customer_name,))


def get_reservations(limit=50):
    return db.fetchall("SELECT * FROM reservations ORDER BY reservation_date DESC, reservation_time DESC LIMIT ?", (limit,))


def update_reservation_status(res_id, status):
    db.execute("UPDATE reservations SET status = ? WHERE id = ?", (status, res_id))
    return db.fetchone("SELECT * FROM reservations WHERE id = ?", (res_id,))


# ── Contact Messages ─────────────────────────────────────────────────────────

def save_contact_message(full_name, email, phone_number, message):
    db.execute(
        "INSERT INTO contact_messages (full_name, email, phone_number, message) VALUES (?, ?, ?, ?)",
        (full_name.strip(), email.strip(), phone_number.strip(), message.strip())
    )
    return True


def get_contact_messages(limit=50):
    return db.fetchall("SELECT * FROM contact_messages ORDER BY id DESC LIMIT ?", (limit,))


# ── Loyalty ──────────────────────────────────────────────────────────────────

def get_loyalty_info(user_id):
    info = db.fetchone("SELECT * FROM loyalty_points WHERE user_id = ?", (user_id,))
    if not info:
        db.execute("INSERT INTO loyalty_points (user_id, points, tier) VALUES (?, 50, 'Silver')", (user_id,))
        info = db.fetchone("SELECT * FROM loyalty_points WHERE user_id = ?", (user_id,))
    return info


# ── Auto Seed ────────────────────────────────────────────────────────────────

def ensure_seed_data():
    ensure_admin()
    count = db.fetchone("SELECT COUNT(*) as c FROM menu_items")
    if count and count['c'] > 0:
        return

    items = [
        ('Garlic Bread Supreme', 'Toasted baguette slices topped with rich garlic butter and melted mozzarella cheese.', 5.99, 'Starters', '/images/garlic_bread.jpg', 4.6),
        ('Crispy Spring Rolls', 'Crispy golden rolls filled with spiced vegetables, served with a sweet chili dip.', 6.99, 'Starters', 'https://images.unsplash.com/photo-1534422298391-e4f8c172dddb?w=800&q=80', 4.2),
        ('Spicy Chicken Wings', 'Juicy chicken wings tossed in our signature spicy buffalo sauce.', 9.99, 'Starters', 'https://images.unsplash.com/photo-1527477396000-e27163b481c2?w=800&q=80', 4.8),
        ('Zinger Burger', 'Crispy fried chicken fillet topped with lettuce, mayo, and cheese in a seeded bun.', 11.99, 'Mains', 'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=800&q=80', 4.7),
        ('Grilled Chicken Steak', 'Juicy grilled chicken breast served with steamed vegetables and mashed potatoes.', 18.99, 'Mains', 'https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=800&q=80', 4.5),
        ('Margherita Pizza', 'Classic tomato base topped with fresh mozzarella and basil leaves.', 11.99, 'Mains', 'https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=800&q=80', 4.3),
        ('Spaghetti Carbonara', 'Traditional Italian pasta with pancetta, egg, and parmesan cheese sauce.', 14.99, 'Mains', 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=800&q=80', 4.6),
        ('Pan-Seared Salmon', 'Atlantic salmon with lemon butter sauce and grilled asparagus.', 28.00, 'Mains', 'https://images.unsplash.com/photo-1560717845-968823efbee1?w=800&q=80', 4.9),
        ('Chicken Biryani', 'Aromatic basmati rice cooked with spiced chicken and herbs.', 13.99, 'Desi', '/images/biryani.jpg', 4.8),
        ('Mutton Karahi', 'Tender mutton cooked in a wok with tomatoes and spices.', 17.99, 'Desi', '/images/karahi.jpg', 4.7),
        ('Butter Chicken', 'Chicken simmered in a creamy butter tomato sauce.', 15.99, 'Desi', '/images/butter_chicken.jpg', 4.9),
        ('Afghan Lamb Chops', 'Tender lamb chops marinated in Afghan spices and char-grilled.', 24.99, 'BBQ', '/images/bbq/bbq_lamb_chops.jpg', 4.9),
        ('Chapli Kabab', 'Peshawari style minced meat patty with herbs and spices.', 12.99, 'BBQ', '/images/bbq/bbq_chapli_kabab.jpg', 4.9),
        ('Chicken Malai Boti', 'Creamy chicken chunks marinated in cream and mild spices.', 13.99, 'BBQ', '/images/bbq/bbq_malai_boti.jpg', 4.8),
        ('Chicken Tikka', 'Spicy grilled chicken leg quarter.', 8.99, 'BBQ', '/images/bbq/bbq_tikka_leg.jpg', 4.6),
        ('Chicken Caesar Salad', 'Fresh romaine lettuce, croutons, parmesan, and grilled chicken.', 11.99, 'Healthy', 'https://images.unsplash.com/photo-1550304943-4f24f54ddde9?w=800&q=80', 4.4),
        ('Quinoa Power Bowl', 'Nutrient-packed quinoa with roasted veggies.', 13.99, 'Healthy', 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=800&q=80', 4.8),
        ('Triple Chocolate Cake', 'Decadent chocolate cake layers with fudge frosting.', 6.99, 'Desserts', '/images/choc_cake.jpg', 4.9),
        ('Classic Tiramisu', 'Coffee-soaked ladyfingers layered with mascarpone cream.', 7.99, 'Desserts', '/images/tiramisu.jpg', 4.7),
        ('Mint Lemonade', 'Fresh squeezed lemon juice with crushed mint leaves and ice.', 4.50, 'Drinks', '/images/mint_lemonade.jpg', 4.8),
    ]
    for it in items:
        if not db.fetchone("SELECT id FROM menu_items WHERE name = ?", (it[0],)):
            db.execute(
                "INSERT INTO menu_items (name, description, price, category, image_url, rating, review_count, is_available) VALUES (?, ?, ?, ?, ?, ?, 50, ?)",
                (it[0], it[1], it[2], it[3], it[4], it[5], True)
            )
