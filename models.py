from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class Branch(db.Model):
    __tablename__ = 'branch'

    branch_id = db.Column(db.Integer, primary_key=True)
    branch_name = db.Column(db.String(100), nullable=False)
    street_address = db.Column(db.String(150), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(2), nullable=False)
    zip_code = db.Column(db.String(10), nullable=False)
    area_code = db.Column(db.String(5), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)


    users = db.relationship('User', backref='branch_rel', lazy=True)
    ingredients = db.relationship('Ingredient', backref='branch_rel', lazy=True)


class User(UserMixin, db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'employee', 'manager', 'owner'
    branch_id = db.Column(db.Integer, db.ForeignKey('branch.branch_id'), nullable=False)

    @property
    def branch(self):
        return self.branch_rel.branch_name if self.branch_rel else None

# Ingredient table based on system design (inventory tracking)
class Ingredient(db.Model):
    __tablename__ = 'ingredient'


    ingredient_id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey('branch.branch_id'), nullable=False)
    ingredient_name = db.Column(db.String(100), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    last_updated = db.Column(db.DateTime, nullable=False)
    reorder_level = db.Column(db.Float, nullable=False)
    reorder_quantity = db.Column(db.Float, nullable=False)
    cost_per_unit = db.Column(db.Float, nullable=False)
    is_perishable = db.Column(db.Boolean, default=False, nullable=False)
    expiration_date = db.Column(db.Date, nullable=True)

# Order table to store customer orders for tracking, filtering by branch, and status updates
class Order(db.Model):
    __tablename__ = 'order'

    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    order_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(50), nullable=False)
    fulfillment_time = db.Column(db.DateTime)
    total_price = db.Column(db.Float, nullable=False)
    order_notes = db.Column(db.String(300), nullable=True)
    branch_id = db.Column(db.Integer, db.ForeignKey('branch.branch_id'), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    branch_rel = db.relationship('Branch', backref='orders', lazy=True)
    staff_rel = db.relationship('User', backref='orders', lazy=True)
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')

class OrderItem(db.Model):
    __tablename__ = 'order_item'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_item.id'), nullable=True)
    item_name = db.Column(db.String(100), nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    customizations = db.Column(db.Text, nullable=True)

    menu_item = db.relationship('MenuItem', lazy=True)

# Waste-Log CRUD updates for tracking waste ingredients
class WasteLog(db.Model):
    __tablename__ = 'waste_log'

    id = db.Column(db.Integer, primary_key=True)
    ingredient_id = db.Column(db.Integer, db.ForeignKey('ingredient.ingredient_id'), nullable=False)
    branch_id = db.Column(db.Integer, db.ForeignKey('branch.branch_id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(100), nullable=False)
    waste_date = db.Column(db.Date, nullable=False)  # CHANGED: was String(20)
    comments = db.Column(db.String(300))

    ingredient_rel = db.relationship('Ingredient', backref='waste_logs', lazy=True)  # NEW
    branch_rel = db.relationship('Branch', backref='waste_logs', lazy=True)

class MenuItem(db.Model):
    __tablename__ = 'menu_item'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(300))
    image_filename = db.Column(db.String(100))
    available = db.Column(db.Boolean, default=True)
    branch = db.Column(db.String(50))
    drink_type = db.Column(db.String(50))  # 'yogurt', 'milk_tea', 'fruit_tea', 'smoothie'


class Recipe(db.Model):
    __tablename__ = 'recipe'

    id = db.Column(db.Integer, primary_key=True)
    recipe_name = db.Column(db.String(100), nullable=False)
    time_to_make = db.Column(db.Integer, nullable=False)
    cost = db.Column(db.Float, nullable=False)
    ingredients = db.relationship('RecipeIngredient', backref='recipe', lazy=True, cascade='all, delete-orphan')

# RecipeIngredient table to store ingredient mappings for each recipe
class RecipeIngredient(db.Model):
    __tablename__ = 'recipe_ingredient'

    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipe.id'), nullable=False)
    ingredient_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.String(50), nullable=False)

class MenuItemIngredient(db.Model):
    __tablename__ = 'menu_item_ingredient'

    menu_item_ingredient_id = db.Column(db.Integer, primary_key=True)
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_item.id'), nullable=False)
    ingredient_id = db.Column(db.Integer, db.ForeignKey('ingredient.ingredient_id'), nullable=False)
    quantity_required = db.Column(db.Float, nullable=False)

    menu_item = db.relationship('MenuItem', backref='ingredients', lazy=True)
    ingredient = db.relationship('Ingredient', backref='menu_item_ingredients', lazy=True)

class Supplier(db.Model):
    __tablename__ = 'supplier'

    supplier_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    supplier_name = db.Column(db.String(100), nullable=False)
    supplier_email = db.Column(db.String(100), nullable=False)

    purchase_orders = db.relationship('PurchaseOrder', backref='supplier_rel', lazy=True)


class PurchaseOrder(db.Model):
    __tablename__ = 'purchase_order'

    purchase_order_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('supplier.supplier_id'), nullable=False)
    branch_id = db.Column(db.Integer, db.ForeignKey('branch.branch_id'), nullable=False)
    date_submitted = db.Column(db.Date, nullable=False)
    expected_delivery_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(50), nullable=False, default='Pending')
    delivery_date = db.Column(db.Date, nullable=True)
    total_cost = db.Column(db.Float, nullable=False, default=0.0)

    branch_rel = db.relationship('Branch', backref='purchase_orders', lazy=True)
    items = db.relationship('PurchaseOrderItem', backref='purchase_order', lazy=True, cascade='all, delete-orphan')


class PurchaseOrderItem(db.Model):
    __tablename__ = 'purchase_order_item'

    po_item_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    purchase_order_id = db.Column(db.Integer, db.ForeignKey('purchase_order.purchase_order_id'), nullable=False)
    ingredient_id = db.Column(db.Integer, db.ForeignKey('ingredient.ingredient_id'), nullable=False)
    item_quantity = db.Column(db.Float, nullable=False)
    unit_cost = db.Column(db.Float, nullable=False)
    is_perishable = db.Column(db.Boolean, nullable=False, default=False)
    expiration_date = db.Column(db.Date, nullable=True)

    ingredient_rel = db.relationship('Ingredient', backref='purchase_order_items', lazy=True)