-- FoodHeaven Initial Seed Data for Supabase PostgreSQL

-- Seed Menu Items
INSERT INTO menu_items (name, description, price, category, image_url, rating, review_count, is_available) VALUES
-- Starters
('Garlic Bread Supreme', 'Toasted baguette slices topped with rich garlic butter and melted mozzarella cheese.', 5.99, 'Starters', '/images/garlic_bread.jpg', 4.6, 120, TRUE),
('Crispy Spring Rolls', 'Crispy golden rolls filled with spiced vegetables, served with a sweet chili dip.', 6.99, 'Starters', 'https://images.unsplash.com/photo-1534422298391-e4f8c172dddb?w=800&q=80', 4.2, 85, TRUE),
('Spicy Chicken Wings', 'Juicy chicken wings tossed in our signature spicy buffalo sauce.', 9.99, 'Starters', 'https://images.unsplash.com/photo-1527477396000-e27163b481c2?w=800&q=80', 4.8, 310, TRUE),

-- Mains
('Zinger Burger', 'Crispy fried chicken fillet topped with lettuce, mayo, and cheese in a seeded bun.', 11.99, 'Mains', 'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=800&q=80', 4.7, 450, TRUE),
('Grilled Chicken Steak', 'Juicy grilled chicken breast served with steamed vegetables and mashed potatoes.', 18.99, 'Mains', 'https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=800&q=80', 4.5, 200, TRUE),
('Margherita Pizza', 'Classic tomato base topped with fresh mozzarella and basil leaves.', 11.99, 'Mains', 'https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=800&q=80', 4.3, 150, TRUE),
('Spaghetti Carbonara', 'Traditional Italian pasta with pancetta, egg, and parmesan cheese sauce.', 14.99, 'Mains', 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=800&q=80', 4.6, 180, TRUE),
('Pan-Seared Salmon', 'Atlantic salmon with lemon butter sauce and grilled asparagus.', 28.00, 'Mains', 'https://images.unsplash.com/photo-1560717845-968823efbee1?w=800&q=80', 4.9, 130, TRUE),
('Truffle Risotto', 'Creamy arborio rice with fresh black truffles and parmesan crisp.', 24.00, 'Mains', 'https://images.unsplash.com/photo-1476124369491-e7addf5db371?w=800&q=80', 4.7, 210, TRUE),

-- Desi
('Chicken Biryani', 'Aromatic basmati rice cooked with spiced chicken and herbs.', 13.99, 'Desi', '/images/biryani.jpg', 4.8, 550, TRUE),
('Mutton Karahi', 'Tender mutton cooked in a wok with tomatoes and spices.', 17.99, 'Desi', '/images/karahi.jpg', 4.7, 340, TRUE),
('Butter Chicken', 'Chicken simmered in a creamy butter tomato sauce.', 15.99, 'Desi', '/images/butter_chicken.jpg', 4.9, 600, TRUE),

-- BBQ
('Afghan Lamb Chops', 'Tender lamb chops marinated in Afghan spices and char-grilled.', 24.99, 'BBQ', '/images/bbq/bbq_lamb_chops.jpg', 4.9, 150, TRUE),
('Chapli Kabab', 'Peshawari style minced meat patty with herbs and spices.', 12.99, 'BBQ', '/images/bbq/bbq_chapli_kabab.jpg', 4.9, 210, TRUE),
('Chicken Malai Boti', 'Creamy chicken chunks marinated in cream and mild spices.', 13.99, 'BBQ', '/images/bbq/bbq_malai_boti.jpg', 4.8, 180, TRUE),
('Chicken Tikka', 'Spicy grilled chicken leg quarter.', 8.99, 'BBQ', '/images/bbq/bbq_tikka_leg.jpg', 4.6, 300, TRUE),
('Seekh Kabab (Beef)', 'Minced beef skewers with traditional spices.', 10.99, 'BBQ', '/images/bbq/bbq_seekh_beef.jpg', 4.7, 250, TRUE),
('Tandoori Platter', 'A mix of tikka, seekh, and malai boti.', 35.99, 'BBQ', '/images/bbq/bbq_platter.jpg', 4.9, 450, TRUE),

-- Healthy
('Chicken Caesar Salad', 'Fresh romaine lettuce, croutons, parmesan, and grilled chicken.', 11.99, 'Healthy', 'https://images.unsplash.com/photo-1550304943-4f24f54ddde9?w=800&q=80', 4.4, 90, TRUE),
('Quinoa Power Bowl', 'Nutrient-packed quinoa with roasted veggies.', 13.99, 'Healthy', 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=800&q=80', 4.8, 120, TRUE),

-- Desserts & Drinks
('Triple Chocolate Cake', 'Decadent chocolate cake layers with fudge frosting.', 6.99, 'Desserts', '/images/choc_cake.jpg', 4.9, 440, TRUE),
('Classic Tiramisu', 'Coffee-soaked ladyfingers layered with mascarpone cream.', 7.99, 'Desserts', '/images/tiramisu.jpg', 4.7, 190, TRUE),
('Mint Lemonade', 'Fresh squeezed lemon juice with crushed mint leaves and ice.', 4.50, 'Drinks', '/images/mint_lemonade.jpg', 4.8, 300, TRUE),
('Mango Lassi', 'Traditional sweet mango and yogurt blended drink.', 5.00, 'Drinks', '/images/mango_lassi.jpg', 4.9, 280, TRUE);
