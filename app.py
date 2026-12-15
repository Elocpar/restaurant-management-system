from datetime import datetime, timedelta

from flask import Flask, render_template, request, url_for, redirect, session, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from dotenv import load_dotenv

from authorize import role_required
import json
import os
from models import (db, User, Order, OrderItem, WasteLog, MenuItem, Branch, Ingredient, Recipe, RecipeIngredient,
                    MenuItemIngredient, Supplier, PurchaseOrder, PurchaseOrderItem)


app = Flask(__name__)
from google import genai
load_dotenv("config.env")



client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
app.secret_key = os.environ["FLASK_SECRET_KEY"]
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///class520.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def get_cart_totals():
    cart = session.get('cart', [])
    subtotal = round(sum(float(item['price']) * int(item.get('quantity', 1)) for item in cart), 2)
    tax = round(subtotal * 0.06, 2)
    total = round(subtotal + tax, 2)
    return cart, subtotal, tax, total

def get_inventory_waste_metrics():
    current_inventory_total = sum((ingredient.quantity or 0) for ingredient in Ingredient.query.all())
    logged_waste_total = sum((entry.quantity or 0) for entry in WasteLog.query.all())

    waste_percent = round((logged_waste_total / current_inventory_total) * 100, 1) if current_inventory_total > 0 else 0.0
    waste_by_location = []

    for branch in Branch.query.order_by(Branch.branch_id).all():
        branch_inventory_total = sum(
            (ingredient.quantity or 0)
            for ingredient in Ingredient.query.filter_by(branch_id=branch.branch_id).all()
        )
        branch_waste_total = sum(
            (entry.quantity or 0)
            for entry in WasteLog.query.filter_by(branch_id=branch.branch_id).all()
        )
        branch_waste_percent = round((branch_waste_total / branch_inventory_total) * 100, 1) if branch_inventory_total > 0 else 0.0

        waste_by_location.append({
            'branch_name': branch.branch_name,
            'waste_percent': branch_waste_percent,
            'waste_quantity': round(branch_waste_total, 2),
            'inventory_quantity': round(branch_inventory_total, 2)
        })

    highest_waste_location = max(waste_by_location, key=lambda metric: metric['waste_percent'], default=None)

    return {
        'inventory_waste_percent': waste_percent,
        'inventory_waste_quantity': round(logged_waste_total, 2),
        'tracked_inventory_quantity': round(current_inventory_total, 2),
        'waste_by_location': waste_by_location,
        'highest_waste_location': highest_waste_location['branch_name'] if highest_waste_location else 'No data',
        'highest_waste_percent': highest_waste_location['waste_percent'] if highest_waste_location else 0.0
    }

def get_owner_revenue_metrics():
    orders = Order.query.all()
    total_revenue = round(sum((order.total_price or 0) for order in orders), 2)

    today = datetime.now().date()
    current_month_start = today.replace(day=1)
    previous_month_end = current_month_start - timedelta(days=1)
    previous_month_start = previous_month_end.replace(day=1)

    current_month_revenue = round(sum(
        (order.total_price or 0)
        for order in orders
        if order.order_time and order.order_time.date() >= current_month_start
    ), 2)
    previous_month_revenue = round(sum(
        (order.total_price or 0)
        for order in orders
        if order.order_time and previous_month_start <= order.order_time.date() <= previous_month_end
    ), 2)

    if previous_month_revenue > 0:
        revenue_change = round(((current_month_revenue - previous_month_revenue) / previous_month_revenue) * 100, 1)
        revenue_note = f"{revenue_change:+.1f}% vs last month"
    elif current_month_revenue > 0:
        revenue_note = "Sales logged this month; no sales last month"
    else:
        revenue_note = "No sales logged yet"

    branch_names = [branch.branch_name for branch in Branch.query.order_by(Branch.branch_id).all()]
    month_starts = []
    cursor = current_month_start
    for _ in range(6):
        month_starts.append(cursor)
        cursor = (cursor - timedelta(days=1)).replace(day=1)
    month_starts.reverse()

    month_labels = [month.strftime('%b %Y') for month in month_starts]
    revenue_by_branch = {branch_name: [0.0 for _ in month_starts] for branch_name in branch_names}
    revenue_totals_by_branch = {branch_name: {'revenue': 0.0, 'order_count': 0} for branch_name in branch_names}
    month_index = {month.strftime('%Y-%m'): index for index, month in enumerate(month_starts)}

    for order in orders:
        if not order.branch_rel:
            continue

        branch_name = order.branch_rel.branch_name
        order_total = float(order.total_price or 0)
        revenue_totals_by_branch[branch_name]['revenue'] += order_total
        revenue_totals_by_branch[branch_name]['order_count'] += 1

        if order.order_time:
            month_key = order.order_time.strftime('%Y-%m')
            if month_key in month_index:
                revenue_by_branch[branch_name][month_index[month_key]] += order_total

    for branch_name in revenue_by_branch:
        revenue_by_branch[branch_name] = [round(value, 2) for value in revenue_by_branch[branch_name]]

    revenue_by_location = [
        {
            'branch_name': branch_name,
            'revenue': round(metrics['revenue'], 2),
            'order_count': metrics['order_count']
        }
        for branch_name, metrics in revenue_totals_by_branch.items()
    ]
    leading_location = max(revenue_by_location, key=lambda metric: metric['revenue'], default=None)

    return {
        'overall_revenue': total_revenue,
        'overall_revenue_note': revenue_note,
        'revenue_chart_labels': month_labels,
        'revenue_chart_series': revenue_by_branch,
        'revenue_by_location': revenue_by_location,
        'leading_revenue_location': leading_location['branch_name'] if leading_location else 'No data',
        'leading_revenue_amount': leading_location['revenue'] if leading_location else 0.0
    }

def get_transaction_accuracy_metrics():
    orders = Order.query.all()
    total_transactions = len(orders)

    if total_transactions == 0:
        return {
            'transaction_accuracy_percent': 0.0,
            'transaction_accuracy_note': 'No transactions recorded yet',
            'accuracy_by_location': [],
            'leading_accuracy_location': 'No data',
            'leading_accuracy_percent': 0.0
        }

    valid_statuses = {'Placed', 'Preparing', 'Ready for Pickup', 'Completed', 'Cancelled'}
    accurate_transactions = 0
    accuracy_by_branch = {}

    for order in orders:
        has_required_order_fields = (
            bool((order.customer_name or '').strip()) and
            order.order_time is not None and
            order.status in valid_statuses and
            order.total_price is not None and
            order.branch_id is not None and
            order.staff_id is not None
        )
        has_valid_fulfillment_time = (
            order.fulfillment_time is None or
            (order.order_time is not None and order.fulfillment_time >= order.order_time)
        )
        completed_order_is_fulfilled = order.status != 'Completed' or order.fulfillment_time is not None
        has_valid_items = bool(order.items) and all(
            bool((item.item_name or '').strip()) and
            item.unit_price is not None and
            item.quantity is not None and
            item.quantity > 0
            for item in order.items
        )

        if (
            has_required_order_fields and
            has_valid_fulfillment_time and
            completed_order_is_fulfilled and
            has_valid_items
        ):
            accurate_transactions += 1
            is_accurate = True
        else:
            is_accurate = False

        branch_name = order.branch_rel.branch_name if order.branch_rel else 'Unknown'
        if branch_name not in accuracy_by_branch:
            accuracy_by_branch[branch_name] = {'accurate': 0, 'total': 0}
        accuracy_by_branch[branch_name]['total'] += 1
        if is_accurate:
            accuracy_by_branch[branch_name]['accurate'] += 1

    accuracy_percent = round((accurate_transactions / total_transactions) * 100, 1)
    accuracy_by_location = [
        {
            'branch_name': branch_name,
            'accurate_count': metrics['accurate'],
            'total_count': metrics['total'],
            'accuracy_percent': round((metrics['accurate'] / metrics['total']) * 100, 1) if metrics['total'] > 0 else 0.0
        }
        for branch_name, metrics in sorted(accuracy_by_branch.items())
    ]
    leading_location = max(accuracy_by_location, key=lambda metric: metric['accuracy_percent'], default=None)

    return {
        'transaction_accuracy_percent': accuracy_percent,
        'transaction_accuracy_note': f'{accurate_transactions} accurate records out of {total_transactions} transactions',
        'accuracy_by_location': accuracy_by_location,
        'leading_accuracy_location': leading_location['branch_name'] if leading_location else 'No data',
        'leading_accuracy_percent': leading_location['accuracy_percent'] if leading_location else 0.0
    }

#returns true if in stock or recipe has not yet been configured
def check_menu_item_availability(menu_item_id, branch_id):
    recipe = MenuItemIngredient.query.filter_by(menu_item_id=menu_item_id).all()
    if not recipe:
        return True  # No recipe defined, don't restrict

    for row in recipe:
        ingredient = Ingredient.query.filter_by(
            ingredient_name=row.ingredient.ingredient_name,
            branch_id=branch_id
        ).first()
        if ingredient is None or ingredient.quantity < row.quantity_required:
            return False
    return True



@app.route('/')
def homepage():
    return render_template('homepage.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            session['role'] = user.role
            session['username'] = user.username
            session['full_name'] = f"{user.first_name} {user.last_name}"
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid username or password')

    return render_template('login.html', error=None)


@app.route('/logout')
def logout():
    logout_user()
    session.clear()
    return redirect(url_for('homepage'))


@app.route('/dashboard')
@login_required
@role_required(['employee', 'manager', 'owner'])
def dashboard():
    role = current_user.role
    branch = current_user.branch

    if role == 'owner':
        base_query = Order.query
    else:
        base_query = Order.query.filter_by(branch_id=current_user.branch_id)

    all_orders = base_query.order_by(Order.order_time.desc())

    total_orders = all_orders.count()
    pending_orders = base_query.filter(Order.status.in_(['Placed', 'Preparing'])).count()
    ready_orders = base_query.filter_by(status='Ready for Pickup').count()
    completed_orders = base_query.filter_by(status='Completed').count()
    recent_orders = all_orders.limit(5).all()

    sales_today = 0
    sales_week = 0
    orders_today = 0
    low_stock_count = 0
    low_stock_items = []
    inventory_waste_percent = 0.0
    inventory_waste_quantity = 0.0
    tracked_inventory_quantity = 0.0
    waste_by_location = []
    highest_waste_location = 'No data'
    highest_waste_percent = 0.0
    overall_revenue = 0.0
    overall_revenue_note = "No sales logged yet"
    revenue_chart_labels = []
    revenue_chart_series = {}
    revenue_by_location = []
    leading_revenue_location = 'No data'
    leading_revenue_amount = 0.0
    transaction_accuracy_percent = 0.0
    transaction_accuracy_note = 'No transactions recorded yet'
    accuracy_by_location = []
    leading_accuracy_location = 'No data'
    leading_accuracy_percent = 0.0
    average_fulfillment_time = 0.0
    average_fulfillment_note = 'Average across all orders'
    fastest_fulfillment_location = 'N/A'
    fastest_fulfillment_time = 0.0
    fulfillment_by_location = []

    if role in ['manager', 'owner']:
        from datetime import date, timedelta
        today = date.today()
        week_start = today - timedelta(days=7)

        sales_today = round(sum(
            o.total_price for o in base_query.filter(
                db.func.date(Order.order_time) == today
            ).all()
        ), 2)

        sales_week = round(sum(
            o.total_price for o in base_query.filter(
                Order.order_time >= week_start
            ).all()
        ), 2)

        orders_today = base_query.filter(
            db.func.date(Order.order_time) == today
        ).count()

        if role == 'owner':
            low_stock_items = Ingredient.query.filter(
                Ingredient.quantity <= Ingredient.reorder_level
            ).all()
        else:
            low_stock_items = Ingredient.query.filter(
                Ingredient.branch_id == current_user.branch_id,
                Ingredient.quantity <= Ingredient.reorder_level
            ).all()
        low_stock_count = len(low_stock_items)

        if role == 'owner':
            waste_metrics = get_inventory_waste_metrics()
            inventory_waste_percent = waste_metrics['inventory_waste_percent']
            inventory_waste_quantity = waste_metrics['inventory_waste_quantity']
            tracked_inventory_quantity = waste_metrics['tracked_inventory_quantity']
            waste_by_location = waste_metrics['waste_by_location']
            highest_waste_location = waste_metrics['highest_waste_location']
            highest_waste_percent = waste_metrics['highest_waste_percent']

            revenue_metrics = get_owner_revenue_metrics()
            overall_revenue = revenue_metrics['overall_revenue']
            overall_revenue_note = revenue_metrics['overall_revenue_note']
            revenue_chart_labels = revenue_metrics['revenue_chart_labels']
            revenue_chart_series = revenue_metrics['revenue_chart_series']
            revenue_by_location = revenue_metrics['revenue_by_location']
            leading_revenue_location = revenue_metrics['leading_revenue_location']
            leading_revenue_amount = revenue_metrics['leading_revenue_amount']

            accuracy_metrics = get_transaction_accuracy_metrics()
            transaction_accuracy_percent = accuracy_metrics['transaction_accuracy_percent']
            transaction_accuracy_note = accuracy_metrics['transaction_accuracy_note']
            accuracy_by_location = accuracy_metrics['accuracy_by_location']
            leading_accuracy_location = accuracy_metrics['leading_accuracy_location']
            leading_accuracy_percent = accuracy_metrics['leading_accuracy_percent']

            # Average fulfillment time
            completed = Order.query.filter(
                Order.status == 'Completed',
                Order.fulfillment_time != None,
                Order.order_time != None
            ).all()

            if completed:
                valid_completed = [o for o in completed if o.fulfillment_time > o.order_time]
                if valid_completed:
                    total_minutes = sum(
                        (o.fulfillment_time - o.order_time).total_seconds() / 60
                        for o in valid_completed
                    )
                    average_fulfillment_time = round(total_minutes / len(valid_completed), 1)

            # Fulfillment by location
            branches = Branch.query.all()
            for b in branches:
                branch_completed = Order.query.filter(
                    Order.status == 'Completed',
                    Order.branch_id == b.branch_id,
                    Order.fulfillment_time != None,
                    Order.order_time != None
                ).all()
                valid = [o for o in branch_completed if o.fulfillment_time > o.order_time]
                if valid:
                    avg = round(sum(
                        (o.fulfillment_time - o.order_time).total_seconds() / 60
                        for o in valid
                    ) / len(valid), 1)
                    fulfillment_by_location.append({
                        'branch_name': b.branch_name,
                        'average_minutes': avg,
                        'order_count': len(valid)
                    })

            if fulfillment_by_location:
                fastest = min(fulfillment_by_location, key=lambda x: x['average_minutes'])
                fastest_fulfillment_location = fastest['branch_name']
                fastest_fulfillment_time = fastest['average_minutes']
                average_fulfillment_note = 'Average across all locations'

    return render_template('dashboard.html',
                           role=role,
                           branch=branch,
                           total_orders=total_orders,
                           pending_orders=pending_orders,
                           ready_orders=ready_orders,
                           completed_orders=completed_orders,
                           recent_orders=recent_orders,
                           sales_today=sales_today,
                           sales_week=sales_week,
                           orders_today=orders_today,
                           low_stock_count=low_stock_count,
                           low_stock_items=low_stock_items,
                           inventory_waste_percent=inventory_waste_percent,
                           inventory_waste_quantity=inventory_waste_quantity,
                           tracked_inventory_quantity=tracked_inventory_quantity,
                           waste_by_location=waste_by_location,
                           highest_waste_location=highest_waste_location,
                           highest_waste_percent=highest_waste_percent,
                           overall_revenue=overall_revenue,
                           overall_revenue_note=overall_revenue_note,
                           revenue_chart_labels=revenue_chart_labels,
                           revenue_chart_series=revenue_chart_series,
                           revenue_by_location=revenue_by_location,
                           leading_revenue_location=leading_revenue_location,
                           leading_revenue_amount=leading_revenue_amount,
                           transaction_accuracy_percent=transaction_accuracy_percent,
                           transaction_accuracy_note=transaction_accuracy_note,
                           accuracy_by_location=accuracy_by_location,
                           leading_accuracy_location=leading_accuracy_location,
                           leading_accuracy_percent=leading_accuracy_percent,
                           average_fulfillment_time=average_fulfillment_time,
                           average_fulfillment_note=average_fulfillment_note,
                           fastest_fulfillment_location=fastest_fulfillment_location,
                           fastest_fulfillment_time=fastest_fulfillment_time,
                           fulfillment_by_location=fulfillment_by_location)


@app.route('/api/dashboard/inventory-waste')
@login_required
@role_required(['owner'])
def inventory_waste_api():
    return get_inventory_waste_metrics()


@app.route('/chatbot')
@login_required
@role_required(['employee', 'manager', 'owner'])
def chatbot():
    return render_template('chatbot.html', role=current_user.role)


@app.route('/chatbot2')
@login_required
@role_required(['employee', 'manager', 'owner'])
def chatbot2():
    return render_template('chatbot2.html', role=current_user.role)

def classify_chatbot_intent(message):
    msg = message.lower()
    low_stock_phrases = [
        "low stock",
        "low in stock",
        "items are low",
        "items are low in stock",
        "what's low",
        "whats low",
        "what is low",
        "running low",
        "below reorder",
        "reorder level",
        "need to reorder"
    ]

    if any(phrase in msg for phrase in low_stock_phrases):
        return "manager"

    owner_intents = [
        "compare sales", "sales between", "between college park and rockville",
        "college park vs rockville", "rockville vs college park",
        "overall revenue", "total revenue", "company revenue",
        "kpi", "kpis", "overall kpi",
        "waste percentage", "waste percentages", "across both branches",
        "all employees", "all branches",
        "executive summary", "executive data"
    ]

    manager_intents = [
        "today's sales", "todays sales", "sales total", "sales totals",
        "how much did we make", "money did we make",
        "low stock", "running low", "below reorder", "reorder level",
        "add ingredient", "edit ingredient", "manage ingredients",
        "manage recipes", "recipe management", "generate sales report",
        "sales report", "manage employees", "employee management",
        "supplier order", "supplier orders", "purchase order", "process supplier"
    ]

    employee_intents = [
        "ingredient", "in stock", "how much", "inventory",
        "log waste", "waste",
        "update order status", "order status",
        "navigate", "navigation", "where do i go", "how do i",
        "pending orders", "pending", "ready for pickup", "ready orders"
    ]

    if any(term in msg for term in owner_intents):
        return "owner"
    if any(term in msg for term in manager_intents):
        return "manager"
    if any(term in msg for term in employee_intents):
        return "employee"

    return "general"

@app.route('/api/chatbot', methods=['POST'])
@login_required
@role_required(['employee', 'manager', 'owner'])
def chatbot_api():
    try:
        data = request.get_json() or {}
        user_message = data.get('message', '').strip()

        user_role = current_user.role

        intent_level = classify_chatbot_intent(user_message)


        role_rank = {
            "employee": 1,
            "manager": 2,
            "owner": 3
        }

        intent_rank = {
            "general": 1,
            "employee": 1,
            "manager": 2,
            "owner": 3
        }

        if intent_rank[intent_level] > role_rank[user_role]:
            return {
                "reply": "You do not have access to that information based on your role."
            }, 200

        role_permissions = {
            "employee": """
            Employees can ask about:
            - how much of an ingredient is in stock
            - how to log waste
            - how to update an order status
            - how to navigate the system
            - what orders are pending or ready for pickup

            Employees cannot access:
            - sales totals
            - supplier orders
            - recipe management
            - employee management
            - KPIs or executive data
            - data from other branches
            """,

            "manager": """
            Managers can ask everything employees can, plus:
            - today's sales totals (their branch only)
            - items low in stock (their branch only)
            - how to add or edit ingredients
            - how to manage recipes
            - how to generate sales reports
            - how to manage employees at their branch
            - how to process supplier orders

            Managers cannot access:
            - company-wide comparisons
            - executive KPIs
            - other branch data
            - system-wide employee management
            """,

            "owner": """
            Owners can ask everything managers can, plus:
            - compare sales between College Park and Rockville
            - view overall revenue and KPIs
            - view waste percentages across branches
            - manage all employees across branches
            - access executive summary data
            """
        }

        role_rules = role_permissions.get(user_role, role_permissions["employee"])


        if user_role == 'owner':
            ingredients = Ingredient.query.order_by(Ingredient.branch_id, Ingredient.ingredient_name).all()
            branch_orders = Order.query.order_by(Order.order_time.desc()).limit(10).all()
            revenue_metrics = get_owner_revenue_metrics()
            revenue_context = "\n".join(
                f"- {location['branch_name']}: ${location['revenue']:,.2f} across {location['order_count']} transactions"
                for location in revenue_metrics['revenue_by_location']
            )
            branch_scope_label = 'all branches'
            branch_access_rule = (
                '- Owners can access all branch data, including College Park and Rockville.\n'
                '- If asked about a specific branch, answer using that branch data when it is provided.'
            )
        else:
            ingredients = Ingredient.query.filter_by(branch_id=current_user.branch_id).all()
            branch_orders = Order.query.filter_by(branch_id=current_user.branch_id).order_by(Order.order_time.desc()).limit(10).all()
            revenue_context = 'Revenue totals are not provided for this role.'
            branch_scope_label = f'{current_user.branch} branch only'
            branch_access_rule = (
                f'- CRITICAL: You only have access to {current_user.branch} branch data. NEVER mention or reveal data from other branches.\n'
                f'- If asked about another branch, say "I only have access to {current_user.branch} data."'
            )

        ingredient_list = ", ".join(
            [f"{i.ingredient_name} ({i.branch_rel.branch_name if i.branch_rel else 'Unknown'}: {i.quantity} {i.unit})" for i in ingredients]
        ) if ingredients else "No ingredients found."

        order_list = ", ".join(
            [f"Order #{o.id} - {o.branch_rel.branch_name if o.branch_rel else 'Unknown'} - {o.customer_name} - {o.status} - ${o.total_price}" for o in branch_orders]
        ) if branch_orders else "No recent orders."

        # Menu items are global (same across branches)
        ice_creams = MenuItem.query.filter_by(category='ice_cream', available=True).all()
        drinks = MenuItem.query.filter_by(category='drink', available=True).all()
        desserts = MenuItem.query.filter_by(category='dessert', available=True).all()

        ice_cream_list = ", ".join([f"{i.name} (${i.price})" for i in ice_creams])
        drink_list = ", ".join([f"{i.name} (${i.price})" for i in drinks])
        dessert_list = ", ".join([f"{i.name} (${i.price})" for i in desserts])

        prompt = f"""
        You are an internal assistant for Class 520 employees.

        User role: {user_role}
        User branch: {current_user.branch}

        Role permissions:
        {role_rules}

        You help with:
        - inventory
        - orders
        - menu items
        - store operations

        Current Menu (same across all branches):
        Ice Cream: {ice_cream_list}
        Drinks: {drink_list}
        Desserts: {dessert_list}

        Ingredients available for {branch_scope_label}:
        {ingredient_list}

        Recent orders for {branch_scope_label}:
        {order_list}

        Revenue summary:
        {revenue_context}

        Employee question:
        {user_message}

        Rules:
        {branch_access_rule}
        - Only use the provided data — do NOT make up information
        - Keep responses short and helpful
        - You are for INFORMATION ONLY — you cannot place, modify, or cancel orders
        - If someone asks to place an order, tell them to use the order page instead
        - Do not confirm or imply that any action has been taken
        - Follow the role permissions above strictly.
        - If the user asks for something outside their role, say they do not have access.
        - Do NOT reveal restricted information even if asked indirectly.
        """

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        reply_text = response.text if response.text else "I couldn't generate a response."

        return {"reply": reply_text}

    except Exception as e:
        print("CHATBOT ERROR:", e)
        return {"reply": f"Chatbot error: {str(e)}"}, 500

@app.route('/order')
def order():
    cart, subtotal, tax, total = get_cart_totals()
    ice_creams     = MenuItem.query.filter_by(category='ice_cream',    available=True).all()
    yogurt_drinks  = MenuItem.query.filter_by(category='drink', drink_type='yogurt',     available=True).all()
    milk_teas      = MenuItem.query.filter_by(category='drink', drink_type='milk_tea',   available=True).all()
    fruit_teas     = MenuItem.query.filter_by(category='drink', drink_type='fruit_tea',  available=True).all()
    smoothies      = MenuItem.query.filter_by(category='drink', drink_type='smoothie',   available=True).all()
    desserts       = MenuItem.query.filter_by(category='dessert',      available=True).all()
    toppings_free  = MenuItem.query.filter_by(category='topping_free', available=True).all()
    toppings_paid  = MenuItem.query.filter_by(category='topping_paid', available=True).all()
    branches        = Branch.query.all()

    if current_user.is_authenticated:
        if current_user.role in ['employee', 'manager']:
            session['pickup_location'] = current_user.branch
            session.modified = True
            location_locked = True

        elif current_user.role == 'owner':
            location_locked = False

            # ensure key exists but don't overwrite choice
            if 'pickup_location' not in session:
                session['pickup_location'] = ''

    else:
        location_locked = False

    pickup_location = session.get('pickup_location', '')

    # Build set of unavailable menu item IDs based on branch inventory
    unavailable_ids = set()
    pickup_location = session.get('pickup_location', '')
    if pickup_location:
        branch_obj = Branch.query.filter_by(branch_name=pickup_location).first()
        if branch_obj:
            all_items = ice_creams + yogurt_drinks + milk_teas + fruit_teas + smoothies + desserts
            for item in all_items:
                if not check_menu_item_availability(item.id, branch_obj.branch_id):
                    unavailable_ids.add(item.id)

    return render_template('order.html',
       subtotal=subtotal, tax=tax, total=total,
       ice_creams=ice_creams, yogurt_drinks=yogurt_drinks,
       milk_teas=milk_teas, fruit_teas=fruit_teas,
       smoothies=smoothies, desserts=desserts,
       toppings_free=toppings_free, toppings_paid=toppings_paid,
       branches=branches,
       pickup_location=pickup_location,
       location_locked=location_locked,
       unavailable_ids=unavailable_ids
    )

#remove from cart functionality
@app.route('/remove-from-cart/<int:index>', methods=['POST'])
def remove_from_cart(index):
    if 'cart' in session:
        session['cart'].pop(index)
        session.modified = True
    return redirect(url_for('order'))

#Update order quantity
@app.route('/update-cart-quantity/<int:index>', methods=['POST'])
def update_cart_quantity(index):
    action = request.form.get('action')
    if 'cart' in session and index < len(session['cart']):
        current_qty = int(session['cart'][index].get('quantity', 1))
        if action == 'increase':
            session['cart'][index]['quantity'] = current_qty + 1
        elif action == 'decrease':
            if current_qty > 1:
                session['cart'][index]['quantity'] = current_qty - 1
            else:
                session['cart'].pop(index)
        session.modified = True
    return redirect(url_for('order'))

#edit cart
@app.route('/edit-cart-item/<int:index>', methods=['POST'])
def edit_cart_item(index):
    if 'cart' in session and index < len(session['cart']):
        item = session['cart'][index]
        item_id = item.get('item_id')
        if item_id:
            return redirect(url_for('item_detail', menu_item_id=item_id, edit_index=index))
    return redirect(url_for('order'))


@app.route('/item/<int:menu_item_id>')
def item_detail(menu_item_id):
    item = MenuItem.query.get_or_404(menu_item_id)
    toppings_free = MenuItem.query.filter_by(category='topping_free', available=True).all()
    toppings_paid = MenuItem.query.filter_by(category='topping_paid', available=True).all()
    drizzles      = MenuItem.query.filter_by(category='drizzle',      available=True).all()
    waffle_bowl   = MenuItem.query.filter_by(category='waffle_bowl',  available=True).first()
    split         = MenuItem.query.filter_by(category='split',        available=True).first()


    edit_index = request.args.get('edit_index', type=int)
    existing = session['cart'][edit_index] if edit_index is not None and 'cart' in session and edit_index < len(
        session['cart']) else None

    return render_template('item_detail.html',
                           item=item,
                           toppings_free=toppings_free,
                           toppings_paid=toppings_paid,
                           drizzles=drizzles,
                           waffle_bowl=waffle_bowl,
                           split=split,
                           existing=existing,
                           edit_index=edit_index
                           )

@app.route('/menu')
def menu():
    ice_creams     = MenuItem.query.filter_by(category='ice_cream',    available=True).all()
    yogurt_drinks  = MenuItem.query.filter_by(category='drink', drink_type='yogurt',     available=True).all()
    milk_teas      = MenuItem.query.filter_by(category='drink', drink_type='milk_tea',   available=True).all()
    fruit_teas     = MenuItem.query.filter_by(category='drink', drink_type='fruit_tea',  available=True).all()
    smoothies      = MenuItem.query.filter_by(category='drink', drink_type='smoothie',   available=True).all()
    desserts       = MenuItem.query.filter_by(category='dessert',      available=True).all()
    toppings_free  = MenuItem.query.filter_by(category='topping_free', available=True).all()
    toppings_paid  = MenuItem.query.filter_by(category='topping_paid', available=True).all()
    return render_template('order.html',
        ice_creams=ice_creams,
        yogurt_drinks=yogurt_drinks,
        milk_teas=milk_teas,
        fruit_teas=fruit_teas,
        smoothies=smoothies,
        desserts=desserts,
        toppings_free=toppings_free,
        toppings_paid=toppings_paid
    )


@app.route('/add-custom-to-cart', methods=['POST'])
def add_custom_to_cart():
    if 'cart' not in session:
        session['cart'] = []

    edit_index = request.form.get('edit_index', type=int)
    if edit_index is not None and edit_index < len(session['cart']):
        session['cart'].pop(edit_index)

    item_name = request.form.get('item_name')
    item_category = request.form.get('item_category')
    item_id = request.form.get('item_id')
    price = float(request.form.get('base_price'))

    if item_category == 'drink':
        ice_level = request.form.get('ice_level')
        pearls = request.form.get('pearls')
        drink_toppings = request.form.getlist('drink_toppings')

        if pearls == 'Yes, with Pearls':
            price += 0.50

        topping_prices = {
            'Red bean': 0.75,
            'Lychee jelly': 0.75,
            'Mango pop': 0.75,
            'Strawberry popping': 0.50
        }

        for topping in drink_toppings:
            if topping in topping_prices:
                price += topping_prices[topping]

        session['cart'].append({
            'name': f"{item_name} ({ice_level}, {pearls})",
            'price': round(price, 2),
            'drink_toppings': drink_toppings,
            'item_id': item_id,
            'quantity': 1
        })

    else:
        size = request.form.get('size')
        toppings = request.form.getlist('toppings')
        extra_toppings = request.form.getlist('extra_toppings')
        waffle_bowl = request.form.get('waffle_bowl')
        split = request.form.get('split')
        special_instructions = request.form.get('special_instructions')
        drizzle = request.form.get('drizzle')

        if waffle_bowl:
            price += 0.85
        if split:
            price += 0.50
        for _ in extra_toppings:
            price += 0.75

        session['cart'].append({
            'name': item_name,
            'price': round(price, 2),
            'toppings': toppings,
            'extra_toppings': extra_toppings,
            'drizzle': drizzle,
            'waffle_bowl': waffle_bowl,
            'split': split,
            'special_instructions': special_instructions,
            'item_id': item_id,
            'quantity': 1
        })

    session.modified = True
    return redirect(url_for('order'))


@app.route('/add-to-cart', methods=['POST'])
def add_to_cart():
    item_name = request.form.get('item_name')
    item_price = request.form.get('item_price')
    item_id = request.form.get('item_id')
    quantity = int(request.form.get('quantity', 1))

    if 'cart' not in session:
        session['cart'] = []

    # If same item already in cart, increase quantity instead of adding duplicate
    for item in session['cart']:
        if item.get('item_id') == item_id and not item.get('toppings') and not item.get('drink_toppings'):
            item['quantity'] = int(item.get('quantity', 1)) + quantity
            session.modified = True
            return redirect(url_for('order'))

    session['cart'].append({
        'name': item_name,
        'price': item_price,
        'item_id': item_id,
        'quantity': quantity
    })
    session.modified = True
    return redirect(url_for('order'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if not session.get('pickup_location'):
        flash('Please select a location before proceeding to checkout.')
        return redirect(url_for('order'))

    is_inperson = current_user.is_authenticated

    cart, subtotal, tax, total = get_cart_totals()
    location = session.get('pickup_location', '')
    return render_template('checkout.html',
                           cart=cart, subtotal=subtotal, tax=tax, total=total,
                           location=location,
                           is_inperson=is_inperson
                           )

@app.route('/receipt/<int:order_id>')
def receipt(order_id):
    if not current_user.is_authenticated:
        last_order = session.get('last_order', {})
        if last_order.get('order_id') != order_id:
            flash('You do not have permission to view that receipt.')
            return redirect(url_for('homepage'))

    order = Order.query.get_or_404(order_id)
    checkout_info = session.get('checkout', {})

    # Build cart from DB order items
    cart = []
    for oi in order.items:
        item_dict = {
            'name': oi.item_name,
            'price': oi.unit_price,
            'quantity': oi.quantity if oi.quantity else 1,
        }
        if oi.customizations:
            item_dict.update(json.loads(oi.customizations))
        cart.append(item_dict)

    # If no line items, show order total directly
    if cart:
        subtotal = round(sum(float(i['price']) * int(i.get('quantity', 1)) for i in cart), 2)
        tax = round(subtotal * 0.06, 2)
        total = round(subtotal + tax, 2)
    else:
        total = round(float(order.total_price), 2)
        tax = round(total - total / 1.06, 2)
        subtotal = round(total - tax, 2)

    # Always use the order's actual customer name, ignore session
    checkout_info = {'customer_name': order.customer_name}

    return render_template('receipt.html',
                           order_id=order_id,
                           order=order,
                           cart=cart,
                           subtotal=subtotal,
                           tax=tax,
                           total=total,
                           location=order.branch_rel.branch_name if order.branch_rel else 'N/A',
                           checkout_info=checkout_info)


@app.route('/set-location', methods=['POST'])
def set_location():
    session['pickup_location'] = request.form.get('pickup_location')
    session.modified = True
    return redirect(url_for('order'))

@app.route('/clear-cart')
def clear_cart():
    session['cart'] = []
    session.modified = True
    return '', 204

@app.route('/store-paypal-order', methods=['POST'])
def store_paypal_order():
    customer_name = request.form.get('customer_name')
    phone = request.form.get('phone')
    pickup_time = request.form.get('pickup_time')
    special_instructions = request.form.get('special_instructions')

    cart, subtotal, tax, total = get_cart_totals()
    location = session.get('pickup_location', 'College Park')
    branch = Branch.query.filter_by(branch_name=location).first()

    is_inperson = current_user.is_authenticated

    if is_inperson:
        staff = current_user
    else:
        branch_to_username = {
            'College Park': 'CPOnline',
            'Rockville': 'RVOnline',
        }
        placeholder_username = branch_to_username.get(location, 'CPOnline')
        staff = User.query.filter_by(username=placeholder_username).first()

    new_order = Order(
        customer_name=customer_name,
        phone=phone if not is_inperson else None,
        order_time=datetime.now(),
        status='Placed',
        total_price=total,
        order_notes=special_instructions or None,
        branch_id=branch.branch_id,
        staff_id=staff.id
    )
    db.session.add(new_order)
    db.session.flush()

    for cart_item in cart:
        qty = int(cart_item.get('quantity', 1))
        customization_data = {
            k: v for k, v in cart_item.items()
            if k not in ('name', 'price', 'item_id', 'quantity')
        }
        order_item = OrderItem(
            order_id=new_order.id,
            menu_item_id=int(cart_item['item_id']) if cart_item.get('item_id') else None,
            item_name=cart_item.get('name', ''),
            unit_price=float(cart_item.get('price', 0)),
            quantity=qty,
            customizations=json.dumps(customization_data) if customization_data else None
        )
        db.session.add(order_item)

    real_order_id = new_order.id
    db.session.commit()
    real_order_id = new_order.id

    session['checkout'] = {
        'customer_name': customer_name,
        'phone': phone,
        'pickup_time': pickup_time,
        'special_instructions': special_instructions,
    }

    session['last_order'] = {
        'order_id': real_order_id,
        'location': location
    }

    session.modified = True
    return {"order_id": real_order_id}, 200

@app.route('/manage-orders')
@login_required
@role_required(['employee', 'manager', 'owner'])
def manage_orders():
    selected_branch = request.args.get('branch')
    page = request.args.get('page', 1, type=int)
    branches = Branch.query.all()

    if current_user.role == 'owner':
        if selected_branch and selected_branch != 'all':
            branch = Branch.query.filter_by(branch_name=selected_branch).first_or_404()
            query = Order.query.filter_by(branch_id=branch.branch_id).order_by(Order.order_time.desc())
        else:
            query = Order.query.order_by(Order.order_time.desc())
    else:
        query = Order.query.filter_by(branch_id=current_user.branch_id).order_by(Order.order_time.desc())

    pagination = query.paginate(page=page, per_page=50, error_out=False)
    orders = pagination.items
    has_more = pagination.has_next

    return render_template('manage_orders.html', orders=orders, selected_branch=selected_branch,
                           branches=branches, page=page, has_more=has_more)

@app.route("/ingredients")
@login_required
@role_required(['employee', 'manager', 'owner'])
def ingredients():
    branch_filter = request.args.get('branch', 'All')
    branches = Branch.query.all()

    if current_user.role in ['employee', 'manager']:
        ingredient_list = Ingredient.query.filter_by(branch_id=current_user.branch_id).all()
        branch_filter = current_user.branch  # ensures UI shows correct branch

    elif branch_filter == 'All':
        ingredient_list = Ingredient.query.all()
    else:
        branch_obj = Branch.query.filter_by(branch_name=branch_filter).first()
        ingredient_list = Ingredient.query.filter_by(branch_id=branch_obj.branch_id).all() if branch_obj else []

    return render_template(
        "ingredients.html",
        ingredients=ingredient_list,
        branches=branches,
        branch_filter=branch_filter,
        role=current_user.role
    )

@app.route("/suppliers")
@login_required
@role_required(['employee', 'manager', 'owner'])
def suppliers():
    supplier_list = Supplier.query.order_by(Supplier.supplier_id).all()
    edit_supplier_id = request.args.get("edit_supplier_id", type=int)
    supplier_edit_item = Supplier.query.get(edit_supplier_id) if edit_supplier_id else None
    return render_template(
        "supplier.html",
        suppliers=supplier_list,
        supplier_edit_item=supplier_edit_item,
        role=current_user.role
    )


@app.route("/order-schedule")
@login_required
@role_required(['employee', 'manager', 'owner'])
def order_schedule():
    branches = Branch.query.all()

    if current_user.role == 'owner':
        selected_branch_id = request.args.get('branch_id', type=int) or branches[0].branch_id
    else:
        selected_branch_id = current_user.branch_id

    selected_branch = Branch.query.get_or_404(selected_branch_id)
    pos = PurchaseOrder.query.filter_by(branch_id=selected_branch_id).order_by(
        PurchaseOrder.date_submitted.desc()).all()
    suppliers = Supplier.query.order_by(Supplier.supplier_name).all()

    edit_po_id = request.args.get("edit_po_id", type=int)
    edit_po = PurchaseOrder.query.get(edit_po_id) if edit_po_id else None

    return render_template(
        "order_schedule.html",
        purchase_orders=pos,
        suppliers=suppliers,
        branches=branches,
        selected_branch=selected_branch,
        edit_po=edit_po,
        role=current_user.role
    )


@app.route("/ingredients/add", methods=["GET", "POST"])
@login_required
@role_required(['manager', 'owner'])
def add_ingredient():
    branches = Branch.query.all()

    if request.method == "POST":
        requested_branch_id = int(request.form.get("branch_id"))

        is_perishable = request.form.get("is_perishable") == "on"
        expiration_date = None

        if is_perishable and request.form.get("expiration_date"):
            expiration_date = datetime.strptime(
                request.form.get("expiration_date"), "%Y-%m-%d"
            ).date()

        new_ingredient = Ingredient(
            branch_id=int(request.form.get("branch_id")),
            ingredient_name=request.form.get("ingredient_name"),
            unit=request.form.get("unit"),
            quantity=float(request.form.get("quantity")),
            cost_per_unit=float(request.form.get("cost_per_unit")),
            reorder_level=float(request.form.get("reorder_level")),
            reorder_quantity=float(request.form.get("reorder_quantity")),
            last_updated=datetime.now(),
            is_perishable=is_perishable,
            expiration_date=expiration_date
        )

        db.session.add(new_ingredient)
        db.session.commit()
        flash("Ingredient added successfully.")
        return redirect(url_for("ingredients"))

    return render_template("add_ingredient.html", branches=branches)


@app.route("/ingredients/<int:ingredient_id>/edit", methods=["GET", "POST"])
@login_required
@role_required(['manager', 'owner'])
def edit_ingredient(ingredient_id):
    ingredient = Ingredient.query.get_or_404(ingredient_id)

    if current_user.role == 'manager' and ingredient.branch_id != current_user.branch_id:
        flash("Managers can only edit ingredients at their own branch.")
        return redirect(url_for("ingredients"))

    branches = Branch.query.all()

    if current_user.role == 'manager':
        branches = Branch.query.filter_by(branch_id=current_user.branch_id).all()

    if request.method == "POST":
        requested_branch_id = int(request.form.get("branch_id"))

        if current_user.role == 'manager' and requested_branch_id != current_user.branch_id:
            flash("Managers can only assign ingredients to their own branch.")
            return redirect(url_for("ingredients"))

        is_perishable = request.form.get("is_perishable") == "on"
        expiration_date = None
        if is_perishable and request.form.get("expiration_date"):
            expiration_date = datetime.strptime(
                request.form.get("expiration_date"), "%Y-%m-%d"
            ).date()

        ingredient.branch_id = int(request.form.get("branch_id"))
        ingredient.ingredient_name = request.form.get("ingredient_name")
        ingredient.unit = request.form.get("unit")
        ingredient.quantity = float(request.form.get("quantity"))
        ingredient.cost_per_unit = float(request.form.get("cost_per_unit"))
        ingredient.reorder_level = float(request.form.get("reorder_level"))
        ingredient.reorder_quantity = float(request.form.get("reorder_quantity"))
        ingredient.last_updated = datetime.now()
        ingredient.is_perishable = is_perishable
        ingredient.expiration_date = expiration_date

        db.session.commit()
        flash("Ingredient updated successfully.")
        return redirect(url_for("ingredients"))

    return render_template("edit_ingredient.html", ingredient=ingredient, branches=branches)


@app.route("/ingredients/<int:ingredient_id>/delete", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def delete_ingredient(ingredient_id):
    ingredient = Ingredient.query.get_or_404(ingredient_id)

    if current_user.role == 'manager' and ingredient.branch_id != current_user.branch_id:
        flash("Managers can only delete ingredients at their own branch.")
        return redirect(url_for("ingredients"))

    MenuItemIngredient.query.filter_by(ingredient_id=ingredient_id).delete()

    db.session.delete(ingredient)
    db.session.commit()

    flash("Ingredient deleted successfully.")
    return redirect(url_for("ingredients"))

@app.route("/suppliers/add", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def add_supplier():
    new_supplier = Supplier(
        supplier_name=request.form.get("supplier_name", "").strip(),
        supplier_email=request.form.get("supplier_email", "").strip()
    )
    db.session.add(new_supplier)
    db.session.commit()
    flash("Supplier added successfully.")
    return redirect(url_for("suppliers"))


@app.route("/suppliers/<int:supplier_id>/edit", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def edit_supplier(supplier_id):
    supplier = Supplier.query.get_or_404(supplier_id)
    supplier.supplier_name = request.form.get("supplier_name", "").strip()
    supplier.supplier_email = request.form.get("supplier_email", "").strip()
    db.session.commit()
    flash("Supplier updated successfully.")
    return redirect(url_for("suppliers"))


@app.route("/suppliers/<int:supplier_id>/delete", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def delete_supplier(supplier_id):
    supplier = Supplier.query.get_or_404(supplier_id)

    # Delete related purchase orders first
    PurchaseOrder.query.filter_by(supplier_id=supplier_id).delete()

    db.session.delete(supplier)
    db.session.commit()
    flash("Supplier deleted successfully.")
    return redirect(url_for("suppliers"))


@app.route("/order-schedule/add", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def add_order_schedule():
    post_branch_id = request.form.get('branch_id', type=int)
    if current_user.role != 'owner':
        post_branch_id = current_user.branch_id

    if not post_branch_id:
        flash("Select a branch before saving the purchase order.")
        return redirect(url_for("order_schedule"))

    new_po = PurchaseOrder(
        supplier_id=request.form.get('supplier_id', type=int),
        branch_id=post_branch_id,
        date_submitted=datetime.strptime(request.form.get('date_submitted'), '%Y-%m-%d').date(),
        expected_delivery_date=datetime.strptime(request.form.get('expected_delivery_date'), '%Y-%m-%d').date(),
        status=request.form.get('order_status', 'Pending'),
        delivery_date=None,
        total_cost=0.0
    )
    db.session.add(new_po)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Unable to save the purchase order. Please confirm all required fields are filled in.")
        return redirect(url_for("order_schedule", branch_id=post_branch_id))

    flash("Purchase order successfully added.", "order")
    return redirect(url_for("order_schedule", branch_id=post_branch_id))


@app.route("/order-schedule/<int:po_id>/edit", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def edit_order_schedule(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)

    if current_user.role != 'owner' and po.branch_id != current_user.branch_id:
        flash("You can only edit purchase orders for your own branch.")
        return redirect(url_for("order_schedule"))

    old_status = po.status
    new_status = request.form.get('order_status')

    po.supplier_id = request.form.get('supplier_id', type=int)
    po.date_submitted = datetime.strptime(request.form.get('date_submitted'), '%Y-%m-%d').date()
    po.expected_delivery_date = datetime.strptime(request.form.get('expected_delivery_date'), '%Y-%m-%d').date()
    po.status = new_status

    delivery_date_str = request.form.get('delivery_date')
    if delivery_date_str:
        po.delivery_date = datetime.strptime(delivery_date_str, '%Y-%m-%d').date()

    # Auto-receive: when status transitions to Delivered, add quantities to inventory
    if new_status == 'Delivered' and old_status != 'Delivered':
        if not po.delivery_date:
            po.delivery_date = datetime.now().date()
        for item in po.items:
            ingredient = Ingredient.query.filter_by(
                ingredient_name=item.ingredient_rel.ingredient_name,
                branch_id=po.branch_id
            ).first()
            if ingredient:
                ingredient.quantity += item.item_quantity
                ingredient.last_updated = datetime.now()
                # Update expiration date if perishable and one is set on the PO item
                if item.is_perishable and item.expiration_date:
                    ingredient.expiration_date = item.expiration_date
            else:
                flash(
                    f"Warning: '{item.ingredient_rel.ingredient_name}' not found in branch inventory — quantity not updated.",
                    'warning')

    db.session.commit()
    flash("Purchase order updated.", "order")
    return redirect(url_for("order_schedule", branch_id=po.branch_id))


@app.route("/order-schedule/<int:po_id>/delete", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def delete_order_schedule(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)

    if current_user.role != 'owner' and po.branch_id != current_user.branch_id:
        flash("You can only delete purchase orders for your own branch.")
        return redirect(url_for("order_schedule"))

    db.session.delete(po)
    db.session.commit()
    flash("Purchase order deleted.", "order")
    return redirect(url_for("order_schedule", branch_id=po.branch_id))


@app.route("/order-schedule/<int:po_id>")
@login_required
@role_required(['employee', 'manager', 'owner'])
def purchase_order_detail(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)

    if current_user.role != 'owner' and po.branch_id != current_user.branch_id:
        flash("You do not have access to that purchase order.")
        return redirect(url_for("order_schedule"))

    # Ingredients scoped to the PO's branch for the add-item form
    ingredient_list = Ingredient.query.filter_by(branch_id=po.branch_id).order_by(Ingredient.ingredient_name).all()
    suppliers = Supplier.query.order_by(Supplier.supplier_name).all()

    return render_template(
        "purchase_order_detail.html",
        po=po,
        ingredient_list=ingredient_list,
        suppliers=suppliers,
        role=current_user.role
    )


@app.route("/order-schedule/<int:po_id>/items/add", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def add_po_item(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)

    if current_user.role != 'owner' and po.branch_id != current_user.branch_id:
        flash("You can only add items to purchase orders for your own branch.")
        return redirect(url_for("order_schedule"))

    ingredient_id = request.form.get('ingredient_id', type=int)
    item_quantity = request.form.get('item_quantity', type=float)
    unit_cost = request.form.get('unit_cost', type=float)
    is_perishable = request.form.get('is_perishable') == 'on'
    expiration_date_str = request.form.get('expiration_date')
    expiration_date = datetime.strptime(expiration_date_str, '%Y-%m-%d').date() if expiration_date_str and is_perishable else None

    if not ingredient_id or not item_quantity or unit_cost is None:
        flash('Ingredient, quantity, and unit cost are required.')
        return redirect(url_for('purchase_order_detail', po_id=po_id))

    new_item = PurchaseOrderItem(
        purchase_order_id=po_id,
        ingredient_id=ingredient_id,
        item_quantity=item_quantity,
        unit_cost=unit_cost,
        is_perishable=is_perishable,
        expiration_date=expiration_date
    )
    db.session.add(new_item)

    # Recalculate PO total cost
    po.total_cost = round(sum(
        i.item_quantity * i.unit_cost for i in po.items
    ) + (item_quantity * unit_cost), 2)

    db.session.commit()
    flash('Item added to purchase order.')
    return redirect(url_for('purchase_order_detail', po_id=po_id))


@app.route("/order-schedule/items/<int:po_item_id>/edit", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def edit_po_item(po_item_id):
    item = PurchaseOrderItem.query.get_or_404(po_item_id)
    po = item.purchase_order

    if current_user.role != 'owner' and po.branch_id != current_user.branch_id:
        flash("You can only edit items on your own branch's purchase orders.")
        return redirect(url_for("order_schedule"))

    item.item_quantity = request.form.get('item_quantity', type=float)
    item.unit_cost = request.form.get('unit_cost', type=float)
    item.is_perishable = request.form.get('is_perishable') == 'on'
    expiration_date_str = request.form.get('expiration_date')
    item.expiration_date = datetime.strptime(expiration_date_str, '%Y-%m-%d').date() if expiration_date_str and item.is_perishable else None

    # Recalculate PO total cost
    po.total_cost = round(sum(i.item_quantity * i.unit_cost for i in po.items), 2)

    db.session.commit()
    flash('Item updated.')
    return redirect(url_for('purchase_order_detail', po_id=po.purchase_order_id))


@app.route("/order-schedule/items/<int:po_item_id>/delete", methods=["POST"])
@login_required
@role_required(['manager', 'owner'])
def delete_po_item(po_item_id):
    item = PurchaseOrderItem.query.get_or_404(po_item_id)
    po = item.purchase_order

    if current_user.role != 'owner' and po.branch_id != current_user.branch_id:
        flash("You can only delete items on your own branch's purchase orders.")
        return redirect(url_for("order_schedule"))

    db.session.delete(item)

    # Recalculate PO total cost after deletion
    db.session.flush()
    po.total_cost = round(sum(i.item_quantity * i.unit_cost for i in po.items), 2)

    db.session.commit()
    flash('Item removed from purchase order.')
    return redirect(url_for('purchase_order_detail', po_id=po.purchase_order_id))


@app.route('/menu-items/<int:menu_item_id>/ingredients')
@login_required
@role_required(['manager', 'owner'])
def menu_item_ingredients(menu_item_id):
    menu_item = MenuItem.query.get_or_404(menu_item_id)
    recipe = MenuItemIngredient.query.filter_by(menu_item_id=menu_item_id).all()
    ingredients = Ingredient.query.order_by(Ingredient.ingredient_name).all()
    all_menu_items = MenuItem.query.filter_by(category='ice_cream', available=True).all() \
                     + MenuItem.query.filter_by(category='drink', available=True).all() \
                     + MenuItem.query.filter_by(category='dessert', available=True).all()
    return render_template('menu_item_ingredients.html',
                           menu_item=menu_item,
                           recipe=recipe,
                           ingredients=ingredients,
                           all_menu_items=all_menu_items,
                           role=current_user.role)


@app.route('/menu-items/<int:menu_item_id>/ingredients/add', methods=['POST'])
@login_required
@role_required(['manager', 'owner'])
def add_menu_item_ingredient(menu_item_id):
    MenuItem.query.get_or_404(menu_item_id)

    ingredient_id = request.form.get('ingredient_id', type=int)
    quantity_required = request.form.get('quantity_required', type=float)

    if not ingredient_id or quantity_required is None:
        flash('Ingredient and quantity are required.')
        return redirect(url_for('menu_item_ingredients', menu_item_id=menu_item_id))

    existing = MenuItemIngredient.query.filter_by(
        menu_item_id=menu_item_id,
        ingredient_id=ingredient_id
    ).first()
    if existing:
        flash('That ingredient is already in this recipe. Edit the existing entry instead.')
        return redirect(url_for('menu_item_ingredients', menu_item_id=menu_item_id))

    new_row = MenuItemIngredient(
        menu_item_id=menu_item_id,
        ingredient_id=ingredient_id,
        quantity_required=quantity_required
    )
    db.session.add(new_row)
    db.session.commit()
    flash('Ingredient added to recipe.')
    return redirect(url_for('menu_item_ingredients', menu_item_id=menu_item_id))


@app.route('/menu-items/ingredients/<int:mii_id>/edit', methods=['POST'])
@login_required
@role_required(['manager', 'owner'])
def edit_menu_item_ingredient(mii_id):
    mii = MenuItemIngredient.query.get_or_404(mii_id)
    quantity_required = request.form.get('quantity_required', type=float)

    if quantity_required is None:
        flash('Quantity is required.')
        return redirect(url_for('menu_item_ingredients', menu_item_id=mii.menu_item_id))

    mii.quantity_required = quantity_required
    db.session.commit()
    flash('Recipe ingredient updated.')
    return redirect(url_for('menu_item_ingredients', menu_item_id=mii.menu_item_id))


@app.route('/menu-items/ingredients/<int:mii_id>/delete', methods=['POST'])
@login_required
@role_required(['manager', 'owner'])
def delete_menu_item_ingredient(mii_id):
    mii = MenuItemIngredient.query.get_or_404(mii_id)
    menu_item_id = mii.menu_item_id
    db.session.delete(mii)
    db.session.commit()
    flash('Ingredient removed from recipe.')
    return redirect(url_for('menu_item_ingredients', menu_item_id=menu_item_id))


@app.route('/api/ingredients-by-branch/<int:branch_id>')
@login_required
@role_required(['employee', 'manager', 'owner'])
def ingredients_by_branch(branch_id):
    if current_user.role != 'owner' and branch_id != current_user.branch_id:
        return {"error": "Forbidden"}, 403
    ingredients = Ingredient.query.filter_by(branch_id=branch_id).order_by(Ingredient.ingredient_name).all()
    return {"ingredients": [
        {"id": i.ingredient_id, "name": i.ingredient_name, "unit": i.unit}
        for i in ingredients
    ]}


@app.route('/waste-log', methods=['GET', 'POST'])
@login_required
@role_required(['employee', 'manager', 'owner'])
def waste_log():
    branches = Branch.query.all()

    if current_user.role == 'owner':
        selected_branch_id = request.args.get('branch_id', type=int) or branches[0].branch_id
    else:
        selected_branch_id = current_user.branch_id

    selected_branch = Branch.query.get_or_404(selected_branch_id)
    ingredient_list = Ingredient.query.filter_by(branch_id=selected_branch_id).order_by(Ingredient.ingredient_name).all()

    if request.method == 'POST':
        ingredient_id = request.form.get('ingredient_id', type=int)
        quantity = request.form.get('quantity', type=float)
        reason = request.form.get('reason')
        waste_date_str = request.form.get('waste_date')
        comments = request.form.get('comments')
        post_branch_id = request.form.get('branch_id', type=int)

        if current_user.role != 'owner':
            post_branch_id = current_user.branch_id

        ingredient = Ingredient.query.filter_by(
            ingredient_id=ingredient_id,
            branch_id=post_branch_id
        ).first()

        if not ingredient:
            flash('Invalid ingredient selection.', 'danger')
            return redirect(url_for('waste_log'))

        if not quantity or quantity <= 0:
            flash('Quantity must be greater than zero.', 'danger')
            return redirect(url_for('waste_log'))

        ingredient.quantity = max(0, ingredient.quantity - quantity)
        ingredient.last_updated = datetime.now()

        waste_date = datetime.strptime(waste_date_str, '%Y-%m-%d').date()

        new_entry = WasteLog(
            ingredient_id=ingredient_id,
            branch_id=post_branch_id,
            quantity=quantity,
            reason=reason,
            waste_date=waste_date,
            comments=comments or None
        )
        db.session.add(new_entry)
        db.session.commit()
        flash('Waste entry recorded and inventory updated.', 'success')
        return redirect(url_for('waste_log'))

    if current_user.role == 'owner':
        entries = WasteLog.query.order_by(WasteLog.waste_date.desc()).all()
    else:
        entries = WasteLog.query.filter_by(branch_id=current_user.branch_id).order_by(WasteLog.waste_date.desc()).all()
    return render_template('waste-log.html',
                           role=current_user.role,
                           branches=branches,
                           selected_branch=selected_branch,
                           ingredient_list=ingredient_list,
                           entries=entries)

@app.route('/waste-log/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@role_required(['employee', 'manager', 'owner'])
def edit_waste(id):
    entry = WasteLog.query.get_or_404(id)

    if current_user.role != 'owner' and entry.branch_id != current_user.branch_id:
        flash('You can only edit waste entries from your own branch.', 'danger')
        return redirect(url_for('waste_log'))

    if request.method == 'POST':
        entry.quantity = request.form.get('quantity', type=float)
        entry.reason = request.form.get('reason')
        entry.comments = request.form.get('comments') or None
        entry.waste_date = datetime.strptime(
            request.form.get('waste_date'),
            '%Y-%m-%d'
        ).date()

        db.session.commit()
        flash('Waste entry updated successfully.', 'success')
        return redirect(url_for('waste_log'))

    return render_template('edit_waste.html', entry=entry)

@app.route('/delete-waste/<int:id>', methods=['POST'])
@login_required
@role_required(['employee', 'manager', 'owner'])
def delete_waste(id):
    entry = WasteLog.query.get_or_404(id)

    if current_user.role != 'owner' and entry.branch_id != current_user.branch_id:
        flash('You can only delete waste entries from your own branch.', 'danger')
        return redirect(url_for('waste_log'))

    db.session.delete(entry)
    db.session.commit()
    flash('Waste entry deleted successfully.')
    return redirect(url_for('waste_log'))

@login_required
@role_required(['employee', 'manager', 'owner'])
def delete_waste(id):
    entry = WasteLog.query.get_or_404(id)

    if current_user.role != 'owner' and entry.branch_id != current_user.branch_id:
        flash('You can only delete waste entries from your own branch.', 'danger')
        return redirect(url_for('waste_log'))

    db.session.delete(entry)
    db.session.commit()
    flash('Waste entry deleted successfully.')
    return redirect(url_for('waste_log'))

@app.route('/employee-management')
@login_required
@role_required(['employee', 'manager', 'owner'])
def employee_management():
    branch_filter = request.args.get('branch', 'All')
    role = current_user.role
    branches = Branch.query.all()

    if role == 'employee':
        employees = User.query.filter_by(branch_id=current_user.branch_id).all()
        branch_filter = current_user.branch
    elif role == 'manager':
        employees = User.query.filter(
            db.or_(
                User.branch_id == current_user.branch_id,
                User.role == 'owner'
            )
        ).all()
        branch_filter = current_user.branch
    else:
        if branch_filter == 'All':
            employees = User.query.all()
        else:
            branch_obj = Branch.query.filter_by(branch_name=branch_filter).first()
            employees = User.query.filter_by(branch_id=branch_obj.branch_id).all() if branch_obj else []

    return render_template('employee_management.html',
                           employees=employees,
                           branch_filter=branch_filter,
                           branches=branches,
                           role=role)


@app.route('/employee-management/add', methods=['POST'])
@login_required
@role_required(['manager', 'owner'])
def add_employee():
    requested_role = request.form.get('role')
    requested_branch_id = request.form.get('branch_id', type=int)

    requested_branch = Branch.query.get(requested_branch_id)
    if not requested_branch:
        flash('Invalid branch selected.')
        return redirect(url_for('employee_management'))

    if current_user.role == 'manager':
        if requested_role != 'employee':
            flash('Managers can only add employees.')
            return redirect(url_for('employee_management'))
        if requested_branch_id != current_user.branch_id:
            flash('Managers can only add employees to their own branch.')
            return redirect(url_for('employee_management'))

    # Check for duplicate username or email
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()

    # Generate a unique username for employees if none provided
    if not username:
        # Use email prefix as username for employees
        username = email.split('@')[0]

    # Check for duplicates
    existing = User.query.filter(
        (User.username == username) | (User.email == email)
    ).first()

    if existing:
        flash('A user with that username or email already exists.')
        return redirect(url_for('employee_management'))

    new_emp = User(
        first_name=request.form.get('first_name'),
        last_name=request.form.get('last_name'),
        email=email,
        username=username,
        password=generate_password_hash(request.form.get('password') or 'defaultpassword123', method='pbkdf2:sha256'),
        role=requested_role,
        branch_id=requested_branch_id
    )
    db.session.add(new_emp)
    db.session.commit()
    flash('Employee added successfully.', 'message')
    return redirect(url_for('employee_management'))


@app.route('/employee-management/edit/<int:emp_id>', methods=['POST'])
@login_required
@role_required(['manager', 'owner'])
def edit_employee(emp_id):
    emp = User.query.get_or_404(emp_id)

    if current_user.role == 'manager':
        if emp.branch_id != current_user.branch_id or emp.role != 'employee':
            flash('Managers can only edit employees at their own branch.')
            return redirect(url_for('employee_management'))

    # Update employee fields
    emp.first_name = request.form.get('first_name')
    emp.last_name = request.form.get('last_name')
    emp.email = request.form.get('email')

    # Only update username if it's provided (for managers/owners)
    if request.form.get('username'):
        emp.username = request.form.get('username')

    # Only owner can change roles
    if current_user.role == 'owner':
        emp.role = request.form.get('role')
        emp.branch_id = request.form.get('branch_id', type=int)

    db.session.commit()
    flash('Employee updated successfully.', 'message')
    return redirect(url_for('employee_management'))

@app.route('/employee-management/delete/<int:emp_id>', methods=['POST'])
@login_required
@role_required(['manager', 'owner'])
def delete_employee(emp_id):
    emp = User.query.get_or_404(emp_id)

    if current_user.role == 'manager':
        if emp.branch_id != current_user.branch_id or emp.role != 'employee':
            flash('Managers can only delete employees at their own branch.')
            return redirect(url_for('employee_management'))

    # Reassign any orders belonging to this employee to the current user
    Order.query.filter_by(staff_id=emp.id).update({'staff_id': current_user.id})

    db.session.delete(emp)
    db.session.commit()
    flash('Employee deleted successfully.')
    return redirect(url_for('employee_management'))


@app.route('/edit_order/<int:order_id>', methods=['GET', 'POST'])
@login_required
@role_required(['employee', 'manager', 'owner'])
def edit_order(order_id):
    order = Order.query.get_or_404(order_id)

    if request.method == 'POST':
        old_status = order.status
        new_status = request.form.get('status')
        order.status = new_status
        fulfillment_input = request.form.get('fulfillment_time')

        if fulfillment_input:
            order.fulfillment_time = datetime.strptime(fulfillment_input, '%Y-%m-%dT%H:%M')
        elif new_status == 'Completed':
            order.fulfillment_time = datetime.now()
        elif new_status in ['Placed', 'Preparing']:
            order.fulfillment_time = None

        fulfilled_statuses = {'Completed', 'Ready for Pickup'}

        if new_status in fulfilled_statuses and old_status not in fulfilled_statuses:
            deduction_warnings = []

            for order_item in order.items:
                if not order_item.menu_item_id:
                    continue

                recipe = MenuItemIngredient.query.filter_by(
                    menu_item_id=order_item.menu_item_id
                ).all()

                for row in recipe:
                    ingredient = Ingredient.query.filter_by(
                        ingredient_name=row.ingredient.ingredient_name,
                        branch_id=order.branch_id
                    ).first()

                    if ingredient is None:
                        deduction_warnings.append(
                            f"'{row.ingredient.ingredient_name}' not found in branch inventory — skipped."
                        )
                    else:
                        ingredient.quantity = max(0, ingredient.quantity - row.quantity_required)
                        ingredient.last_updated = datetime.now()

            for warning in deduction_warnings:
                flash(f'Inventory warning: {warning}', 'warning')

        db.session.commit()
        flash('Order updated successfully.')
        next_page = request.form.get('next', 'manage_orders')
        return redirect(url_for(next_page))

    parsed_items = []
    for oi in order.items:
        item_dict = {
            'item_name': oi.item_name,
            'unit_price': oi.unit_price,
            'quantity': oi.quantity,
            'customizations': json.loads(oi.customizations) if oi.customizations else {}
        }
        parsed_items.append(item_dict)

    return render_template('edit_order.html', order=order, parsed_items=parsed_items)


@app.route('/delete-order/<int:order_id>', methods=['POST'])
@login_required
@role_required(['manager', 'owner'])
def delete_order(order_id):
    order = Order.query.get_or_404(order_id)
    db.session.delete(order)
    db.session.commit()
    flash('Order deleted successfully.')
    next_page = request.form.get('next', 'manage_orders')
    return redirect(url_for(next_page))

#manage menu

@app.route('/manage-menu')
@login_required
@role_required(['manager', 'owner'])
def manage_menu():
    menu_items = MenuItem.query.order_by(MenuItem.category).all()
    return render_template('manage_menu.html', menu_items=menu_items)

@app.route('/manage-menu/add', methods=['GET', 'POST'])
@login_required
@role_required(['manager', 'owner'])
def add_menu_item():
    if request.method == 'POST':
        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                image_filename = file.filename
                file.save(os.path.join(app.root_path, 'static/images', image_filename))

        new_item = MenuItem(
            name=request.form.get('name'),
            category=request.form.get('category'),
            price=float(request.form.get('price')),
            description=request.form.get('description'),
            image_filename=image_filename,
            available=request.form.get('available') == 'on',
            drink_type=request.form.get('drink_type') or None
        )
        db.session.add(new_item)
        db.session.commit()
        flash(f'"{new_item.name}" has been added to the menu.')
        return redirect(url_for('manage_menu'))

    return render_template('add_menu_item.html')

@app.route('/manage-menu/edit/<int:item_id>', methods=['GET', 'POST'])
@login_required
@role_required(['manager', 'owner'])
def edit_menu_item(item_id):
    item = MenuItem.query.get_or_404(item_id)

    if request.method == 'POST':
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                image_filename = file.filename
                file.save(os.path.join(app.root_path, 'static/images', image_filename))
                item.image_filename = image_filename

        item.name = request.form.get('name')
        item.category = request.form.get('category')
        item.price = float(request.form.get('price'))
        item.description = request.form.get('description')
        item.available = request.form.get('available') == 'on'
        item.drink_type = request.form.get('drink_type') or None

        db.session.commit()
        flash(f'"{item.name}" has been updated successfully.')
        return redirect(url_for('manage_menu'))

    return render_template('edit_menu_item.html', item=item)

@app.route('/manage-menu/delete/<int:item_id>', methods=['POST'])
@login_required
@role_required(['manager', 'owner'])
def delete_menu_item(item_id):
    item = MenuItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash(f'Menu item has been deleted successfully.')
    return redirect(url_for('manage_menu'))

#store receipts
@app.route('/store-receipts')
@login_required
@role_required(['manager', 'owner'])
def receipts():
    filter_date = request.args.get('date')
    filter_month = request.args.get('month')
    filter_year = request.args.get('year', type=int)
    filter_branch = request.args.get('branch')
    page = request.args.get('page', 1, type=int)

    query = Order.query.filter_by(status='Completed')

    # Branch scoping
    if current_user.role != 'owner':
        query = query.filter_by(branch_id=current_user.branch_id)
    elif filter_branch and filter_branch != 'all':
        query = query.join(Order.branch_rel).filter(Branch.branch_name == filter_branch)

    # Date filters
    if filter_date:
        try:
            parsed = datetime.strptime(filter_date, '%Y-%m-%d').date()
            query = query.filter(db.func.date(Order.order_time) == parsed)
        except ValueError:
            pass
    elif filter_month:
        try:
            parsed = datetime.strptime(filter_month, '%Y-%m')
            query = query.filter(
                db.func.strftime('%Y', Order.order_time) == str(parsed.year),
                db.func.strftime('%m', Order.order_time) == f"{parsed.month:02d}"
            )
        except ValueError:
            pass
    elif filter_year:
        query = query.filter(
            db.func.strftime('%Y', Order.order_time) == str(filter_year)
        )

    query = query.order_by(Order.order_time.desc())

    all_orders = query.all()
    total_count = len(all_orders)
    total_revenue = round(sum(o.total_price for o in all_orders), 2)

    pagination = query.paginate(page=page, per_page=50, error_out=False)
    orders = pagination.items
    has_more = pagination.has_next

    branches = Branch.query.all()
    years = db.session.query(
        db.func.strftime('%Y', Order.order_time)
    ).distinct().order_by(
        db.func.strftime('%Y', Order.order_time).desc()
    ).all()
    years = [y[0] for y in years if y[0]]

    return render_template('store-receipts.html',
                           orders=orders,
                           branches=branches,
                           years=years,
                           total_revenue=total_revenue,
                           total_count=total_count,
                           filter_date=filter_date,
                           filter_month=filter_month,
                           filter_year=filter_year,
                           filter_branch=filter_branch,
                           page=page,
                           has_more=has_more)
if __name__ == '__main__':
    app.run(debug=True)
