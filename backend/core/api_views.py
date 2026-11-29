from .http_app import Router, create_session, delete_session
from .database import db
from .services import (
    authenticate_user,
    create_menu_item,
    create_order,
    create_reservation,
    delete_menu_item,
    get_contact_messages,
    get_loyalty_info,
    get_menu_item_by_id,
    get_menu_items,
    get_orders,
    get_reservations,
    register_user,
    save_contact_message,
    update_menu_item,
    update_order_status,
    update_reservation_status,
)


def _require_auth(request):
    if not request.user:
        return 401, {'error': 'Authentication required'}
    return None


def _require_admin(request):
    auth_err = _require_auth(request)
    if auth_err:
        return auth_err
    if not request.user.get('is_staff'):
        return 403, {'error': 'Administrator access required'}
    return None


# ── Health & Root ────────────────────────────────────────────────────────────

def api_root(request):
    return 200, {
        'status': 'ok',
        'app': 'FoodHeaven API',
        'database': db.backend,
        'endpoints': {
            'health': '/api/health',
            'menu': '/api/menu',
            'orders': '/api/orders',
            'reservations': '/api/reservations',
            'auth_login': '/api/auth/login',
            'auth_register': '/api/auth/register',
        }
    }


def api_health(request):
    row = db.fetchone("SELECT 1 AS ok")
    return 200, {
        'status': 'ok',
        'app': 'FoodHeaven API',
        'database': db.backend,
        'db_ok': bool(row)
    }


# ── Authentication ───────────────────────────────────────────────────────────

def api_register(request):
    data = request.json or {}
    try:
        user = register_user(
            username=data.get('username', ''),
            email=data.get('email', ''),
            password=data.get('password', ''),
            full_name=data.get('full_name', '')
        )
        token = create_session(user['id'])
        return 201, {'token': token, 'user': user}
    except Exception as exc:
        return 400, {'error': str(exc)}


def api_login(request):
    data = request.json or {}
    ident = data.get('username') or data.get('email') or ''
    pwd = data.get('password') or ''
    user = authenticate_user(ident, pwd)
    if not user:
        return 401, {'error': 'Invalid username or password.'}
    token = create_session(user['id'])
    return 200, {'token': token, 'user': user}


def api_me(request):
    if not request.user:
        return 401, {'error': 'Not logged in.'}
    return 200, {'user': request.user}


def api_logout(request):
    if request.session_id:
        delete_session(request.session_id)
    return 200, {'message': 'Logged out successfully.'}


# ── Menu Items ───────────────────────────────────────────────────────────────

def api_menu_list(request):
    category = request.query.get('category')
    search = request.query.get('search')
    items = get_menu_items(category=category, search=search)
    return 200, {'items': items, 'count': len(items)}


def api_menu_detail(request, id):
    item = get_menu_item_by_id(id)
    if not item:
        return 404, {'error': 'Menu item not found.'}
    return 200, {'item': item}


# ── Orders ───────────────────────────────────────────────────────────────────

def api_orders(request):
    if request.method == 'POST':
        data = request.json or {}
        try:
            order = create_order(
                customer_name=data.get('customer_name', ''),
                customer_email=data.get('customer_email', ''),
                customer_phone=data.get('customer_phone', ''),
                delivery_address=data.get('delivery_address', ''),
                items=data.get('items', []),
                promo_code=data.get('promo_code', ''),
                special_instructions=data.get('special_instructions', ''),
                payment_method=data.get('payment_method', 'Cash on Delivery'),
                user_id=request.user['id'] if request.user else None
            )
            return 201, {'order': order}
        except Exception as exc:
            return 400, {'error': str(exc)}
    else:
        # GET orders
        user_id = request.user['id'] if request.user else None
        orders = get_orders(user_id=user_id)
        return 200, {'orders': orders}


def api_order_detail(request, id):
    order = db.fetchone("SELECT * FROM orders WHERE id = ?", (id,))
    if not order:
        return 404, {'error': 'Order not found.'}
    order['items'] = db.fetchall("SELECT * FROM order_items WHERE order_id = ?", (id,))
    return 200, {'order': order}


# ── Reservations ─────────────────────────────────────────────────────────────

def api_reservations(request):
    if request.method == 'POST':
        data = request.json or {}
        try:
            res = create_reservation(
                customer_name=data.get('customer_name', ''),
                phone_number=data.get('phone_number', ''),
                email=data.get('email', ''),
                reservation_date=data.get('reservation_date', ''),
                reservation_time=data.get('reservation_time', '19:00'),
                party_size=data.get('party_size', 2),
                special_requests=data.get('special_requests', ''),
                is_premium=bool(data.get('is_premium', False))
            )
            return 201, {'reservation': res}
        except Exception as exc:
            return 400, {'error': str(exc)}
    else:
        reservations = get_reservations()
        return 200, {'reservations': reservations}


# ── Contact ──────────────────────────────────────────────────────────────────

def api_contact(request):
    data = request.json or {}
    try:
        save_contact_message(
            full_name=data.get('full_name', ''),
            email=data.get('email', ''),
            phone_number=data.get('phone_number', ''),
            message=data.get('message', '')
        )
        return 201, {'message': 'Message sent successfully.'}
    except Exception as exc:
        return 400, {'error': str(exc)}


# ── Loyalty ──────────────────────────────────────────────────────────────────

def api_loyalty(request):
    err = _require_auth(request)
    if err:
        return err
    info = get_loyalty_info(request.user['id'])
    return 200, {'loyalty': info}


# ── Admin Operations ─────────────────────────────────────────────────────────

def api_admin_dashboard(request):
    err = _require_admin(request)
    if err:
        return err

    total_orders = db.fetchone("SELECT COUNT(*) as c FROM orders")['c']
    total_rev = db.fetchone("SELECT COALESCE(SUM(total), 0) as s FROM orders WHERE status != 'Cancelled'")['s']
    total_reservations = db.fetchone("SELECT COUNT(*) as c FROM reservations")['c']
    total_users = db.fetchone("SELECT COUNT(*) as c FROM users")['c']
    total_items = db.fetchone("SELECT COUNT(*) as c FROM menu_items")['c']
    recent_orders = get_orders(limit=5)
    recent_reservations = get_reservations(limit=5)

    return 200, {
        'stats': {
            'total_orders': total_orders,
            'total_revenue': round(float(total_rev), 2),
            'total_reservations': total_reservations,
            'total_users': total_users,
            'total_menu_items': total_items,
        },
        'recent_orders': recent_orders,
        'recent_reservations': recent_reservations,
    }


def api_admin_menu_create(request):
    err = _require_admin(request)
    if err:
        return err
    data = request.json or {}
    item = create_menu_item(
        name=data.get('name', ''),
        description=data.get('description', ''),
        price=data.get('price', 0),
        category=data.get('category', 'Mains'),
        image_url=data.get('image_url', ''),
        rating=data.get('rating', 4.5),
        is_available=bool(data.get('is_available', True))
    )
    return 201, {'item': item}


def api_admin_menu_update(request, id):
    err = _require_admin(request)
    if err:
        return err
    data = request.json or {}
    item = update_menu_item(
        item_id=id,
        name=data.get('name', ''),
        description=data.get('description', ''),
        price=data.get('price', 0),
        category=data.get('category', 'Mains'),
        image_url=data.get('image_url', ''),
        is_available=bool(data.get('is_available', True))
    )
    return 200, {'item': item}


def api_admin_menu_delete(request, id):
    err = _require_admin(request)
    if err:
        return err
    delete_menu_item(id)
    return 200, {'message': 'Deleted successfully.'}


def api_admin_order_status(request, id):
    err = _require_admin(request)
    if err:
        return err
    data = request.json or {}
    new_status = data.get('status', 'Preparing')
    order = update_order_status(id, new_status)
    return 200, {'order': order}


def api_admin_reservation_status(request, id):
    err = _require_admin(request)
    if err:
        return err
    data = request.json or {}
    new_status = data.get('status', 'Completed')
    res = update_reservation_status(id, new_status)
    return 200, {'reservation': res}


def api_admin_messages(request):
    err = _require_admin(request)
    if err:
        return err
    messages = get_contact_messages()
    return 200, {'messages': messages}


def api_admin_user_create(request):
    err = _require_admin(request)
    if err:
        return err
    data = request.json or {}
    try:
        user = register_user(
            username=data.get('username', ''),
            email=data.get('email', ''),
            password=data.get('password', ''),
            full_name=data.get('full_name', ''),
            is_staff=bool(data.get('is_staff', True)),
        )
        return 201, {'user': user}
    except Exception as exc:
        return 400, {'error': str(exc)}


# ── Register Router Endpoints ────────────────────────────────────────────────

Router.add('GET', '/', api_root)
Router.add('GET', '/api/health', api_health)

Router.add('POST', '/api/auth/register', api_register)
Router.add('POST', '/api/auth/login', api_login)
Router.add('GET', '/api/auth/me', api_me)
Router.add('POST', '/api/auth/logout', api_logout)

Router.add('GET', '/api/menu', api_menu_list)
Router.add('GET', '/api/menu/<int:id>', api_menu_detail)

Router.add('POST', '/api/orders', api_orders)
Router.add('GET', '/api/orders', api_orders)
Router.add('GET', '/api/orders/<int:id>', api_order_detail)

Router.add('POST', '/api/reservations', api_reservations)
Router.add('GET', '/api/reservations', api_reservations)

Router.add('POST', '/api/contact', api_contact)
Router.add('GET', '/api/loyalty', api_loyalty)

Router.add('GET', '/api/admin/dashboard', api_admin_dashboard)
Router.add('POST', '/api/admin/menu', api_admin_menu_create)
Router.add('PUT', '/api/admin/menu/<int:id>', api_admin_menu_update)
Router.add('DELETE', '/api/admin/menu/<int:id>', api_admin_menu_delete)
Router.add('PUT', '/api/admin/orders/<int:id>/status', api_admin_order_status)
Router.add('PUT', '/api/admin/reservations/<int:id>/status', api_admin_reservation_status)
Router.add('GET', '/api/admin/messages', api_admin_messages)
Router.add('POST', '/api/admin/users', api_admin_user_create)
