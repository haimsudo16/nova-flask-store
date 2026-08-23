import os
import random
import re
from datetime import datetime, timezone

from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    request,
    flash,
    jsonify,
    session,
)

from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user,
)

from sqlalchemy import or_

from models import db, User, Product, Order, OrderItem


# ============================================================
# BASE DIRECTORY
# ============================================================

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


# ============================================================
# CREATE APP
# ============================================================

def create_app():
    app = Flask(__name__)

    # ========================================================
    # CONFIGURATION
    # ========================================================

    app.config["SECRET_KEY"] = os.environ.get(
        "NOVA_SECRET_KEY",
        "nova-dev-secret-change-me"
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"sqlite:///{os.path.join(BASE_DIR, 'nova.db')}"
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)


    # ========================================================
    # LOGIN MANAGER
    # ========================================================

    login_manager = LoginManager()

    login_manager.login_view = "login"
    login_manager.login_message = "Sign in to continue."
    login_manager.login_message_category = "info"

    login_manager.init_app(app)


    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))


    # ========================================================
    # HELPERS
    # ========================================================

    def get_cart():
        if "cart" not in session:
            session["cart"] = {}

        return session["cart"]


    def cart_items_and_total(cart):
        items = []
        total_cents = 0

        for product_id, qty in cart.items():

            try:
                product = db.session.get(
                    Product,
                    int(product_id)
                )
            except (ValueError, TypeError):
                continue

            if not product:
                continue

            try:
                qty = int(qty)
            except (ValueError, TypeError):
                qty = 1

            if qty <= 0:
                continue

            line_total = product.price_cents * qty

            total_cents += line_total

            items.append({
                "product": product,
                "qty": qty,
                "line_total_cents": line_total,
            })

        return items, total_cents


    # ========================================================
    # GLOBAL TEMPLATE VARIABLES
    # ========================================================

    @app.context_processor
    def inject_globals():

        cart = get_cart()
        cart_count = 0

        if cart:
            try:
                cart_count = sum(
                    int(qty)
                    for qty in cart.values()
                )
            except (ValueError, TypeError):
                cart_count = 0

        return {
            "cart_count": cart_count,
            "current_year": datetime.now(timezone.utc).year,
        }


    # ========================================================
    # HOME PAGE
    # ========================================================

    @app.route("/")
    def index():

        products = Product.query.all()

        featured = Product.query.limit(4).all()

        categories = sorted({
            product.category
            for product in products
            if product.category
        })

        return render_template(
            "index.html",
            featured=featured,
            products=products,
            categories=categories,
            active_category="",
            q="",
        )


    # ========================================================
    # SHOP + SEARCH
    # ========================================================

    @app.route("/shop")
    def shop():

        # Always define these variables
        category = request.args.get(
            "category",
            ""
        ).strip()

        q = request.args.get(
            "q",
            ""
        ).strip()

        sort = request.args.get(
            "sort",
            ""
        ).strip()


        # Start query
        query = Product.query


        # ====================================================
        # CATEGORY FILTER
        # ====================================================

        if category and category.lower() != "all":

            query = query.filter(
                Product.category.ilike(category)
            )


        # ====================================================
        # SEARCH FILTER
        # ====================================================

        if q:

            search_text = f"%{q}%"

            query = query.filter(
                or_(
                    Product.name.ilike(search_text),
                    Product.category.ilike(search_text),
                    Product.tagline.ilike(search_text),
                    Product.description.ilike(search_text)
                )
            )


        # ====================================================
        # SORTING
        # ====================================================

        if sort == "price_low":

            query = query.order_by(
                Product.price_cents.asc()
            )

        elif sort == "price_high":

            query = query.order_by(
                Product.price_cents.desc()
            )

        elif sort == "name":

            query = query.order_by(
                Product.name.asc()
            )

        else:

            query = query.order_by(
                Product.id.desc()
            )


        # Get filtered products
        products = query.all()


        # Get all categories
        all_products = Product.query.all()

        categories = sorted({
            product.category
            for product in all_products
            if product.category
        })


        # IMPORTANT:
        # If you have shop.html, change this to "shop.html".
        # Your current project appears to use index.html for shop.
        return render_template(
            "index.html",
            featured=None,
            products=products,
            categories=categories,
            active_category=category,
            q=q,
            selected_sort=sort,
        )


    # ========================================================
    # PRODUCT DETAIL
    # ========================================================

    @app.route("/product/<slug>")
    def product_detail(slug):

        product = Product.query.filter_by(
            slug=slug
        ).first_or_404()

        related = Product.query.filter(
            Product.category == product.category,
            Product.id != product.id
        ).limit(4).all()

        return render_template(
            "product.html",
            product=product,
            related=related,
        )


    # ========================================================
    # CART PAGE
    # ========================================================

    @app.route("/cart")
    def cart():

        items, total_cents = cart_items_and_total(
            get_cart()
        )

        return render_template(
            "cart.html",
            items=items,
            total_cents=total_cents,
        )


    # ========================================================
    # ADD TO CART
    # ========================================================

    @app.route(
        "/cart/add/<int:product_id>",
        methods=["POST"]
    )
    def cart_add(product_id):

        product = db.session.get(
            Product,
            product_id
        )

        if not product:
            return jsonify({
                "ok": False,
                "error": "Product not found",
            }), 404


        try:
            qty = int(
                request.form.get("qty", 1)
            )
        except (ValueError, TypeError):
            qty = 1


        qty = max(qty, 1)


        if product.stock is not None:
            qty = min(qty, product.stock)


        user_cart = get_cart()


        try:
            current_qty = int(
                user_cart.get(
                    str(product_id),
                    0
                )
            )
        except (ValueError, TypeError):
            current_qty = 0


        new_qty = current_qty + qty


        if product.stock is not None:
            new_qty = min(
                new_qty,
                product.stock
            )


        user_cart[str(product_id)] = new_qty

        session.modified = True


        cart_count = sum(
            int(quantity)
            for quantity in user_cart.values()
        )


        if request.headers.get(
            "X-Requested-With"
        ) == "fetch":

            return jsonify({
                "ok": True,
                "cart_count": cart_count,
                "product_name": product.name,
            })


        flash(
            f"{product.name} added to your cart.",
            "success"
        )

        return redirect(
            request.referrer or url_for("shop")
        )


    # ========================================================
    # UPDATE CART
    # ========================================================

    @app.route(
        "/cart/update/<int:product_id>",
        methods=["POST"]
    )
    def cart_update(product_id):

        user_cart = get_cart()

        product = db.session.get(
            Product,
            product_id
        )


        if not product:

            user_cart.pop(
                str(product_id),
                None
            )

            session.modified = True

            return redirect(
                url_for("cart")
            )


        try:
            qty = int(
                request.form.get("qty", 1)
            )
        except (ValueError, TypeError):
            qty = 1


        if qty <= 0:

            user_cart.pop(
                str(product_id),
                None
            )

        else:

            if product.stock is not None:
                qty = min(
                    qty,
                    product.stock
                )

            user_cart[str(product_id)] = qty


        session.modified = True

        return redirect(
            url_for("cart")
        )


    # ========================================================
    # REMOVE FROM CART
    # ========================================================

    @app.route(
        "/cart/remove/<int:product_id>",
        methods=["POST"]
    )
    def cart_remove(product_id):

        user_cart = get_cart()

        user_cart.pop(
            str(product_id),
            None
        )

        session.modified = True

        flash(
            "Product removed from your cart.",
            "info"
        )

        return redirect(
            url_for("cart")
        )


    # ========================================================
    # REGISTER
    # ========================================================

    @app.route(
        "/register",
        methods=["GET", "POST"]
    )
    def register():

        if current_user.is_authenticated:
            return redirect(
                url_for("index")
            )


        if request.method == "POST":

            name = request.form.get(
                "name",
                ""
            ).strip()

            email = request.form.get(
                "email",
                ""
            ).strip().lower()

            password = request.form.get(
                "password",
                ""
            )


            errors = []


            if len(name) < 2:
                errors.append(
                    "Enter your full name."
                )


            if not re.match(
                r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
                email
            ):
                errors.append(
                    "Enter a valid email address."
                )


            if len(password) < 6:
                errors.append(
                    "Password must be at least 6 characters."
                )


            existing_user = User.query.filter_by(
                email=email
            ).first()


            if existing_user:
                errors.append(
                    "An account with that email already exists."
                )


            if errors:

                for error in errors:
                    flash(
                        error,
                        "error"
                    )

                return render_template(
                    "register.html",
                    name=name,
                    email=email,
                )


            user = User(
                name=name,
                email=email,
            )

            user.set_password(
                password
            )

            db.session.add(user)
            db.session.commit()

            login_user(user)

            flash(
                "Welcome to NOVA. Your account is ready.",
                "success"
            )

            return redirect(
                url_for("index")
            )


        return render_template(
            "register.html"
        )


    # ========================================================
    # LOGIN
    # ========================================================

    @app.route(
        "/login",
        methods=["GET", "POST"]
    )
    def login():

        if current_user.is_authenticated:
            return redirect(
                url_for("index")
            )


        if request.method == "POST":

            email = request.form.get(
                "email",
                ""
            ).strip().lower()

            password = request.form.get(
                "password",
                ""
            )


            user = User.query.filter_by(
                email=email
            ).first()


            if user and user.check_password(password):

                login_user(user)

                flash(
                    "Signed in successfully.",
                    "success"
                )

                next_page = request.args.get("next")

                return redirect(
                    next_page or url_for("index")
                )


            flash(
                "Incorrect email or password.",
                "error"
            )


        return render_template(
            "login.html"
        )


    # ========================================================
    # LOGOUT
    # ========================================================

    @app.route("/logout")
    @login_required
    def logout():

        logout_user()

        flash(
            "You've been signed out.",
            "info"
        )

        return redirect(
            url_for("index")
        )


    # ========================================================
    # CHECKOUT
    # ========================================================

    @app.route(
        "/checkout",
        methods=["GET", "POST"]
    )
    @login_required
    def checkout():

        items, total_cents = cart_items_and_total(
            get_cart()
        )


        if not items:

            flash(
                "Your cart is empty.",
                "info"
            )

            return redirect(
                url_for("shop")
            )


        if request.method == "POST":

            full_name = request.form.get(
                "full_name",
                ""
            ).strip()

            address = request.form.get(
                "address",
                ""
            ).strip()

            city = request.form.get(
                "city",
                ""
            ).strip()

            postal_code = request.form.get(
                "postal_code",
                ""
            ).strip()

            country = request.form.get(
                "country",
                ""
            ).strip()

            card_number = request.form.get(
                "card_number",
                ""
            ).replace(" ", "").replace("-", "")


            errors = []


            if len(full_name) < 2:
                errors.append(
                    "Enter the name on the order."
                )

            if not address:
                errors.append(
                    "Enter a shipping address."
                )

            if not city:
                errors.append(
                    "Enter your city."
                )

            if not postal_code:
                errors.append(
                    "Enter your postal code."
                )

            if not country:
                errors.append(
                    "Enter your country."
                )

            if not re.match(
                r"^\d{13,19}$",
                card_number
            ):
                errors.append(
                    "Enter a valid card number."
                )


            if errors:

                for error in errors:
                    flash(
                        error,
                        "error"
                    )

                return render_template(
                    "checkout.html",
                    items=items,
                    total_cents=total_cents,
                )


            # Check stock
            for item in items:

                product = item["product"]

                if (
                    product.stock is not None
                    and item["qty"] > product.stock
                ):

                    flash(
                        f"Sorry, only {product.stock} "
                        f"of {product.name} are available.",
                        "error"
                    )

                    return redirect(
                        url_for("cart")
                    )


            # Create order
            order = Order(
                user_id=current_user.id,
                total_cents=total_cents,
                full_name=full_name,
                address=address,
                city=city,
                postal_code=postal_code,
                country=country,
                card_last4=card_number[-4:],
                status="paid",
            )

            db.session.add(order)

            db.session.flush()


            # Create order items
            for item in items:

                product = item["product"]

                order_item = OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    product_name=product.name,
                    unit_price_cents=product.price_cents,
                    quantity=item["qty"],
                )

                db.session.add(
                    order_item
                )


                if product.stock is not None:
                    product.stock -= item["qty"]


            db.session.commit()


            # Empty cart
            session["cart"] = {}
            session.modified = True


            flash(
                "Your order has been placed successfully!",
                "success"
            )


            return redirect(
                url_for(
                    "order_confirmation",
                    order_id=order.id
                )
            )


        return render_template(
            "checkout.html",
            items=items,
            total_cents=total_cents,
        )


    # ========================================================
    # ORDER CONFIRMATION
    # ========================================================

    @app.route(
        "/order/<int:order_id>/confirmation"
    )
    @login_required
    def order_confirmation(order_id):

        order = db.session.get(
            Order,
            order_id
        )


        if not order:

            flash(
                "Order not found.",
                "error"
            )

            return redirect(
                url_for("index")
            )


        if order.user_id != current_user.id:

            flash(
                "You do not have permission to view this order.",
                "error"
            )

            return redirect(
                url_for("index")
            )


        return render_template(
            "confirmation.html",
            order=order,
        )


    # ========================================================
    # USER ORDERS
    # ========================================================

    @app.route("/orders")
    @login_required
    def orders():

        user_orders = (
            Order.query
            .filter_by(user_id=current_user.id)
            .order_by(Order.created_at.desc())
            .all()
        )


        return render_template(
            "orders.html",
            orders=user_orders,
        )


    # ========================================================
    # NOVA AI SHOPPING ASSISTANT
    # ========================================================

    @app.route(
        "/api/assistant",
        methods=["POST"]
    )
    def assistant():

        data = request.get_json(
            silent=True
        ) or {}

        message = data.get(
            "message",
            ""
        ).lower().strip()

        products = Product.query.all()


        def find_products(keyword):

            return [
                product
                for product in products
                if (
                    keyword in product.name.lower()
                    or keyword in (
                        product.category or ""
                    ).lower()
                    or keyword in (
                        product.tagline or ""
                    ).lower()
                    or keyword in (
                        product.description or ""
                    ).lower()
                )
            ]


        reply = None


        if not message:

            reply = (
                "Hi! Tell me what you're shopping for "
                "and I'll help you find it."
            )


        elif any(
            greeting in message
            for greeting in [
                "hello",
                "hi",
                "hey",
                "salam",
                "assalam"
            ]
        ):

            reply = (
                "Hey! I'm NOVA. What are you "
                "looking for today?"
            )


        elif (
            "order" in message
            or "track" in message
        ):

            if current_user.is_authenticated:

                reply = (
                    "You can check your order history "
                    "on the Orders page."
                )

            else:

                reply = (
                    "Please sign in first to view "
                    "your orders."
                )


        elif (
            "return" in message
            or "refund" in message
        ):

            reply = (
                "For this demo, order and return information "
                "can be viewed from your Orders page."
            )


        elif any(
            word in message
            for word in [
                "discount",
                "sale",
                "coupon",
                "offer"
            ]
        ):

            on_sale = [
                product
                for product in products
                if product.compare_at_cents
                and product.compare_at_cents > product.price_cents
            ]


            if on_sale:

                names = ", ".join(
                    product.name
                    for product in on_sale[:3]
                )

                reply = (
                    f"Currently on sale: {names}."
                )

            else:

                reply = (
                    "There are no active discounts right now."
                )


        else:

            for word in re.findall(
                r"[a-z0-9]{3,}",
                message
            ):

                matches = find_products(word)

                if matches:

                    names = ", ".join(
                        product.name
                        for product in matches[:3]
                    )

                    reply = (
                        f"I found {len(matches)} match(es) "
                        f"for '{word}': {names}."
                    )

                    break


            if not reply:

                categories = sorted({
                    product.category
                    for product in products
                    if product.category
                })

                reply = (
                    "I couldn't find an exact match. "
                    "Try categories like: "
                    + ", ".join(categories)
                )


        return jsonify({
            "reply": reply
        })


    # ========================================================
    # SEED PRODUCTS
    # ========================================================

    def seed_products():

        demo = [

            dict(
                name="Aether Wireless Headphones",
                tagline="Spatial audio, zero drag",
                category="Audio",
                price_cents=24900,
                compare_at_cents=29900,
                accent="#7C5CFF",
                badge="BESTSELLER",
                rating=4.9,
                rating_count=812,
                image_url=(
                    "https://images.unsplash.com/"
                    "photo-1505740420928-5e560c06d30e"
                    "?auto=format&fit=crop&w=800&q=90"
                ),
                description=(
                    "Premium wireless headphones with adaptive "
                    "noise cancellation, spatial audio and a "
                    "long-lasting battery."
                )
            ),

            dict(
                name="Nova Halo Smartwatch",
                tagline="Time, reimagined in orbit",
                category="Wearables",
                price_cents=32900,
                compare_at_cents=None,
                accent="#FF3D7F",
                badge="NEW",
                rating=4.7,
                rating_count=356,
                image_url=(
                    "https://images.unsplash.com/"
                    "photo-1546868871-7041f2a55e12"
                    "?auto=format&fit=crop&w=800&q=90"
                ),
                description=(
                    "A premium smartwatch with a bright display, "
                    "long battery life and everyday activity tracking."
                )
            ),

            dict(
                name="Pulse Mechanical Keyboard",
                tagline="Every keystroke, engineered",
                category="Accessories",
                price_cents=15900,
                compare_at_cents=18900,
                accent="#FFB84D",
                badge="POPULAR",
                rating=4.8,
                rating_count=529,
                image_url=(
                    "https://images.unsplash.com/"
                    "photo-1587829741301-dc798b83add3"
                    "?auto=format&fit=crop&w=800&q=90"
                ),
                description=(
                    "A premium mechanical keyboard with responsive "
                    "switches, aluminum construction and RGB lighting."
                )
            ),

            dict(
                name="Orbit Portable Speaker",
                tagline="Room-filling, pocket-sized",
                category="Audio",
                price_cents=8900,
                compare_at_cents=None,
                accent="#3DDBFF",
                badge="SELLING FAST",
                rating=4.6,
                rating_count=241,
                image_url=(
                    "https://images.unsplash.com/"
                    "photo-1608043152269-423dbba4e7e1"
                    "?auto=format&fit=crop&w=800&q=90"
                ),
                description=(
                    "A compact portable speaker with powerful "
                    "360-degree sound for everyday listening."
                )
            ),

            dict(
                name="Flux Charging Dock",
                tagline="Three devices, one cable",
                category="Accessories",
                price_cents=6900,
                compare_at_cents=8900,
                accent="#7C5CFF",
                badge="LIMITED",
                rating=4.5,
                rating_count=178,
                image_url=(
                    "https://images.unsplash.com/"
                    "photo-1587033411391-5d9e51cce126"
                    "?auto=format&fit=crop&w=800&q=90"
                ),
                description=(
                    "A modern charging dock designed to keep "
                    "your everyday devices organized and powered."
                )
            ),

            dict(
                name="Comet Backpack",
                tagline="Built for the commute and the flight",
                category="Bags",
                price_cents=11900,
                compare_at_cents=None,
                accent="#FF3D7F",
                badge="NEW",
                rating=4.9,
                rating_count=402,
                image_url=(
                    "https://images.unsplash.com/"
                    "photo-1553062407-98eeb64c6a62"
                    "?auto=format&fit=crop&w=800&q=90"
                ),
                description=(
                    "A versatile backpack with a weather-resistant "
                    "design and padded laptop compartment."
                )
            ),

            dict(
                name="Ion Fitness Tracker Band",
                tagline="Fitness data without the noise",
                category="Wearables",
                price_cents=4900,
                compare_at_cents=5900,
                accent="#3DDBFF",
                badge="SALE",
                rating=4.4,
                rating_count=133,
                image_url=(
                    "https://images.unsplash.com/"
                    "photo-1575311373937-040b8e1fd5b6"
                    "?auto=format&fit=crop&w=800&q=90"
                ),
                description=(
                    "A lightweight fitness tracker that helps "
                    "you follow your everyday activity."
                )
            ),

            dict(
                name="Vertex Gaming Mouse",
                tagline="Precision, no compromise",
                category="Accessories",
                price_cents=7900,
                compare_at_cents=None,
                accent="#FFB84D",
                badge="GAMER'S PICK",
                rating=4.8,
                rating_count=298,
                image_url=(
                    "https://images.unsplash.com/"
                    "photo-1527814050087-3793815479db"
                    "?auto=format&fit=crop&w=800&q=90"
                ),
                description=(
                    "A high-performance gaming mouse with an "
                    "ergonomic design and responsive sensor."
                )
            ),
        ]


        # Add products
        for data in demo:

            slug = re.sub(
                r"[^a-z0-9]+",
                "-",
                data["name"].lower()
            ).strip("-")


            existing_product = Product.query.filter_by(
                slug=slug
            ).first()

            if existing_product:
                continue


            product = Product(
                slug=slug,
                stock=random.randint(8, 60),
                **data
            )

            db.session.add(product)


        # Demo user
        existing_demo_user = User.query.filter_by(
            email="demo@nova.store"
        ).first()


        if not existing_demo_user:

            demo_user = User(
                name="Demo User",
                email="demo@nova.store",
            )

            demo_user.set_password(
                "Nova@1234"
            )

            db.session.add(
                demo_user
            )


        db.session.commit()

        print(
            f"Seeded {len(demo)} products."
        )

        print("Demo login:")
        print("Email: demo@nova.store")
        print("Password: Nova@1234")


    # ========================================================
    # FLASK CLI SEED COMMAND
    # ========================================================

    @app.cli.command("seed")
    def seed_command():

        db.drop_all()

        db.create_all()

        seed_products()

        print(
            "Database reset successfully."
        )


    # ========================================================
    # MAKE SEED FUNCTION AVAILABLE
    # ========================================================

    app.seed_products = seed_products

    return app


# ============================================================
# CREATE APPLICATION
# ============================================================

app = create_app()


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    with app.app_context():

        db.create_all()

        if Product.query.count() == 0:
            app.seed_products()


    app.run(
        debug=True,
        port=5000
    )