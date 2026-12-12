
import os
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User, Medicine, Order, OrderItem


def create_app(test_config=None):
    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY",
            "change-this-secret-before-deployment"
        ),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL",
            "sqlite:///medcart.db"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)

    # ---------------- LOGIN REQUIRED ----------------

    def login_required(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):

            user_id = session.get("user_id")
            user = db.session.get(User, user_id) if user_id else None

            if user is None:
                session.clear()
                flash(
                    "Your session has expired. Please sign in again.",
                    "warning"
                )
                return redirect(url_for("login"))

            return fn(*args, **kwargs)

        return wrapper

    # ---------------- ADMIN REQUIRED ----------------

    def admin_required(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):

            user = db.session.get(User, session["user_id"])

            if not user or user.role != "admin":
                flash("Admin access is required.", "danger")
                return redirect(url_for("index"))

            return fn(*args, **kwargs)

        return wrapper

    # ---------------- CURRENT USER ----------------

    @app.context_processor
    def inject_user():

        user_id = session.get("user_id")
        user = db.session.get(User, user_id) if user_id else None

        return {"current_user": user}

    # ---------------- HOME PAGE ----------------

    @app.get("/")
    def index():

        q = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()

        query = Medicine.query.filter_by(is_active=True)

        if q:
            query = query.filter(
                Medicine.name.ilike(f"%{q}%")
            )

        if category:
            query = query.filter_by(category=category)

        medicines = query.order_by(Medicine.name).all()

        categories = [
            r[0]
            for r in db.session.query(Medicine.category)
            .filter_by(is_active=True)
            .distinct()
            .all()
        ]

        return render_template(
            "index.html",
            medicines=medicines,
            categories=categories,
            q=q,
            selected_category=category
        )

    # ---------------- REGISTER ----------------

    @app.route("/register", methods=["GET", "POST"])
    def register():

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if not name or not email or len(password) < 8:

                flash(
                    "Enter your name, a valid email and a password "
                    "of at least 8 characters.",
                    "danger"
                )

            elif User.query.filter_by(email=email).first():

                flash(
                    "An account with that email already exists.",
                    "danger"
                )

            else:

                user = User(
                    name=name,
                    email=email,
                    password_hash=generate_password_hash(password)
                )

                db.session.add(user)
                db.session.commit()

                session["user_id"] = user.id

                flash(
                    "Your account is ready. Welcome to MedCart!",
                    "success"
                )

                return redirect(url_for("index"))

        return render_template("register.html")

    # ---------------- LOGIN ----------------

    @app.route("/login", methods=["GET", "POST"])
    def login():

        if request.method == "POST":

            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            user = User.query.filter_by(email=email).first()

            if user and check_password_hash(
                user.password_hash,
                password
            ):

                session.clear()
                session["user_id"] = user.id

                flash(
                    f"Welcome back, {user.name}.",
                    "success"
                )

                if user.role == "admin":
                    return redirect(url_for("admin_dashboard"))

                return redirect(url_for("index"))

            flash("Incorrect email or password.", "danger")

        return render_template("login.html")

    # ---------------- LOGOUT ----------------

    @app.post("/logout")
    def logout():

        session.clear()

        flash("You have been signed out.", "success")

        return redirect(url_for("index"))

    # ---------------- CART ITEMS ----------------

    def cart_items():

        cart = session.get("cart", {})

        items = []
        total = 0

        for medicine_id, quantity in cart.items():

            med = db.session.get(Medicine, int(medicine_id))

            if med and med.is_active:

                quantity = int(quantity)
                subtotal = med.price * quantity

                items.append({
                    "medicine": med,
                    "quantity": quantity,
                    "subtotal": subtotal
                })

                total += subtotal

        return items, total

    # ---------------- ADD TO CART ----------------

    @app.post("/cart/add/<int:medicine_id>")
    def add_to_cart(medicine_id):

        med = db.session.get(Medicine, medicine_id)

        if not med or not med.is_active or med.stock < 1:

            flash(
                "This medicine is currently unavailable.",
                "danger"
            )

            return redirect(url_for("index"))

        cart = session.get("cart", {})

        key = str(medicine_id)
        current = int(cart.get(key, 0))

        if current + 1 > med.stock:

            flash(
                "You cannot add more than the available stock.",
                "warning"
            )

        else:

            cart[key] = current + 1
            session["cart"] = cart

            flash(
                f"{med.name} added to your cart.",
                "success"
            )

        return redirect(request.referrer or url_for("index"))

    # ---------------- VIEW CART ----------------

    @app.get("/cart")
    def view_cart():

        items, total = cart_items()

        return render_template(
            "cart.html",
            items=items,
            total=total
        )

    # ---------------- UPDATE CART ----------------

    @app.post("/cart/update")
    def update_cart():

        cart = session.get("cart", {})

        for key, value in request.form.items():

            if key.startswith("qty_"):

                medicine_id = key[4:]

                try:

                    qty = int(value)
                    med = db.session.get(
                        Medicine,
                        int(medicine_id)
                    )

                    if qty <= 0:

                        cart.pop(medicine_id, None)

                    elif med and med.is_active and qty <= med.stock:

                        cart[medicine_id] = qty

                    else:

                        flash(
                            f"Quantity for {med.name if med else 'item'} "
                            "exceeds available stock.",
                            "warning"
                        )

                except (ValueError, TypeError):

                    continue

        session["cart"] = cart

        return redirect(url_for("view_cart"))

    # ---------------- REMOVE FROM CART ----------------

    @app.post("/cart/remove/<int:medicine_id>")
    def remove_from_cart(medicine_id):

        cart = session.get("cart", {})

        cart.pop(str(medicine_id), None)

        session["cart"] = cart

        flash("Item removed from cart.", "success")

        return redirect(url_for("view_cart"))

    # ---------------- CHECKOUT ----------------

    @app.post("/checkout")
    @login_required
    def checkout():

        items, total = cart_items()

        if not items:

            flash("Your cart is empty.", "warning")

            return redirect(url_for("view_cart"))

        # Check stock again before creating the order.

        for item in items:

            med = item["medicine"]

            if item["quantity"] > med.stock:

                flash(
                    f"Only {med.stock} unit(s) of {med.name} remain. "
                    "Please update your cart.",
                    "danger"
                )

                return redirect(url_for("view_cart"))

        order = Order(
            user_id=session["user_id"],
            total=total,
            status="Placed"
        )

        db.session.add(order)
        db.session.flush()

        for item in items:

            med = item["medicine"]

            order_item = OrderItem(
                order_id=order.id,
                medicine_id=med.id,
                medicine_name=med.name,
                quantity=item["quantity"],
                unit_price=med.price
            )

            db.session.add(order_item)

            med.stock -= item["quantity"]

        db.session.commit()

        session["cart"] = {}

        flash(
            f"Order #{order.id} placed successfully. "
            "This is a demo checkout; no payment was collected.",
            "success"
        )

        return redirect(
            url_for("order_detail", order_id=order.id)
        )

    # ---------------- CUSTOMER ORDERS ----------------

    @app.get("/orders")
    @login_required
    def orders():

        user = db.session.get(User, session["user_id"])

        if user is None:

            session.clear()

            flash("Please sign in again.", "warning")

            return redirect(url_for("login"))

        records = (
            Order.query
            .filter_by(user_id=user.id)
            .order_by(Order.created_at.desc())
            .all()
        )

        return render_template(
            "orders.html",
            orders=records
        )

    # ---------------- ORDER DETAILS ----------------

    @app.get("/orders/<int:order_id>")
    @login_required
    def order_detail(order_id):

        order = db.session.get(Order, order_id)

        if not order:

            flash("Order not found.", "danger")

            return redirect(url_for("orders"))

        # FIX: Check that the session user still exists.

        user_id = session.get("user_id")

        user = (
            db.session.get(User, user_id)
            if user_id else None
        )

        if user is None:

            session.clear()

            flash(
                "Your session has expired. Please sign in again.",
                "warning"
            )

            return redirect(url_for("login"))

        # Customers can only view their own orders.
        # Admin can view all orders.

        if order.user_id != user.id and user.role != "admin":

            flash(
                "You cannot view this order.",
                "danger"
            )

            return redirect(url_for("orders"))

        return render_template(
            "order_detail.html",
            order=order
        )

    # ---------------- ADMIN DASHBOARD ----------------

    @app.get("/admin")
    @admin_required
    def admin_dashboard():

        today = datetime.utcnow().date()

        all_orders = (
            Order.query
            .order_by(Order.created_at.desc())
            .all()
        )

        todays_orders = [
            o for o in all_orders
            if o.created_at.date() == today
        ]

        pending_count = sum(
            1 for o in all_orders
            if o.status in ["Placed", "Processing"]
        )

        delivered_count = sum(
            1 for o in all_orders
            if o.status == "Delivered"
        )

        cancelled_count = sum(
            1 for o in all_orders
            if o.status == "Cancelled"
        )

        total_stock = sum(
            m.stock for m in Medicine.query.all()
        )

        active_count = Medicine.query.filter_by(
            is_active=True
        ).count()

        inactive_count = Medicine.query.filter_by(
            is_active=False
        ).count()

        out_of_stock = Medicine.query.filter_by(
            stock=0,
            is_active=True
        ).count()

        recent_orders = all_orders[:8]

        monthly_sales = []

        for month in range(1, 13):

            monthly_sales.append(
                sum(
                    o.total for o in all_orders
                    if o.created_at.month == month
                    and o.created_at.year == today.year
                    and o.status != "Cancelled"
                )
            )

        return render_template(
            "admin.html",
            medicines=Medicine.query.order_by(
                Medicine.name
            ).all(),
            orders=recent_orders,
            medicine_count=Medicine.query.count(),
            order_count=len(all_orders),
            user_count=User.query.count(),
            todays_orders=len(todays_orders),
            pending_count=pending_count,
            delivered_count=delivered_count,
            cancelled_count=cancelled_count,
            total_stock=total_stock,
            active_count=active_count,
            inactive_count=inactive_count,
            out_of_stock=out_of_stock,
            monthly_sales=monthly_sales
        )

    # ---------------- ADD / EDIT MEDICINE ----------------

    @app.route(
        "/admin/medicines/new",
        methods=["GET", "POST"]
    )
    @app.route(
        "/admin/medicines/<int:medicine_id>/edit",
        methods=["GET", "POST"]
    )
    @admin_required
    def medicine_form(medicine_id=None):

        medicine = (
            db.session.get(Medicine, medicine_id)
            if medicine_id else None
        )

        if medicine_id and not medicine:

            flash("Medicine not found.", "danger")

            return redirect(url_for("admin_dashboard"))

        if request.method == "POST":

            try:

                name = request.form["name"].strip()
                category = request.form["category"].strip()

                description = request.form.get(
                    "description", ""
                ).strip()

                price = float(request.form["price"])
                stock = int(request.form["stock"])

                if (
                    not name
                    or not category
                    or price < 0
                    or stock < 0
                ):
                    raise ValueError()

                if medicine is None:

                    medicine = Medicine(
                        name=name,
                        category=category,
                        description=description,
                        price=price,
                        stock=stock
                    )

                    db.session.add(medicine)

                else:

                    medicine.name = name
                    medicine.category = category
                    medicine.description = description
                    medicine.price = price
                    medicine.stock = stock
                    medicine.is_active = True

                db.session.commit()

                flash("Medicine saved.", "success")

                return redirect(url_for("admin_dashboard"))

            except (ValueError, KeyError):

                flash(
                    "Please enter valid medicine details. "
                    "Price and stock cannot be negative.",
                    "danger"
                )

        return render_template(
            "medicine_form.html",
            medicine=medicine
        )

    # ---------------- ACTIVATE / DEACTIVATE MEDICINE ----------------

    @app.post("/admin/medicines/<int:medicine_id>/toggle")
    @admin_required
    def toggle_medicine(medicine_id):

        medicine = db.session.get(
            Medicine,
            medicine_id
        )

        if medicine:

            medicine.is_active = not medicine.is_active

            db.session.commit()

            flash(
                "Medicine availability updated.",
                "success"
            )

        return redirect(url_for("admin_dashboard"))

    # ---------------- UPDATE ORDER STATUS ----------------

    @app.post("/admin/orders/<int:order_id>/status")
    @admin_required
    def update_order_status(order_id):

        order = db.session.get(Order, order_id)

        status = request.form.get("status")

        allowed = {
            "Placed",
            "Processing",
            "Shipped",
            "Delivered",
            "Cancelled"
        }

        if order and status in allowed:

            order.status = status

            db.session.commit()

            flash(
                "Order status updated.",
                "success"
            )

        else:

            flash(
                "Invalid order status.",
                "danger"
            )

        return redirect(url_for("admin_dashboard"))

    # ---------------- ADMIN CUSTOMERS ----------------

    @app.get("/admin/customers")
    @admin_required
    def admin_customers():

        customers = (
            User.query
            .order_by(User.created_at.desc())
            .all()
        )

        return render_template(
            "admin_customers.html",
            customers=customers
        )

    # ---------------- ADMIN REPORTS ----------------

    @app.get("/admin/reports")
    @admin_required
    def admin_reports():

        all_orders = (
            Order.query
            .order_by(Order.created_at.desc())
            .all()
        )

        total_revenue = sum(
            o.total for o in all_orders
            if o.status != "Cancelled"
        )

        status_counts = {
            status: Order.query.filter_by(
                status=status
            ).count()
            for status in [
                "Placed",
                "Processing",
                "Shipped",
                "Delivered",
                "Cancelled"
            ]
        }

        category_counts = {}

        for medicine in Medicine.query.all():

            category_counts[medicine.category] = (
                category_counts.get(medicine.category, 0)
                + medicine.stock
            )

        return render_template(
            "admin_reports.html",
            orders=all_orders,
            total_revenue=total_revenue,
            status_counts=status_counts,
            category_counts=category_counts
        )

    # ---------------- HEALTH CHECK ----------------

    @app.get("/health")
    def health():

        return jsonify(
            status="ok",
            service="MedCart"
        )

    # ---------------- SEED DEMO DATA ----------------

    @app.cli.command("seed")
    def seed():

        if not User.query.filter_by(
            email="admin@medcart.local"
        ).first():

            db.session.add(
                User(
                    name="MedCart Admin",
                    email="admin@medcart.local",
                    password_hash=generate_password_hash(
                        "Admin@12345"
                    ),
                    role="admin"
                )
            )

        if Medicine.query.count() == 0:

            samples = [

                Medicine(
                    name="Paracetamol 500mg",
                    category="Pain Relief",
                    description="Common pain and fever relief. "
                                "Use only as directed on the label.",
                    price=25,
                    stock=100
                ),

                Medicine(
                    name="Vitamin C Tablets",
                    category="Vitamins",
                    description="Vitamin C supplement. "
                                "Follow the product label.",
                    price=85,
                    stock=60
                ),

                Medicine(
                    name="Antacid Tablets",
                    category="Digestive Care",
                    description="For occasional acidity. "
                                "Follow the product label.",
                    price=42,
                    stock=45
                ),

                Medicine(
                    name="Digital Thermometer",
                    category="Healthcare Devices",
                    description="Reusable digital thermometer "
                                "for home temperature checks.",
                    price=199,
                    stock=25
                ),

                Medicine(
                    name="ORS Sachets",
                    category="First Aid",
                    description="Oral rehydration salts. "
                                "Prepare according to package instructions.",
                    price=20,
                    stock=80
                ),

                Medicine(
                    name="Adhesive Bandages",
                    category="First Aid",
                    description="Pack of adhesive bandages "
                                "for minor cuts and scrapes.",
                    price=35,
                    stock=50
                )
            ]

            db.session.add_all(samples)

        db.session.commit()

        print(
            "Seeded demo data. "
            "Admin: admin@medcart.local / Admin@12345"
        )

    return app


# ---------------- RUN APPLICATION ----------------

app = create_app()

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )
