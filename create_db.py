from app import app
from models import db, User, Order, OrderItem, WasteLog, MenuItem, Ingredient, Branch, Supplier, PurchaseOrder, PurchaseOrderItem, MenuItemIngredient
from werkzeug.security import generate_password_hash
from datetime import datetime, date, timedelta
import json
import random

with app.app_context():
    db.drop_all()
    db.create_all()

    # ─── BRANCHES ────────────────────────────────────────────────────────────────
    branches = [
        Branch(branch_name='College Park', street_address='3711 Campus Dr',
               city='College Park', state='MD', zip_code='20740',
               area_code='301', phone_number='555-0101'),
        Branch(branch_name='Rockville', street_address='5 Dawson Ave',
               city='Rockville', state='MD', zip_code='20850',
               area_code='301', phone_number='555-0102'),
    ]
    for b in branches:
        db.session.add(b)
    db.session.commit()

    cp = Branch.query.filter_by(branch_name='College Park').first()
    rv = Branch.query.filter_by(branch_name='Rockville').first()

    # ─── USERS ───────────────────────────────────────────────────────────────────
    users = [
        {'first_name': 'Alice',  'last_name': 'Johnson', 'email': 'alice.cp@class520.com',  'username': 'cp_employee', 'password': '123', 'role': 'employee', 'branch_id': cp.branch_id},
        {'first_name': 'Carol',  'last_name': 'White',   'email': 'carol.cp@class520.com',  'username': 'cp_manager', 'password': '123', 'role': 'manager',  'branch_id': cp.branch_id},
        {'first_name': 'Eva',    'last_name': 'Davis',   'email': 'eva.rv@class520.com',    'username': 'rv_employee', 'password': '123', 'role': 'employee', 'branch_id': rv.branch_id},
        {'first_name': 'Grace',  'last_name': 'Kim',     'email': 'grace.rv@class520.com',  'username': 'rv_manager', 'password': '123', 'role': 'manager',  'branch_id': rv.branch_id},
        {'first_name': 'Owner',  'last_name': 'Swift',   'email': 'owner@class520.com',     'username': 'owner',      'password': '123', 'role': 'owner',    'branch_id': cp.branch_id},
        {'first_name': 'CP',     'last_name': 'Online',  'email': 'cponline@class520.com',  'username': 'CPOnline',   'password': '123', 'role': 'employee', 'branch_id': cp.branch_id},
        {'first_name': 'RV',     'last_name': 'Online',  'email': 'rvonline@class520.com',  'username': 'RVOnline',   'password': '123', 'role': 'employee', 'branch_id': rv.branch_id},
    ]
    for u in users:
        db.session.add(User(
            first_name=u['first_name'], last_name=u['last_name'],
            email=u['email'], username=u['username'],
            password=generate_password_hash(u['password'], method='pbkdf2:sha256'),
            role=u['role'], branch_id=u['branch_id']
        ))
    db.session.commit()

    cp_online = User.query.filter_by(username='CPOnline').first()
    rv_online = User.query.filter_by(username='RVOnline').first()

    # ─── MENU ITEMS ──────────────────────────────────────────────────────────────
    menu_items_data = [
        # Ice Creams
        MenuItem(name="Reese's Blast",      category='ice_cream', price=7.61, description='Peanut butter, nutter butter, chocolate syrup, vanilla base.',   image_filename='reeses_blast.png'),
        MenuItem(name='Monkey Business',    category='ice_cream', price=7.61, description='Banana, nutella, vanilla base.',                                  image_filename='monkey_business.png'),
        MenuItem(name='Oreo Secret',        category='ice_cream', price=7.61, description='Original Oreo OR mint Oreo, vanilla base.',                       image_filename='oreo_secret.png'),
        MenuItem(name='Thai-Tanic',         category='ice_cream', price=7.61, description='Nilla wafer, condensed milk, thai-tea base.',                     image_filename='thai_tanic.png'),
        MenuItem(name='Strawberry Lady',    category='ice_cream', price=7.61, description='Strawberry, graham cracker, vanilla base.',                       image_filename='strawberry_lady.png'),
        MenuItem(name='Red Sun',            category='ice_cream', price=7.61, description='Red bean, condensed milk, matcha base.',                          image_filename='red_sun.png'),
        MenuItem(name="S'mores Galore",     category='ice_cream', price=7.61, description='Graham cracker, chocolate syrup, chocolate base.',                image_filename='smores_galore.png'),
        MenuItem(name='Rainbow Roll',       category='ice_cream', price=7.61, description='Fruity pebbles, sprinkles, vanilla base.',                        image_filename='rainbow_roll.png'),
        MenuItem(name='Mad Mango',          category='ice_cream', price=7.61, description='Mango, strawberry, vanilla base.',                                image_filename='mad_mango.png'),
        MenuItem(name='Morning Latte',      category='ice_cream', price=7.61, description='Chocolate chip cookie, condensed milk, coffee base.',             image_filename='morning_latte.png'),
        MenuItem(name='Green Supergiant',   category='ice_cream', price=7.61, description='Strawberry, matcha base.',                                        image_filename='green_supergiant.png'),
        MenuItem(name='Trip to Hawaii',     category='ice_cream', price=7.61, description='Mango, pineapple, coconut flakes, vanilla base.',                 image_filename='trip_to_hawaii.png'),
        MenuItem(name='Miss Lychee',        category='ice_cream', price=7.61, description='Lychee, lychee syrup, vanilla base.',                             image_filename='miss_lychee.png'),
        MenuItem(name='My Dew',             category='ice_cream', price=7.61, description='Honeydew, graham cracker, vanilla base.',                         image_filename='my_dew.png'),
        MenuItem(name='Mango Tango',        category='ice_cream', price=7.61, description='Mango, taro, vanilla base.',                                      image_filename='mango_tango.png'),
        # Yogurt Drinks
        MenuItem(name='Passionfruit Yogurt', category='drink', drink_type='yogurt', price=6.25, description='Refreshing passionfruit yogurt drink.',         image_filename='passionfruit_yogurt.png'),
        MenuItem(name='Mango Yogurt',        category='drink', drink_type='yogurt', price=6.25, description='Creamy mango yogurt drink.',                    image_filename='mango_yogurt.png'),
        MenuItem(name='Strawberry Yogurt',   category='drink', drink_type='yogurt', price=6.25, description='Fresh strawberry yogurt drink.',                image_filename='strawberry_yogurt.png'),
        MenuItem(name='Rose Yogurt',         category='drink', drink_type='yogurt', price=6.25, description='Floral rose yogurt drink.',                     image_filename='rose_yogurt.png'),
        # Milk Teas
        MenuItem(name='Earl Grey Milk Tea',     category='drink', drink_type='milk_tea', price=6.25, description='Classic earl grey with creamy milk tea.',  image_filename='earl_grey_milk_tea.png'),
        MenuItem(name='Jasmine Green Milk Tea', category='drink', drink_type='milk_tea', price=6.25, description='Fragrant jasmine green tea with milk.',    image_filename='jasmine_green_milk_tea.png'),
        MenuItem(name='Oolong Milk Tea',        category='drink', drink_type='milk_tea', price=6.25, description='Smooth oolong tea with creamy milk.',      image_filename='oolong_milk_tea.png'),
        MenuItem(name='Thai Milk Tea',          category='drink', drink_type='milk_tea', price=6.25, description='Classic Thai tea with condensed milk.',    image_filename='thai_milk_tea.png'),
        MenuItem(name='Taro Milk Tea',          category='drink', drink_type='milk_tea', price=6.25, description='Sweet taro flavored milk tea.',            image_filename='taro_milk_tea.png'),
        MenuItem(name='Matcha Milk Tea',        category='drink', drink_type='milk_tea', price=6.25, description='Rich matcha green tea with milk.',         image_filename='matcha_milk_tea.png'),
        MenuItem(name='Strawberry Milk Tea',    category='drink', drink_type='milk_tea', price=6.25, description='Fresh strawberry flavored milk tea.',      image_filename='strawberry_milk_tea.png'),
        MenuItem(name='Honeydew Milk Tea',      category='drink', drink_type='milk_tea', price=6.25, description='Sweet honeydew flavored milk tea.',        image_filename='honeydew_milk_tea.png'),
        MenuItem(name='Mango Milk Tea',         category='drink', drink_type='milk_tea', price=6.25, description='Tropical mango flavored milk tea.',        image_filename='mango_milk_tea.png'),
        MenuItem(name='Coconut Milk Tea',       category='drink', drink_type='milk_tea', price=6.25, description='Creamy coconut flavored milk tea.',        image_filename='coconut_milk_tea.png'),
        # Fruit Teas
        MenuItem(name='Strawberry Fruit Tea',       category='drink', drink_type='fruit_tea', price=6.25, description='Refreshing strawberry fruit tea.',   image_filename='strawberry_fruit_tea.png'),
        MenuItem(name='Passionfruit Fruit Tea',     category='drink', drink_type='fruit_tea', price=6.25, description='Refreshing passionfruit fruit tea.', image_filename='passionfruit_fruit_tea.png'),
        MenuItem(name='Mango Fruit Tea',            category='drink', drink_type='fruit_tea', price=6.25, description='Tropical mango fruit tea.',          image_filename='mango_fruit_tea.png'),
        MenuItem(name='Rose Fruit Tea',             category='drink', drink_type='fruit_tea', price=6.25, description='Floral rose fruit tea.',             image_filename='rose_fruit_tea.png'),
        MenuItem(name='Lychee Fruit Tea',           category='drink', drink_type='fruit_tea', price=6.25, description='Sweet lychee fruit tea.',            image_filename='lychee_fruit_tea.png'),
        MenuItem(name='Strawberry Mango Fruit Tea', category='drink', drink_type='fruit_tea', price=6.25, description='Strawberry and mango fruit tea.'),
        # Smoothies
        MenuItem(name='Strawberry Smoothie',        category='drink', drink_type='smoothie', price=7.05, description='Fresh strawberry smoothie.',          image_filename='strawberry_smoothie.png'),
        MenuItem(name='Thai Smoothie',              category='drink', drink_type='smoothie', price=7.05, description='Thai tea smoothie.',                  image_filename='thai_smoothie.png'),
        MenuItem(name='Honeydew Smoothie',          category='drink', drink_type='smoothie', price=7.05, description='Sweet honeydew smoothie.',            image_filename='honeydew_smoothie.png'),
        MenuItem(name='Taro Smoothie',              category='drink', drink_type='smoothie', price=7.05, description='Creamy taro smoothie.',               image_filename='taro_smoothie.png'),
        MenuItem(name='Mango Smoothie',             category='drink', drink_type='smoothie', price=7.05, description='Tropical mango smoothie.',            image_filename='mango_smoothie.png'),
        MenuItem(name='Matcha Smoothie',            category='drink', drink_type='smoothie', price=7.05, description='Rich matcha smoothie.',               image_filename='matcha_smoothie.png'),
        MenuItem(name='Mango Strawberry Smoothie',  category='drink', drink_type='smoothie', price=7.05, description='Mango and strawberry smoothie.',      image_filename='mango_strawberry_smoothie.png'),
        MenuItem(name='Strawberry Banana Smoothie', category='drink', drink_type='smoothie', price=7.25, description='Strawberry and banana smoothie.',     image_filename='strawberry_banana_smoothie.png'),
        MenuItem(name='Coconut Smoothie',           category='drink', drink_type='smoothie', price=7.05, description='Creamy coconut smoothie.',            image_filename='coconut_smoothie.png'),
        # Desserts
        MenuItem(name='Cheesecake',  category='dessert', price=3.30, description='Rich and creamy classic cheesecake.', image_filename='cheesecake.png'),
        MenuItem(name='Macarons',    category='dessert', price=9.20, description='Assorted French macarons.',           image_filename='macarons.png'),
        MenuItem(name='Egg Waffle',  category='dessert', price=6.27, description='Crispy Hong Kong style egg waffle.',  image_filename='egg_waffle.png'),
        # Free Toppings
        MenuItem(name='Toasted Marshmallow',   category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Mini Marshmallows',     category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Gummy Bear',            category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Crushed Cone',          category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Wafer',                 category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Chips Ahoy',            category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Nilla Cookie',          category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Fruity Pebbles',        category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Rainbow Sprinkles',     category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Chocolate Sprinkles',   category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name="M&M's",                 category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Honey Roasted Peanuts', category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Coconut Flakes',        category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Chocolate Chips',       category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Oreos',                 category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Pocky',                 category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Graham Cracker',        category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Peanut Butter Cookie',  category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Red Bean',              category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Strawberry Pop',        category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Mango Pop',             category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Lychee Jelly',          category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Lychee',                category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Pineapple',             category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Mango',                 category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Banana',                category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Cherries',              category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Strawberry in Syrup',   category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Fresh Strawberry',      category='topping_free', price=0.00, description='Free topping.'),
        MenuItem(name='Pirouline Wafer Stick', category='topping_free', price=0.00, description='Free topping.'),
        # Paid Toppings
        MenuItem(name='Toasted Marshmallow',   category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Mini Marshmallows',     category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Gummy Bear',            category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Crushed Cone',          category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Wafer',                 category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Chips Ahoy',            category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Nilla Cookie',          category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Fruity Pebbles',        category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Rainbow Sprinkles',     category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Chocolate Sprinkles',   category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name="M&M's",                 category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Honey Roasted Peanuts', category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Coconut Flakes',        category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Chocolate Chips',       category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Oreos',                 category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Pocky',                 category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Graham Cracker',        category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Peanut Butter Cookie',  category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Red Bean',              category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Strawberry Pop',        category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Mango Pop',             category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Lychee Jelly',          category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Lychee',                category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Pineapple',             category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Mango',                 category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Banana',                category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Cherries',              category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Strawberry in Syrup',   category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Fresh Strawberry',      category='topping_paid', price=0.75, description='Extra topping.'),
        MenuItem(name='Pirouline Wafer Stick', category='topping_paid', price=0.75, description='Extra topping.'),
        # Waffle Bowl
        MenuItem(name='Waffle Bowl', category='waffle_bowl', price=0.85, description='Add a waffle bowl.'),
        # Drizzles
        MenuItem(name='Condensed Milk',    category='drizzle', price=0.00, description='Free drizzle.'),
        MenuItem(name='Nutella Drizzle',   category='drizzle', price=0.00, description='Free drizzle.'),
        MenuItem(name='Chocolate Drizzle', category='drizzle', price=0.00, description='Free drizzle.'),
        MenuItem(name='Strawberry Drizzle',category='drizzle', price=0.00, description='Free drizzle.'),
        MenuItem(name='Caramel Drizzle',   category='drizzle', price=0.00, description='Free drizzle.'),
        MenuItem(name='Whipped Cream',     category='drizzle', price=0.00, description='Free drizzle.'),
        # Split
        MenuItem(name='Split between two cups', category='split', price=0.50, description='Split your order between two cups.'),
    ]
    for m in menu_items_data:
        db.session.add(m)
    db.session.commit()
    print("Menu items seeded.")

    # ─── INGREDIENTS — COLLEGE PARK ──────────────────────────────────────────────
    cp_ingredients_data = [
        # Ice cream bases
        ('Vanilla Base Mix',      'oz',  320, 2.50,  40, 80,  False, None),
        ('Matcha Base Mix',       'oz',  180, 3.00,  30, 60,  False, None),
        ('Thai Tea Base Mix',     'oz',  160, 2.75,  30, 60,  False, None),
        ('Chocolate Base Mix',    'oz',  160, 2.75,  30, 60,  False, None),
        ('Coffee Base Mix',       'oz',  140, 2.75,  25, 50,  False, None),
        # Dairy
        ('Condensed Milk',        'oz',  200, 0.40,  30, 80,  False, None),
        ('Whole Milk',            'oz',  400, 0.10,  60, 120, True,  date(2026, 5, 10)),
        ('Heavy Cream',           'oz',  200, 0.20,  40, 80,  True,  date(2026, 5, 8)),
        ('Yogurt Base',           'oz',  180, 0.30,  30, 60,  True,  date(2026, 5, 6)),
        # Fruits
        ('Fresh Mango',           'lbs', 25,  2.50,  8,  20,  True,  date(2026, 5, 3)),
        ('Fresh Strawberry',      'lbs', 22,  3.00,  8,  20,  True,  date(2026, 5, 2)),
        ('Fresh Banana',          'lbs', 15,  0.75,  5,  12,  True,  date(2026, 5, 1)),
        ('Fresh Lychee',          'lbs', 12,  4.00,  5,  10,  True,  date(2026, 5, 4)),
        ('Fresh Pineapple',       'lbs', 10,  2.00,  4,  10,  True,  date(2026, 5, 3)),
        ('Honeydew',              'lbs', 12,  1.50,  4,  10,  True,  date(2026, 5, 5)),
        ('Passionfruit Syrup',    'oz',  120, 1.20,  20, 40,  False, None),
        ('Lychee Syrup',          'oz',  100, 1.20,  20, 40,  False, None),
        ('Strawberry Syrup',      'oz',  120, 1.00,  20, 40,  False, None),
        ('Mango Syrup',           'oz',  120, 1.00,  20, 40,  False, None),
        ('Rose Syrup',            'oz',  80,  1.20,  15, 30,  False, None),
        # Teas
        ('Earl Grey Tea Bags',    'ct',  150, 0.15,  30, 60,  False, None),
        ('Jasmine Green Tea Bags','ct',  150, 0.15,  30, 60,  False, None),
        ('Oolong Tea Bags',       'ct',  120, 0.15,  25, 50,  False, None),
        ('Thai Tea Mix',          'oz',  200, 0.80,  30, 60,  False, None),
        ('Taro Powder',           'oz',  150, 1.50,  25, 50,  False, None),
        ('Matcha Powder',         'oz',  120, 2.00,  20, 40,  False, None),
        ('Coconut Milk',          'oz',  200, 0.50,  30, 60,  False, None),
        # Dry goods / toppings
        ('Oreo Crumbles',         'oz',  80,  0.50,  15, 40,  False, None),
        ('Graham Cracker Crumbs', 'oz',  80,  0.40,  15, 40,  False, None),
        ('Nilla Wafers',          'oz',  80,  0.45,  15, 40,  False, None),
        ('Red Bean Paste',        'oz',  100, 0.60,  20, 40,  False, None),
        ('Fruity Pebbles',        'oz',  60,  0.55,  10, 30,  False, None),
        ('Rainbow Sprinkles',     'oz',  60,  0.40,  10, 30,  False, None),
        ('Nutella',               'oz',  100, 0.70,  15, 40,  False, None),
        ('Peanut Butter',         'oz',  100, 0.60,  15, 40,  False, None),
        ('Chocolate Syrup',       'oz',  150, 0.50,  20, 50,  False, None),
        ('Coconut Flakes',        'oz',  60,  0.45,  10, 25,  False, None),
        ('Tapioca Pearls',        'oz',  200, 0.55,  30, 60,  False, None),
        # Waffle bowl / dessert
        ('Waffle Bowl Mix',       'oz',  120, 0.80,  20, 50,  False, None),
        ('Cheesecake Slice',      'ct',  24,  1.50,  6,  12,  True,  date(2026, 5, 3)),
        ('Macaron Assorted',      'ct',  48,  1.20,  12, 24,  True,  date(2026, 5, 5)),
        ('Egg Waffle Mix',        'oz',  120, 0.70,  20, 50,  False, None),
    ]

    cp_ing_map = {}
    for (name, unit, qty, cpu, rl, rq, perish, exp) in cp_ingredients_data:
        ing = Ingredient(
            branch_id=cp.branch_id, ingredient_name=name, unit=unit,
            quantity=qty, cost_per_unit=cpu, reorder_level=rl,
            reorder_quantity=rq, last_updated=datetime.now(),
            is_perishable=perish, expiration_date=exp
        )
        db.session.add(ing)
        db.session.flush()
        cp_ing_map[name] = ing.ingredient_id
    db.session.commit()
    print("CP ingredients seeded.")

    # ─── INGREDIENTS — ROCKVILLE ─────────────────────────────────────────────────
    rv_ingredients_data = [
        ('Vanilla Base Mix',      'oz',  300, 2.50,  40, 80,  False, None),
        ('Matcha Base Mix',       'oz',  160, 3.00,  30, 60,  False, None),
        ('Thai Tea Base Mix',     'oz',  140, 2.75,  30, 60,  False, None),
        ('Chocolate Base Mix',    'oz',  140, 2.75,  30, 60,  False, None),
        ('Coffee Base Mix',       'oz',  120, 2.75,  25, 50,  False, None),
        ('Condensed Milk',        'oz',  180, 0.40,  30, 80,  False, None),
        ('Whole Milk',            'oz',  360, 0.10,  60, 120, True,  date(2026, 5, 9)),
        ('Heavy Cream',           'oz',  180, 0.20,  40, 80,  True,  date(2026, 5, 7)),
        ('Yogurt Base',           'oz',  160, 0.30,  30, 60,  True,  date(2026, 5, 6)),
        ('Fresh Mango',           'lbs', 20,  2.50,  8,  20,  True,  date(2026, 5, 3)),
        ('Fresh Strawberry',      'lbs', 18,  3.00,  8,  20,  True,  date(2026, 5, 2)),
        ('Fresh Banana',          'lbs', 12,  0.75,  5,  12,  True,  date(2026, 5, 1)),
        ('Fresh Lychee',          'lbs', 10,  4.00,  5,  10,  True,  date(2026, 5, 4)),
        ('Honeydew',              'lbs', 10,  1.50,  4,  10,  True,  date(2026, 5, 5)),
        ('Passionfruit Syrup',    'oz',  100, 1.20,  20, 40,  False, None),
        ('Lychee Syrup',          'oz',  80,  1.20,  20, 40,  False, None),
        ('Strawberry Syrup',      'oz',  100, 1.00,  20, 40,  False, None),
        ('Mango Syrup',           'oz',  100, 1.00,  20, 40,  False, None),
        ('Rose Syrup',            'oz',  60,  1.20,  15, 30,  False, None),
        ('Earl Grey Tea Bags',    'ct',  120, 0.15,  30, 60,  False, None),
        ('Jasmine Green Tea Bags','ct',  120, 0.15,  30, 60,  False, None),
        ('Oolong Tea Bags',       'ct',  100, 0.15,  25, 50,  False, None),
        ('Thai Tea Mix',          'oz',  180, 0.80,  30, 60,  False, None),
        ('Taro Powder',           'oz',  120, 1.50,  25, 50,  False, None),
        ('Matcha Powder',         'oz',  100, 2.00,  20, 40,  False, None),
        ('Coconut Milk',          'oz',  160, 0.50,  30, 60,  False, None),
        ('Oreo Crumbles',         'oz',  70,  0.50,  15, 40,  False, None),
        ('Graham Cracker Crumbs', 'oz',  70,  0.40,  15, 40,  False, None),
        ('Nilla Wafers',          'oz',  70,  0.45,  15, 40,  False, None),
        ('Red Bean Paste',        'oz',  80,  0.60,  20, 40,  False, None),
        ('Fruity Pebbles',        'oz',  50,  0.55,  10, 30,  False, None),
        ('Rainbow Sprinkles',     'oz',  50,  0.40,  10, 30,  False, None),
        ('Nutella',               'oz',  80,  0.70,  15, 40,  False, None),
        ('Peanut Butter',         'oz',  80,  0.60,  15, 40,  False, None),
        ('Chocolate Syrup',       'oz',  120, 0.50,  20, 50,  False, None),
        ('Coconut Flakes',        'oz',  50,  0.45,  10, 25,  False, None),
        ('Tapioca Pearls',        'oz',  160, 0.55,  30, 60,  False, None),
        ('Waffle Bowl Mix',       'oz',  100, 0.80,  20, 50,  False, None),
        ('Cheesecake Slice',      'ct',  20,  1.50,  6,  12,  True,  date(2026, 5, 3)),
        ('Macaron Assorted',      'ct',  40,  1.20,  12, 24,  True,  date(2026, 5, 5)),
        ('Egg Waffle Mix',        'oz',  100, 0.70,  20, 50,  False, None),
    ]

    rv_ing_map = {}
    for (name, unit, qty, cpu, rl, rq, perish, exp) in rv_ingredients_data:
        ing = Ingredient(
            branch_id=rv.branch_id, ingredient_name=name, unit=unit,
            quantity=qty, cost_per_unit=cpu, reorder_level=rl,
            reorder_quantity=rq, last_updated=datetime.now(),
            is_perishable=perish, expiration_date=exp
        )
        db.session.add(ing)
        db.session.flush()
        rv_ing_map[name] = ing.ingredient_id
    db.session.commit()
    print("RV ingredients seeded.")

    # ─── MENU ITEM RECIPES ───────────────────────────────────────────────────────
    # Helper: add recipe rows for both branches
    def add_recipes(menu_item_name, cp_pairs, rv_pairs):
        item = MenuItem.query.filter_by(name=menu_item_name).first()
        if not item:
            return
        for (ing_name, qty) in cp_pairs:
            if ing_name in cp_ing_map:
                db.session.add(MenuItemIngredient(
                    menu_item_id=item.id,
                    ingredient_id=cp_ing_map[ing_name],
                    quantity_required=qty
                ))
        for (ing_name, qty) in rv_pairs:
            if ing_name in rv_ing_map:
                db.session.add(MenuItemIngredient(
                    menu_item_id=item.id,
                    ingredient_id=rv_ing_map[ing_name],
                    quantity_required=qty
                ))

    # Ice Creams — base (4 oz) + key toppings (~0.5 oz each)
    add_recipes("Reese's Blast",
        [('Vanilla Base Mix', 4), ('Peanut Butter', 0.5), ('Chocolate Syrup', 0.5)],
        [('Vanilla Base Mix', 4), ('Peanut Butter', 0.5), ('Chocolate Syrup', 0.5)])
    add_recipes('Monkey Business',
        [('Vanilla Base Mix', 4), ('Fresh Banana', 0.2), ('Nutella', 0.5)],
        [('Vanilla Base Mix', 4), ('Fresh Banana', 0.2), ('Nutella', 0.5)])
    add_recipes('Oreo Secret',
        [('Vanilla Base Mix', 4), ('Oreo Crumbles', 0.5)],
        [('Vanilla Base Mix', 4), ('Oreo Crumbles', 0.5)])
    add_recipes('Thai-Tanic',
        [('Thai Tea Base Mix', 4), ('Nilla Wafers', 0.5), ('Condensed Milk', 0.5)],
        [('Thai Tea Base Mix', 4), ('Nilla Wafers', 0.5), ('Condensed Milk', 0.5)])
    add_recipes('Strawberry Lady',
        [('Vanilla Base Mix', 4), ('Fresh Strawberry', 0.2), ('Graham Cracker Crumbs', 0.5)],
        [('Vanilla Base Mix', 4), ('Fresh Strawberry', 0.2), ('Graham Cracker Crumbs', 0.5)])
    add_recipes('Red Sun',
        [('Matcha Base Mix', 4), ('Red Bean Paste', 0.5), ('Condensed Milk', 0.5)],
        [('Matcha Base Mix', 4), ('Red Bean Paste', 0.5), ('Condensed Milk', 0.5)])
    add_recipes("S'mores Galore",
        [('Chocolate Base Mix', 4), ('Graham Cracker Crumbs', 0.5), ('Chocolate Syrup', 0.5)],
        [('Chocolate Base Mix', 4), ('Graham Cracker Crumbs', 0.5), ('Chocolate Syrup', 0.5)])
    add_recipes('Rainbow Roll',
        [('Vanilla Base Mix', 4), ('Fruity Pebbles', 0.5), ('Rainbow Sprinkles', 0.5)],
        [('Vanilla Base Mix', 4), ('Fruity Pebbles', 0.5), ('Rainbow Sprinkles', 0.5)])
    add_recipes('Mad Mango',
        [('Vanilla Base Mix', 4), ('Fresh Mango', 0.2), ('Fresh Strawberry', 0.2)],
        [('Vanilla Base Mix', 4), ('Fresh Mango', 0.2), ('Fresh Strawberry', 0.2)])
    add_recipes('Morning Latte',
        [('Coffee Base Mix', 4), ('Condensed Milk', 0.5)],
        [('Coffee Base Mix', 4), ('Condensed Milk', 0.5)])
    add_recipes('Green Supergiant',
        [('Matcha Base Mix', 4), ('Fresh Strawberry', 0.2)],
        [('Matcha Base Mix', 4), ('Fresh Strawberry', 0.2)])
    add_recipes('Trip to Hawaii',
        [('Vanilla Base Mix', 4), ('Fresh Mango', 0.2), ('Fresh Pineapple', 0.2), ('Coconut Flakes', 0.3)],
        [('Vanilla Base Mix', 4), ('Fresh Mango', 0.2), ('Coconut Flakes', 0.3)])
    add_recipes('Miss Lychee',
        [('Vanilla Base Mix', 4), ('Fresh Lychee', 0.2), ('Lychee Syrup', 0.5)],
        [('Vanilla Base Mix', 4), ('Fresh Lychee', 0.2), ('Lychee Syrup', 0.5)])
    add_recipes('My Dew',
        [('Vanilla Base Mix', 4), ('Honeydew', 0.2), ('Graham Cracker Crumbs', 0.5)],
        [('Vanilla Base Mix', 4), ('Honeydew', 0.2), ('Graham Cracker Crumbs', 0.5)])
    add_recipes('Mango Tango',
        [('Vanilla Base Mix', 4), ('Fresh Mango', 0.2), ('Taro Powder', 0.5)],
        [('Vanilla Base Mix', 4), ('Fresh Mango', 0.2), ('Taro Powder', 0.5)])

    # Yogurt Drinks — yogurt base (8 oz) + syrup (1 oz)
    add_recipes('Passionfruit Yogurt',
        [('Yogurt Base', 8), ('Passionfruit Syrup', 1)],
        [('Yogurt Base', 8), ('Passionfruit Syrup', 1)])
    add_recipes('Mango Yogurt',
        [('Yogurt Base', 8), ('Mango Syrup', 1)],
        [('Yogurt Base', 8), ('Mango Syrup', 1)])
    add_recipes('Strawberry Yogurt',
        [('Yogurt Base', 8), ('Strawberry Syrup', 1)],
        [('Yogurt Base', 8), ('Strawberry Syrup', 1)])
    add_recipes('Rose Yogurt',
        [('Yogurt Base', 8), ('Rose Syrup', 1)],
        [('Yogurt Base', 8), ('Rose Syrup', 1)])

    # Milk Teas — milk (6 oz) + tea bag (1 ct) or powder (0.5 oz)
    add_recipes('Earl Grey Milk Tea',
        [('Whole Milk', 6), ('Earl Grey Tea Bags', 1)],
        [('Whole Milk', 6), ('Earl Grey Tea Bags', 1)])
    add_recipes('Jasmine Green Milk Tea',
        [('Whole Milk', 6), ('Jasmine Green Tea Bags', 1)],
        [('Whole Milk', 6), ('Jasmine Green Tea Bags', 1)])
    add_recipes('Oolong Milk Tea',
        [('Whole Milk', 6), ('Oolong Tea Bags', 1)],
        [('Whole Milk', 6), ('Oolong Tea Bags', 1)])
    add_recipes('Thai Milk Tea',
        [('Whole Milk', 6), ('Thai Tea Mix', 1), ('Condensed Milk', 0.5)],
        [('Whole Milk', 6), ('Thai Tea Mix', 1), ('Condensed Milk', 0.5)])
    add_recipes('Taro Milk Tea',
        [('Whole Milk', 6), ('Taro Powder', 0.5)],
        [('Whole Milk', 6), ('Taro Powder', 0.5)])
    add_recipes('Matcha Milk Tea',
        [('Whole Milk', 6), ('Matcha Powder', 0.5)],
        [('Whole Milk', 6), ('Matcha Powder', 0.5)])
    add_recipes('Strawberry Milk Tea',
        [('Whole Milk', 6), ('Strawberry Syrup', 1)],
        [('Whole Milk', 6), ('Strawberry Syrup', 1)])
    add_recipes('Honeydew Milk Tea',
        [('Whole Milk', 6), ('Honeydew', 0.2)],
        [('Whole Milk', 6), ('Honeydew', 0.2)])
    add_recipes('Mango Milk Tea',
        [('Whole Milk', 6), ('Mango Syrup', 1)],
        [('Whole Milk', 6), ('Mango Syrup', 1)])
    add_recipes('Coconut Milk Tea',
        [('Whole Milk', 6), ('Coconut Milk', 2)],
        [('Whole Milk', 6), ('Coconut Milk', 2)])

    # Fruit Teas — syrup (1.5 oz) + water base (no tracked ingredient needed beyond syrup)
    add_recipes('Strawberry Fruit Tea',
        [('Strawberry Syrup', 1.5)], [('Strawberry Syrup', 1.5)])
    add_recipes('Passionfruit Fruit Tea',
        [('Passionfruit Syrup', 1.5)], [('Passionfruit Syrup', 1.5)])
    add_recipes('Mango Fruit Tea',
        [('Mango Syrup', 1.5)], [('Mango Syrup', 1.5)])
    add_recipes('Rose Fruit Tea',
        [('Rose Syrup', 1.5)], [('Rose Syrup', 1.5)])
    add_recipes('Lychee Fruit Tea',
        [('Lychee Syrup', 1.5)], [('Lychee Syrup', 1.5)])
    add_recipes('Strawberry Mango Fruit Tea',
        [('Strawberry Syrup', 1), ('Mango Syrup', 1)],
        [('Strawberry Syrup', 1), ('Mango Syrup', 1)])

    # Smoothies — heavy cream (4 oz) + fruit/powder (0.5 oz or 0.2 lbs)
    add_recipes('Strawberry Smoothie',
        [('Heavy Cream', 4), ('Fresh Strawberry', 0.2)],
        [('Heavy Cream', 4), ('Fresh Strawberry', 0.2)])
    add_recipes('Thai Smoothie',
        [('Heavy Cream', 4), ('Thai Tea Mix', 1)],
        [('Heavy Cream', 4), ('Thai Tea Mix', 1)])
    add_recipes('Honeydew Smoothie',
        [('Heavy Cream', 4), ('Honeydew', 0.2)],
        [('Heavy Cream', 4), ('Honeydew', 0.2)])
    add_recipes('Taro Smoothie',
        [('Heavy Cream', 4), ('Taro Powder', 0.5)],
        [('Heavy Cream', 4), ('Taro Powder', 0.5)])
    add_recipes('Mango Smoothie',
        [('Heavy Cream', 4), ('Fresh Mango', 0.2)],
        [('Heavy Cream', 4), ('Fresh Mango', 0.2)])
    add_recipes('Matcha Smoothie',
        [('Heavy Cream', 4), ('Matcha Powder', 0.5)],
        [('Heavy Cream', 4), ('Matcha Powder', 0.5)])
    add_recipes('Mango Strawberry Smoothie',
        [('Heavy Cream', 4), ('Fresh Mango', 0.2), ('Fresh Strawberry', 0.2)],
        [('Heavy Cream', 4), ('Fresh Mango', 0.2), ('Fresh Strawberry', 0.2)])
    add_recipes('Strawberry Banana Smoothie',
        [('Heavy Cream', 4), ('Fresh Strawberry', 0.2), ('Fresh Banana', 0.2)],
        [('Heavy Cream', 4), ('Fresh Strawberry', 0.2), ('Fresh Banana', 0.2)])
    add_recipes('Coconut Smoothie',
        [('Heavy Cream', 4), ('Coconut Milk', 2)],
        [('Heavy Cream', 4), ('Coconut Milk', 2)])

    # Desserts
    add_recipes('Cheesecake',
        [('Cheesecake Slice', 1)], [('Cheesecake Slice', 1)])
    add_recipes('Macarons',
        [('Macaron Assorted', 4)], [('Macaron Assorted', 4)])
    add_recipes('Egg Waffle',
        [('Egg Waffle Mix', 3)], [('Egg Waffle Mix', 3)])

    db.session.commit()
    print("Recipes seeded.")

    # ─── SUPPLIERS ───────────────────────────────────────────────────────────────
    suppliers = [
        Supplier(supplier_name='FreshFarm Produce Co.',   supplier_email='orders@freshfarm.com'),
        Supplier(supplier_name='Metro Dairy Supply',       supplier_email='supply@metrodairy.com'),
        Supplier(supplier_name='Eastern Dry Goods Co.',   supplier_email='orders@easterndry.com'),
        Supplier(supplier_name='TeaLeaf Wholesale',       supplier_email='wholesale@tealeaf.com'),
    ]
    for s in suppliers:
        db.session.add(s)
    db.session.commit()

    fresh_farm   = Supplier.query.filter_by(supplier_name='FreshFarm Produce Co.').first()
    metro_dairy  = Supplier.query.filter_by(supplier_name='Metro Dairy Supply').first()
    eastern_dry  = Supplier.query.filter_by(supplier_name='Eastern Dry Goods Co.').first()
    tea_leaf     = Supplier.query.filter_by(supplier_name='TeaLeaf Wholesale').first()
    print("Suppliers seeded.")

    # ─── PURCHASE ORDERS ─────────────────────────────────────────────────────────
    purchase_orders = [
        # College Park — Delivered
        PurchaseOrder(supplier_id=fresh_farm.supplier_id,  branch_id=cp.branch_id,
                      date_submitted=date(2026, 3, 28), expected_delivery_date=date(2026, 4, 2),
                      status='Delivered', delivery_date=date(2026, 4, 2), total_cost=0.0),
        PurchaseOrder(supplier_id=metro_dairy.supplier_id, branch_id=cp.branch_id,
                      date_submitted=date(2026, 4, 5),  expected_delivery_date=date(2026, 4, 10),
                      status='Delivered', delivery_date=date(2026, 4, 10), total_cost=0.0),
        PurchaseOrder(supplier_id=eastern_dry.supplier_id, branch_id=cp.branch_id,
                      date_submitted=date(2026, 4, 14), expected_delivery_date=date(2026, 4, 18),
                      status='Delivered', delivery_date=date(2026, 4, 18), total_cost=0.0),
        # College Park — In Transit
        PurchaseOrder(supplier_id=fresh_farm.supplier_id,  branch_id=cp.branch_id,
                      date_submitted=date(2026, 4, 25), expected_delivery_date=date(2026, 5, 1),
                      status='In Transit', delivery_date=None, total_cost=0.0),
        PurchaseOrder(supplier_id=tea_leaf.supplier_id,    branch_id=cp.branch_id,
                      date_submitted=date(2026, 4, 26), expected_delivery_date=date(2026, 5, 2),
                      status='Submitted', delivery_date=None, total_cost=0.0),
        # Rockville — Delivered
        PurchaseOrder(supplier_id=fresh_farm.supplier_id,  branch_id=rv.branch_id,
                      date_submitted=date(2026, 3, 30), expected_delivery_date=date(2026, 4, 4),
                      status='Delivered', delivery_date=date(2026, 4, 4), total_cost=0.0),
        PurchaseOrder(supplier_id=metro_dairy.supplier_id, branch_id=rv.branch_id,
                      date_submitted=date(2026, 4, 7),  expected_delivery_date=date(2026, 4, 12),
                      status='Delivered', delivery_date=date(2026, 4, 12), total_cost=0.0),
        PurchaseOrder(supplier_id=eastern_dry.supplier_id, branch_id=rv.branch_id,
                      date_submitted=date(2026, 4, 16), expected_delivery_date=date(2026, 4, 20),
                      status='Delivered', delivery_date=date(2026, 4, 20), total_cost=0.0),
        # Rockville — In Transit / Submitted
        PurchaseOrder(supplier_id=fresh_farm.supplier_id,  branch_id=rv.branch_id,
                      date_submitted=date(2026, 4, 24), expected_delivery_date=date(2026, 4, 30),
                      status='In Transit', delivery_date=None, total_cost=0.0),
        PurchaseOrder(supplier_id=metro_dairy.supplier_id, branch_id=rv.branch_id,
                      date_submitted=date(2026, 4, 27), expected_delivery_date=date(2026, 5, 3),
                      status='Submitted', delivery_date=None, total_cost=0.0),
    ]
    for po in purchase_orders:
        db.session.add(po)
    db.session.commit()

    # PO line items
    all_pos = PurchaseOrder.query.all()

    def add_po_items(po, items_list, ing_map):
        total = 0.0
        for (ing_name, qty, unit_cost) in items_list:
            if ing_name in ing_map:
                item = PurchaseOrderItem(
                    purchase_order_id=po.purchase_order_id,
                    ingredient_id=ing_map[ing_name],
                    item_quantity=qty,
                    unit_cost=unit_cost,
                    is_perishable=False,
                    expiration_date=None
                )
                db.session.add(item)
                total += qty * unit_cost
        po.total_cost = round(total, 2)

    cp_pos = PurchaseOrder.query.filter_by(branch_id=cp.branch_id).order_by(PurchaseOrder.purchase_order_id).all()
    rv_pos = PurchaseOrder.query.filter_by(branch_id=rv.branch_id).order_by(PurchaseOrder.purchase_order_id).all()

    # CP PO 1 — Produce (Delivered)
    add_po_items(cp_pos[0], [
        ('Fresh Mango', 20, 2.50), ('Fresh Strawberry', 18, 3.00),
        ('Fresh Banana', 12, 0.75), ('Fresh Lychee', 10, 4.00),
        ('Fresh Pineapple', 10, 2.00), ('Honeydew', 10, 1.50),
    ], cp_ing_map)
    # CP PO 2 — Dairy (Delivered)
    add_po_items(cp_pos[1], [
        ('Whole Milk', 300, 0.10), ('Heavy Cream', 150, 0.20),
        ('Yogurt Base', 120, 0.30), ('Condensed Milk', 150, 0.40),
    ], cp_ing_map)
    # CP PO 3 — Dry Goods (Delivered)
    add_po_items(cp_pos[2], [
        ('Oreo Crumbles', 60, 0.50), ('Graham Cracker Crumbs', 60, 0.40),
        ('Nilla Wafers', 60, 0.45), ('Red Bean Paste', 80, 0.60),
        ('Tapioca Pearls', 150, 0.55), ('Chocolate Syrup', 100, 0.50),
        ('Nutella', 80, 0.70), ('Peanut Butter', 80, 0.60),
    ], cp_ing_map)
    # CP PO 4 — Produce (In Transit)
    add_po_items(cp_pos[3], [
        ('Fresh Mango', 20, 2.50), ('Fresh Strawberry', 20, 3.00),
        ('Fresh Banana', 12, 0.75), ('Fresh Lychee', 10, 4.00),
        ('Fresh Pineapple', 10, 2.00), ('Honeydew', 10, 1.50),
    ], cp_ing_map)
    # CP PO 5 — Tea (Submitted)
    add_po_items(cp_pos[4], [
        ('Earl Grey Tea Bags', 100, 0.15), ('Jasmine Green Tea Bags', 100, 0.15),
        ('Oolong Tea Bags', 80, 0.15), ('Thai Tea Mix', 120, 0.80),
        ('Taro Powder', 80, 1.50), ('Matcha Powder', 60, 2.00),
    ], cp_ing_map)

    # RV PO 1 — Produce (Delivered)
    add_po_items(rv_pos[0], [
        ('Fresh Mango', 18, 2.50), ('Fresh Strawberry', 16, 3.00),
        ('Fresh Banana', 10, 0.75), ('Fresh Lychee', 8, 4.00),
        ('Honeydew', 8, 1.50),
    ], rv_ing_map)
    # RV PO 2 — Dairy (Delivered)
    add_po_items(rv_pos[1], [
        ('Whole Milk', 260, 0.10), ('Heavy Cream', 130, 0.20),
        ('Yogurt Base', 100, 0.30), ('Condensed Milk', 130, 0.40),
    ], rv_ing_map)
    # RV PO 3 — Dry Goods (Delivered)
    add_po_items(rv_pos[2], [
        ('Oreo Crumbles', 50, 0.50), ('Graham Cracker Crumbs', 50, 0.40),
        ('Nilla Wafers', 50, 0.45), ('Red Bean Paste', 60, 0.60),
        ('Tapioca Pearls', 120, 0.55), ('Chocolate Syrup', 80, 0.50),
        ('Nutella', 60, 0.70), ('Peanut Butter', 60, 0.60),
    ], rv_ing_map)
    # RV PO 4 — Produce (In Transit)
    add_po_items(rv_pos[3], [
        ('Fresh Mango', 18, 2.50), ('Fresh Strawberry', 16, 3.00),
        ('Fresh Banana', 10, 0.75), ('Fresh Lychee', 8, 4.00),
        ('Honeydew', 8, 1.50),
    ], rv_ing_map)
    # RV PO 5 — Dairy (Submitted)
    add_po_items(rv_pos[4], [
        ('Whole Milk', 200, 0.10), ('Heavy Cream', 100, 0.20),
        ('Yogurt Base', 80, 0.30), ('Condensed Milk', 100, 0.40),
    ], rv_ing_map)

    db.session.commit()
    print("Purchase orders seeded.")

    # ─── ORDERS ──────────────────────────────────────────────────────────────────
    ice_cream_items = MenuItem.query.filter_by(category='ice_cream', available=True).all()
    drink_items     = MenuItem.query.filter_by(category='drink',     available=True).all()
    dessert_items   = MenuItem.query.filter_by(category='dessert',   available=True).all()

    ice_cream_toppings = ['Oreos', 'Graham Cracker', 'Fruity Pebbles', 'Rainbow Sprinkles',
                          'Fresh Strawberry', 'Mango', 'Gummy Bear', "M&M's", 'Coconut Flakes']
    drizzle_options    = ['Chocolate Drizzle', 'Strawberry Drizzle', 'Condensed Milk',
                          'Caramel Drizzle', 'Nutella Drizzle', '']
    drink_topping_opts = ['Red bean', 'Lychee jelly', 'Mango pop', 'Strawberry popping']
    ice_levels         = ['No Ice', 'Light Ice', 'Regular Ice']
    pearl_opts         = ['No Pearls', 'Yes, with Pearls']

    customer_names = [
        'James Wilson', 'Emma Thompson', 'Liam Carter', 'Olivia Chen', 'Noah Park',
        'Ava Martinez', 'Ethan Brown', 'Sophia Lee', 'Mason Davis', 'Isabella White',
        'Lucas Harris', 'Mia Johnson', 'Logan Anderson', 'Charlotte Taylor', 'Jackson Thomas',
        'Amelia Moore', 'Aiden Jackson', 'Harper Martin', 'Elijah Garcia', 'Evelyn Robinson',
        'Benjamin Clark', 'Abigail Lewis', 'Sebastian Walker', 'Emily Hall', 'Matthew Allen',
    ]

    def make_ice_cream_item(menu_item):
        toppings = random.sample(ice_cream_toppings, random.randint(0, 2))
        drizzle  = random.choice(drizzle_options)
        waffle   = 'Waffle Bowl' if random.random() < 0.25 else None
        price    = menu_item.price
        if waffle:
            price += 0.85
        custom = {}
        if toppings:  custom['toppings'] = toppings
        if drizzle:   custom['drizzle']  = drizzle
        if waffle:    custom['waffle_bowl'] = waffle
        return menu_item.name, round(price, 2), custom

    def make_drink_item(menu_item):
        ice      = random.choice(ice_levels)
        pearls   = random.choice(pearl_opts)
        d_tops   = random.sample(drink_topping_opts, random.randint(0, 1))
        price    = menu_item.price
        if pearls == 'Yes, with Pearls': price += 0.50
        for t in d_tops:
            price += 0.75 if t in ('Red bean', 'Lychee jelly', 'Mango pop') else 0.50
        name   = f"{menu_item.name} ({ice}, {pearls})"
        custom = {'drink_toppings': d_tops} if d_tops else {}
        return name, round(price, 2), custom

    def make_dessert_item(menu_item):
        return menu_item.name, menu_item.price, {}

    def build_order_items(num_items):
        items = []
        for _ in range(num_items):
            roll = random.random()
            if roll < 0.50:
                mi = random.choice(ice_cream_items)
                name, price, custom = make_ice_cream_item(mi)
                items.append((mi, name, price, custom))
            elif roll < 0.80:
                mi = random.choice(drink_items)
                name, price, custom = make_drink_item(mi)
                items.append((mi, name, price, custom))
            else:
                mi = random.choice(dessert_items)
                name, price, custom = make_dessert_item(mi)
                items.append((mi, name, price, custom))
        return items

    start_date = date(2026, 3, 1)
    today      = date(2026, 4, 29)
    delta      = today - start_date

    order_hours = [11, 12, 13, 14, 15, 16, 17, 18, 19, 20]

    for day_offset in range(delta.days + 1):
        current_date = start_date + timedelta(days=day_offset)
        is_today     = (current_date == today)

        for branch, staff_user in [(cp, cp_online), (rv, rv_online)]:
            for order_num in range(5):
                hour   = random.choice(order_hours)
                minute = random.randint(0, 59)
                order_time = datetime(current_date.year, current_date.month,
                                      current_date.day, hour, minute)

                num_items = random.randint(1, 3)
                order_items = build_order_items(num_items)

                subtotal = sum(price for (_, _, price, _) in order_items)
                tax      = round(subtotal * 0.06, 2)
                total    = round(subtotal + tax, 2)

                if is_today:
                    status = random.choice(['Placed', 'Preparing'])
                    fulfillment_time = None
                else:
                    status = 'Completed'
                    fulfillment_time = datetime(current_date.year, current_date.month,
                                                current_date.day,
                                                hour + random.randint(0, 1),
                                                random.randint(0, 59))

                customer = random.choice(customer_names)
                new_order = Order(
                    customer_name=customer,
                    order_time=order_time,
                    status=status,
                    fulfillment_time=fulfillment_time,
                    total_price=total,
                    branch_id=branch.branch_id,
                    staff_id=staff_user.id
                )
                db.session.add(new_order)
                db.session.flush()

                for (mi, name, price, custom) in order_items:
                    db.session.add(OrderItem(
                        order_id=new_order.id,
                        menu_item_id=mi.id,
                        item_name=name,
                        unit_price=price,
                        quantity=1,
                        customizations=json.dumps(custom) if custom else None
                    ))

    db.session.commit()
    print("Orders seeded.")

    # ─── WASTE LOG ───────────────────────────────────────────────────────────────
    cp_fresh_mango   = Ingredient.query.filter_by(branch_id=cp.branch_id, ingredient_name='Fresh Mango').first()
    cp_strawberry    = Ingredient.query.filter_by(branch_id=cp.branch_id, ingredient_name='Fresh Strawberry').first()
    cp_yogurt        = Ingredient.query.filter_by(branch_id=cp.branch_id, ingredient_name='Yogurt Base').first()
    rv_banana        = Ingredient.query.filter_by(branch_id=rv.branch_id, ingredient_name='Fresh Banana').first()
    rv_heavy_cream   = Ingredient.query.filter_by(branch_id=rv.branch_id, ingredient_name='Heavy Cream').first()
    rv_cheesecake    = Ingredient.query.filter_by(branch_id=rv.branch_id, ingredient_name='Cheesecake Slice').first()

    waste_entries = [
        WasteLog(ingredient_id=cp_fresh_mango.ingredient_id, branch_id=cp.branch_id,
                 quantity=1.5, reason='Expired', waste_date=date(2026, 4, 3),
                 comments='Mango showed mold, discarded before opening.'),
        WasteLog(ingredient_id=cp_strawberry.ingredient_id, branch_id=cp.branch_id,
                 quantity=1.0, reason='Expired',  waste_date=date(2026, 4, 10),
                 comments='Strawberries past shelf life.'),
        WasteLog(ingredient_id=cp_yogurt.ingredient_id, branch_id=cp.branch_id,
                 quantity=4.0, reason='Spillage', waste_date=date(2026, 4, 17),
                 comments='Container dropped during prep.'),
        WasteLog(ingredient_id=rv_banana.ingredient_id, branch_id=rv.branch_id,
                 quantity=2.0, reason='Expired',  waste_date=date(2026, 4, 5),
                 comments='Bananas over-ripened before use.'),
        WasteLog(ingredient_id=rv_heavy_cream.ingredient_id, branch_id=rv.branch_id,
                 quantity=6.0, reason='Expired',  waste_date=date(2026, 4, 12),
                 comments='Heavy cream passed use-by date.'),
        WasteLog(ingredient_id=rv_cheesecake.ingredient_id, branch_id=rv.branch_id,
                 quantity=2.0, reason='Over-prep', waste_date=date(2026, 4, 20),
                 comments='Two slices unsold at close, past safe hold time.'),
    ]
    for w in waste_entries:
        db.session.add(w)
    db.session.commit()
    print("Waste log seeded.")

    print("\nDatabase seeding complete!")