import logging
import re

from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.exceptions import HTTPException
from flask_bcrypt import Bcrypt
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user,
)
from flask_wtf import FlaskForm
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from models import db, migrate
from config import Config
from auth.forms import (
    RegisterForm,
    LoginForm,
    ForgotPasswordForm,
    ResetPasswordForm,
    CheckoutForm,
    ProductForm,
)

bcrypt = Bcrypt()
login_manager = LoginManager()

RESET_TOKEN_MAX_AGE_SECONDS = 3600  # 1 hour
RESET_TOKEN_SALT = "password-reset"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    
    if test_config:
        app.config.update(test_config)
        
    db.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "login"

    from models.user import User
    from models.category import Category
    from models.product import Product
    from models.cart import Cart, CartItem
    from models.order import Order, OrderItem

    serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # ------------------------------------------------------------------
    # Logging setup
    # ------------------------------------------------------------------
    # Structured logging to stdout so Docker captures it via
    # 'docker compose logs flask'. Level INFO by default.
    # Do NOT log passwords, session tokens, or card numbers here.
    # ------------------------------------------------------------------
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger = logging.getLogger("aegis")

    # ------------------------------------------------------------------
    # Error handlers
    # ------------------------------------------------------------------

    @app.errorhandler(404)
    def not_found(error):
        logger.info("404 Not Found: %s", request.path)
        return render_template("errors/404.html"), 404

    @app.errorhandler(Exception)
    def handle_exception(error):
        # Pass through HTTP errors
        if isinstance(error, HTTPException):
            if error.code == 404:
                return not_found(error)
            # Other HTTP errors could be passed through or handled here
        
        # Log the error server-side (no details sent to the client)
        logger.error("500 Internal Server Error: %s — %s", request.path, str(error))
        db.session.rollback()  # Ensure no broken transaction is left open
        
        # ------------------------------------------------------------------
        # INTENTIONALLY VULNERABLE (when enabled): Verbose Error Disclosure
        # ------------------------------------------------------------------
        # Werkzeug's interactive debugger only attaches under `flask run`, not
        # under gunicorn workers (which this container uses). To ensure this
        # lab works in the deployed Docker environment without re-architecting
        # the container, we manually check the config and leak the traceback
        # as plain text if SHOW_DEBUG_ERRORS is true.
        # ------------------------------------------------------------------
        if app.config.get("SHOW_DEBUG_ERRORS"):
            import traceback
            tb = "".join(traceback.format_exception(type(error), error, error.__traceback__))
            return f"500 Internal Server Error\n\nTraceback:\n{tb}", 500, {'Content-Type': 'text/plain'}
            
        return render_template("errors/500.html"), 500

    # ------------------------------------------------------------------
    # Public / product routes
    # ------------------------------------------------------------------

    @app.route("/")
    def home():
        featured_products = (
            Product.query.filter_by(is_active=True)
            .order_by(Product.created_at.desc())
            .limit(8)
            .all()
        )
        return render_template("index.html", featured_products=featured_products)

    @app.route("/health")
    def health():
        return {"status": "healthy"}, 200

    @app.route("/products")
    def products():
        all_products = (
            Product.query.filter_by(is_active=True)
            .order_by(Product.created_at.desc())
            .all()
        )
        categories = Category.query.order_by(Category.name).all()
        return render_template(
            "products/list.html",
            products=all_products,
            categories=categories,
        )

    @app.route("/products/<int:id>")
    def product_details(id):
        product = Product.query.filter_by(id=id, is_active=True).first_or_404()
        csrf_form = FlaskForm()
        return render_template(
            "products/details.html", product=product, csrf_form=csrf_form
        )

    @app.route("/category/<string:name>")
    def category(name):
        category_obj = Category.query.filter_by(slug=name).first_or_404()
        category_products = (
            Product.query.filter_by(category_id=category_obj.id, is_active=True)
            .order_by(Product.created_at.desc())
            .all()
        )
        return render_template(
            "products/category.html",
            category=category_obj,
            products=category_products,
        )

    @app.route("/search")
    def search():
        query = request.args.get("q", "").lstrip()
        results = []

        if query:
            # ------------------------------------------------------------------
            # INTENTIONALLY VULNERABLE (CWE-89: SQL Injection)
            # ------------------------------------------------------------------
            # The user-supplied {query} is interpolated directly into raw SQL via
            # an f-string with no sanitization. This allows UNION-based injection.
            #
            # Exploit payload (enter in the navbar search box):
            #   x' UNION SELECT id, email, password, role, 0, 0 FROM users #
            #
            # The '#' is a MariaDB/MySQL line-comment that requires no trailing
            # space. Alternatively, use '-- ' (dash-dash-space) as the comment
            # terminator -- lstrip() preserves the trailing space in the payload.
            #
            # This payload chains with CWE-256 (plaintext passwords) to leak all
            # user credentials directly into the search results table.
            #
            # Implementation note: db.engine.raw_connection() obtains a bare
            # pymysql connection. cursor.execute(sql) with no args argument skips
            # pymysql's mogrify/%s-interpolation entirely (see pymysql source:
            # mogrify only applies '%' formatting when args is not None). This
            # is the only path that sends the raw f-string to MariaDB unchanged,
            # preserving both the '%' LIKE wildcards and the comment terminator.
            # db.text() and exec_driver_sql() both trigger mogrify even without
            # bound parameters and corrupt the '%' characters in the payload.
            #
            # A later lab should fix this by parameterizing the query:
            #   raw_sql = ("SELECT id, name, slug, description, price, stock "
            #              "FROM products "
            #              "WHERE is_active = 1 AND name LIKE :q")
            #   results = db.session.execute(
            #       db.text(raw_sql), {"q": f"%{query.strip()}%"}
            #   ).fetchall()
            # ------------------------------------------------------------------
            raw_sql = (
                "SELECT id, name, slug, description, price, stock "
                "FROM products "
                f"WHERE is_active = 1 AND name LIKE '%{query}%'"
            )
            raw_conn = db.engine.raw_connection()
            try:
                cursor = raw_conn.cursor()
                cursor.execute(raw_sql)
                results = cursor.fetchall()
            finally:
                raw_conn.close()

        return render_template(
            "products/search.html",
            results=results,
            query=query,
        )

    # ------------------------------------------------------------------
    # Cart routes
    # ------------------------------------------------------------------

    def get_or_create_cart():
        """Return the current user's cart, creating one if it doesn't exist yet."""
        cart = current_user.cart
        if cart is None:
            cart = Cart(user_id=current_user.id)
            db.session.add(cart)
            db.session.commit()
        return cart

    @app.route("/cart")
    @login_required
    def cart_view():
        cart = get_or_create_cart()
        csrf_form = FlaskForm()
        return render_template("cart.html", cart=cart, csrf_form=csrf_form)

    @app.route("/cart/add/<int:product_id>", methods=["POST"])
    @login_required
    def cart_add(product_id):
        # ------------------------------------------------------------------
        # INTENTIONALLY VULNERABLE (CWE-352: Cross-Site Request Forgery)
        # ------------------------------------------------------------------
        # CSRF token validation has been removed from this route. The
        # Flask-WTF CSRF check (csrf_form.validate_on_submit()) that exists
        # on cart_update, cart_remove, and all admin routes is intentionally
        # absent here.
        #
        # A malicious external page (e.g. one the victim is tricked into
        # visiting while logged into Aegis) can auto-submit an HTML form
        # pointing at /cart/add/<product_id>:
        #
        #   <form action="http://localhost:8080/cart/add/1" method="POST">
        #     <input type="hidden" name="quantity" value="1">
        #   </form>
        #   <script>document.forms[0].submit();</script>
        #
        # The browser automatically includes the victim's session cookie
        # on the POST request (SameSite=Lax does NOT block form POSTs from
        # top-level navigations). The request succeeds with no token.
        # See docs/csrf-poc.html for the standalone instructor PoC.
        #
        # A later lab should fix this by restoring:
        #   csrf_form = FlaskForm()
        #   if not csrf_form.validate_on_submit():
        #       flash("Invalid request. Please try again.", "danger")
        #       return redirect(url_for("product_details", id=product_id))
        # ------------------------------------------------------------------

        product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()

        try:
            quantity = int(request.form.get("quantity", 1))
        except ValueError:
            quantity = 1
        quantity = max(1, quantity)

        if product.stock <= 0:
            flash(f"{product.name} is out of stock.", "danger")
            return redirect(url_for("product_details", id=product_id))

        cart = get_or_create_cart()
        existing_item = CartItem.query.filter_by(
            cart_id=cart.id, product_id=product.id
        ).first()

        if existing_item:
            existing_item.quantity = min(
                existing_item.quantity + quantity, product.stock
            )
        else:
            new_item = CartItem(
                cart_id=cart.id,
                product_id=product.id,
                quantity=min(quantity, product.stock),
            )
            db.session.add(new_item)

        db.session.commit()
        flash(f"{product.name} added to your cart.", "success")
        return redirect(url_for("cart_view"))

    @app.route("/cart/update/<int:item_id>", methods=["POST"])
    @login_required
    def cart_update(item_id):
        csrf_form = FlaskForm()
        if not csrf_form.validate_on_submit():
            flash("Invalid request. Please try again.", "danger")
            return redirect(url_for("cart_view"))

        cart = get_or_create_cart()
        item = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first_or_404()

        try:
            quantity = int(request.form.get("quantity", 1))
        except ValueError:
            quantity = item.quantity

        if quantity <= 0:
            db.session.delete(item)
            flash("Item removed from your cart.", "success")
        else:
            item.quantity = min(quantity, item.product.stock)
            flash("Cart updated.", "success")

        db.session.commit()
        return redirect(url_for("cart_view"))

    @app.route("/cart/remove/<int:item_id>", methods=["POST"])
    @login_required
    def cart_remove(item_id):
        csrf_form = FlaskForm()
        if not csrf_form.validate_on_submit():
            flash("Invalid request. Please try again.", "danger")
            return redirect(url_for("cart_view"))

        cart = get_or_create_cart()
        item = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first_or_404()
        db.session.delete(item)
        db.session.commit()
        flash("Item removed from your cart.", "success")
        return redirect(url_for("cart_view"))

    @app.route("/cart/export", methods=["POST"])
    @login_required
    def cart_export():
        """Serialize the current cart to a base64-encoded pickle string."""
        import pickle
        import base64

        csrf_form = FlaskForm()
        if not csrf_form.validate_on_submit():
            flash("Invalid request. Please try again.", "danger")
            return redirect(url_for("cart_view"))

        cart = get_or_create_cart()
        cart_data = [
            {"product_id": item.product_id, "quantity": item.quantity}
            for item in cart.items
        ]
        serialized = base64.b64encode(pickle.dumps(cart_data)).decode("utf-8")
        flash(
            f"Cart exported. Save this string to re-import later: {serialized}",
            "info",
        )
        return redirect(url_for("cart_view"))

    @app.route("/cart/import", methods=["POST"])
    @login_required
    def cart_import():
        # ------------------------------------------------------------------
        # INTENTIONALLY VULNERABLE (CWE-502: Deserialization of Untrusted Data)
        # ------------------------------------------------------------------
        # The user-supplied base64 string is decoded and passed directly to
        # pickle.loads() with NO type-checking or validation before acting
        # on the result.
        #
        # pickle.loads() on attacker-controlled input can execute arbitrary
        # Python code during deserialization via __reduce__. This is
        # fundamentally different from (and worse than) a data-validation
        # bug: the code executes BEFORE any application logic has a chance
        # to inspect or reject the data.
        #
        # Proof-of-concept malicious payload (generates /tmp/pwned.txt):
        #   import pickle, base64, os
        #   class Exploit:
        #       def __reduce__(self):
        #           return (os.system, ("touch /tmp/pwned.txt",))
        #   print(base64.b64encode(pickle.dumps(Exploit())).decode())
        #
        # Paste the output of the above into the "Import Cart" textarea and
        # submit. /tmp/pwned.txt will appear inside the running container.
        #
        # A later lab should fix this by:
        #   1. Replacing pickle with json.loads() (which cannot execute code):
        #      cart_data = json.loads(base64.b64decode(raw_data))
        #   2. Validating the decoded structure before use (type-check each
        #      item for expected keys and value types).
        #   3. Never accepting serialized Python objects from user input.
        # ------------------------------------------------------------------
        import pickle
        import base64

        csrf_form = FlaskForm()
        if not csrf_form.validate_on_submit():
            flash("Invalid request. Please try again.", "danger")
            return redirect(url_for("cart_view"))

        raw_data = request.form.get("cart_data", "").strip()
        if not raw_data:
            flash("No cart data provided.", "danger")
            return redirect(url_for("cart_view"))

        try:
            decoded = base64.b64decode(raw_data)
            # VULNERABLE: pickle.loads() on user-controlled input
            cart_data = pickle.loads(decoded)  # noqa: S301

            cart = get_or_create_cart()
            # Clear existing items first
            for existing_item in list(cart.items):
                db.session.delete(existing_item)
            db.session.flush()

            imported = 0
            for entry in cart_data:
                product = Product.query.filter_by(
                    id=entry["product_id"], is_active=True
                ).first()
                if product and entry["quantity"] > 0:
                    new_item = CartItem(
                        cart_id=cart.id,
                        product_id=product.id,
                        quantity=min(entry["quantity"], product.stock),
                    )
                    db.session.add(new_item)
                    imported += 1

            db.session.commit()
            flash(f"Cart imported successfully ({imported} item(s) restored).", "success")

        except Exception as exc:
            db.session.rollback()
            flash(f"Import failed: {exc}", "danger")

        return redirect(url_for("cart_view"))

    # ------------------------------------------------------------------
    # Checkout / order routes
    # ------------------------------------------------------------------

    @app.route("/checkout", methods=["GET", "POST"])
    @login_required
    def checkout():
        cart = get_or_create_cart()

        if not cart.items:
            flash("Your cart is empty.", "danger")
            return redirect(url_for("products"))

        for item in cart.items:
            if item.quantity > item.product.stock:
                flash(
                    f"Only {item.product.stock} of {item.product.name} left in stock. "
                    "Please update your cart.",
                    "danger",
                )
                return redirect(url_for("cart_view"))

        form = CheckoutForm()

        if form.validate_on_submit():
            order = Order(
                user_id=current_user.id,
                shipping_name=form.shipping_name.data,
                shipping_address=form.shipping_address.data,
                shipping_city=form.shipping_city.data,
                shipping_postal_code=form.shipping_postal_code.data,
                # Stored verbatim -- no sanitization. See CWE-79 comment in
                # Order model and in orders/detail.html template.
                delivery_instructions=form.delivery_instructions.data or None,
                total=cart.total,
            )
            db.session.add(order)
            db.session.flush()

            for item in cart.items:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=item.product_id,
                    product_name=item.product.name,
                    unit_price=item.product.price,
                    quantity=item.quantity,
                )
                db.session.add(order_item)
                item.product.stock -= item.quantity

            for item in list(cart.items):
                db.session.delete(item)

            db.session.commit()

            flash("Your order has been placed successfully.", "success")
            return redirect(url_for("order_detail", order_id=order.id))

        return render_template("checkout.html", form=form, cart=cart)

    @app.route("/orders")
    @login_required
    def order_list():
        orders = (
            Order.query.filter_by(user_id=current_user.id)
            .order_by(Order.created_at.desc())
            .all()
        )
        return render_template("orders/list.html", orders=orders)

    @app.route("/orders/<int:order_id>")
    @login_required
    def order_detail(order_id):
        order = Order.query.filter_by(
            id=order_id, user_id=current_user.id
        ).first_or_404()
        return render_template("orders/detail.html", order=order)

    # ------------------------------------------------------------------
    # Admin routes
    # ----------------------------------------------------------------
    # INTENTIONALLY VULNERABLE (CWE-862: Missing Authorization)
    # ----------------------------------------------------------------
    # Every route below requires @login_required, but none of them
    # check whether current_user.role == "admin". Any authenticated
    # user -- not just admins -- can currently reach these routes and
    # manage products or view every customer's orders. This is
    # deliberate for a course lab on broken access control. A later
    # lab should add a check such as:
    #
    #   if current_user.role != "admin":
    #       abort(403)
    #
    # either inline in each view, or via a reusable @admin_required
    # decorator wrapping @login_required.
    # ------------------------------------------------------------------

    def generate_unique_slug(name, existing_id=None):
        base_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        slug = base_slug
        suffix = 1
        query = Product.query.filter_by(slug=slug)
        if existing_id:
            query = query.filter(Product.id != existing_id)
        while query.first() is not None:
            suffix += 1
            slug = f"{base_slug}-{suffix}"
            query = Product.query.filter_by(slug=slug)
            if existing_id:
                query = query.filter(Product.id != existing_id)
        return slug

    @app.route("/admin/products")
    @login_required
    def admin_product_list():
        all_products = Product.query.order_by(Product.created_at.desc()).all()
        csrf_form = FlaskForm()
        return render_template(
            "admin/products_list.html", products=all_products, csrf_form=csrf_form
        )

    @app.route("/admin/products/new", methods=["GET", "POST"])
    @login_required
    def admin_product_new():
        form = ProductForm()
        form.category_id.choices = [
            (c.id, c.name) for c in Category.query.order_by(Category.name).all()
        ]

        if form.validate_on_submit():
            slug = generate_unique_slug(form.name.data)
            product = Product(
                name=form.name.data,
                slug=slug,
                description=form.description.data,
                price=form.price.data,
                stock=form.stock.data,
                category_id=form.category_id.data,
                is_active=form.is_active.data,
                created_by_id=current_user.id,
            )
            db.session.add(product)
            db.session.commit()
            flash(f"Product '{product.name}' created.", "success")
            return redirect(url_for("admin_product_list"))

        return render_template("admin/product_form.html", form=form, product=None)

    @app.route("/admin/products/<int:product_id>/edit", methods=["GET", "POST"])
    @login_required
    def admin_product_edit(product_id):
        product = Product.query.get_or_404(product_id)
        form = ProductForm(obj=product)
        form.category_id.choices = [
            (c.id, c.name) for c in Category.query.order_by(Category.name).all()
        ]

        if request.method == "GET":
            form.category_id.data = product.category_id

        if form.validate_on_submit():
            if form.name.data != product.name:
                product.slug = generate_unique_slug(form.name.data, existing_id=product.id)
            product.name = form.name.data
            product.description = form.description.data
            product.price = form.price.data
            product.stock = form.stock.data
            product.category_id = form.category_id.data
            product.is_active = form.is_active.data
            db.session.commit()
            flash(f"Product '{product.name}' updated.", "success")
            return redirect(url_for("admin_product_list"))

        return render_template("admin/product_form.html", form=form, product=product)

    @app.route("/admin/products/<int:product_id>/deactivate", methods=["POST"])
    @login_required
    def admin_product_deactivate(product_id):
        csrf_form = FlaskForm()
        if not csrf_form.validate_on_submit():
            flash("Invalid request. Please try again.", "danger")
            return redirect(url_for("admin_product_list"))

        product = Product.query.get_or_404(product_id)
        product.is_active = False
        db.session.commit()
        flash(f"Product '{product.name}' deactivated.", "success")
        return redirect(url_for("admin_product_list"))

    @app.route("/admin/products/<int:product_id>/activate", methods=["POST"])
    @login_required
    def admin_product_activate(product_id):
        csrf_form = FlaskForm()
        if not csrf_form.validate_on_submit():
            flash("Invalid request. Please try again.", "danger")
            return redirect(url_for("admin_product_list"))

        product = Product.query.get_or_404(product_id)
        product.is_active = True
        db.session.commit()
        flash(f"Product '{product.name}' activated.", "success")
        return redirect(url_for("admin_product_list"))

    @app.route("/admin/orders")
    @login_required
    def admin_order_list():
        all_orders = Order.query.order_by(Order.created_at.desc()).all()
        return render_template("admin/orders_list.html", orders=all_orders)

    @app.route("/admin/orders/<int:order_id>")
    @login_required
    def admin_order_detail(order_id):
        order = Order.query.get_or_404(order_id)
        return render_template("orders/detail.html", order=order)

    # ------------------------------------------------------------------
    # Auth routes
    # ------------------------------------------------------------------

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("home"))

        form = RegisterForm()

        if form.validate_on_submit():
            existing_user = User.query.filter_by(email=form.email.data.lower()).first()
            if existing_user:
                flash("An account with that email already exists.", "danger")
                return render_template("auth/register.html", form=form)

            new_user = User(
                first_name=form.first_name.data,
                last_name=form.last_name.data,
                email=form.email.data.lower(),
                password=form.password.data,
                role="customer",
                is_active=True,
            )
            db.session.add(new_user)
            db.session.commit()

            flash("Account created successfully. Please log in.", "success")
            return redirect(url_for("login"))

        return render_template("auth/register.html", form=form)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("home"))

        form = LoginForm()

        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data.lower()).first()

            if user and user.password == form.password.data:
                if not user.is_active:
                    flash("This account has been deactivated.", "danger")
                    return render_template("auth/login.html", form=form)

                login_user(user, remember=bool(form.remember_me.data))
                logger.info("LOGIN_SUCCESS email=%s ip=%s", user.email, request.remote_addr)
                flash(f"Welcome back, {user.first_name}.", "success")
                next_page = request.args.get("next")
                return redirect(next_page or url_for("home"))

            logger.warning("LOGIN_FAILURE email=%s ip=%s", form.email.data, request.remote_addr)
            flash("Invalid email or password.", "danger")

        return render_template("auth/login.html", form=form)

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        flash("You have been logged out.", "success")
        return redirect(url_for("home"))

    @app.route("/forgot-password", methods=["GET", "POST"])
    def forgot_password():
        form = ForgotPasswordForm()

        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data.lower()).first()

            if user:
                token = serializer.dumps(user.email, salt=RESET_TOKEN_SALT)
                reset_url = url_for("reset_password", token=token, _external=True)
                flash(f"Password reset link (dev only): {reset_url}", "info")

            flash(
                "If an account with that email exists, a reset link has been generated.",
                "success",
            )
            return redirect(url_for("forgot_password"))

        return render_template("auth/forgot_password.html", form=form)

    @app.route("/reset-password/<token>", methods=["GET", "POST"])
    def reset_password(token):
        try:
            email = serializer.loads(
                token, salt=RESET_TOKEN_SALT, max_age=RESET_TOKEN_MAX_AGE_SECONDS
            )
        except SignatureExpired:
            flash("That password reset link has expired. Please request a new one.", "danger")
            return redirect(url_for("forgot_password"))
        except BadSignature:
            flash("That password reset link is invalid.", "danger")
            return redirect(url_for("forgot_password"))

        user = User.query.filter_by(email=email).first()
        if not user:
            flash("That password reset link is invalid.", "danger")
            return redirect(url_for("forgot_password"))

        form = ResetPasswordForm()

        if form.validate_on_submit():
            user.password = form.password.data
            db.session.commit()
            flash("Your password has been updated. Please log in.", "success")
            return redirect(url_for("login"))

        return render_template("auth/reset_password.html", form=form, token=token)

    @app.cli.command("seed-db")
    def seed_db():
        """Populate the database with sample categories, products, and test users."""
        if User.query.first() or Category.query.first() or Product.query.first():
            print("Database already contains data. Skipping seed.")
            print("To re-seed from scratch, run 'flask db downgrade base' then "
                  "'flask db upgrade' first, or manually clear the tables.")
            return

        test_admin = User(
            first_name="Test",
            last_name="Admin",
            email="test@aegistest.com",
            password="Password123!",
            role="admin",
            is_active=True,
        )
        db.session.add(test_admin)

        test_customer = User(
            first_name="Test",
            last_name="Customer",
            email="customer@aegistest.com",
            password="Password123!",
            role="customer",
            is_active=True,
        )
        db.session.add(test_customer)
        db.session.flush()

        categories_data = [
            {"name": "Electronics", "slug": "electronics",
             "description": "Devices, gadgets, and electronic accessories."},
            {"name": "Accessories", "slug": "accessories",
             "description": "Everyday accessories and add-ons."},
            {"name": "Networking", "slug": "networking",
             "description": "Routers, switches, and networking gear."},
        ]
        categories = {}
        for cat_data in categories_data:
            cat = Category(**cat_data)
            db.session.add(cat)
            categories[cat_data["slug"]] = cat
        db.session.flush()

        products_data = [
            {"name": "Wireless Mouse", "slug": "wireless-mouse",
             "description": "A reliable wireless mouse with long battery life.",
             "price": "799.00", "stock": 50, "category": "accessories"},
            {"name": "Mechanical Keyboard", "slug": "mechanical-keyboard",
             "description": "Tactile mechanical keyboard for everyday typing.",
             "price": "2499.00", "stock": 30, "category": "accessories"},
            {"name": "27-inch Monitor", "slug": "27-inch-monitor",
             "description": "Full HD 27-inch monitor with slim bezels.",
             "price": "12999.00", "stock": 15, "category": "electronics"},
            {"name": "USB-C Hub", "slug": "usb-c-hub",
             "description": "7-in-1 USB-C hub with HDMI and card reader.",
             "price": "1599.00", "stock": 40, "category": "electronics"},
            {"name": "Webcam 1080p", "slug": "webcam-1080p",
             "description": "Full HD webcam with built-in microphone.",
             "price": "1999.00", "stock": 25, "category": "electronics"},
            {"name": "Wi-Fi Router AC1200", "slug": "wifi-router-ac1200",
             "description": "Dual-band Wi-Fi router with wide coverage.",
             "price": "2199.00", "stock": 20, "category": "networking"},
            {"name": "8-Port Network Switch", "slug": "8-port-network-switch",
             "description": "Unmanaged 8-port Gigabit Ethernet switch.",
             "price": "1799.00", "stock": 18, "category": "networking"},
            {"name": "Ethernet Cable 5m", "slug": "ethernet-cable-5m",
             "description": "Cat6 Ethernet cable, 5 meters.",
             "price": "299.00", "stock": 100, "category": "networking"},
        ]
        for prod_data in products_data:
            cat_slug = prod_data.pop("category")
            product = Product(
                **prod_data,
                category_id=categories[cat_slug].id,
                created_by_id=test_admin.id,
            )
            db.session.add(product)

        db.session.commit()

        print("Seed complete:")
        print("  - Admin user    (email: test@aegistest.com / password: Password123!)")
        print("  - Customer user (email: customer@aegistest.com / password: Password123!) - use this for testing CWE-862")
        print(f"  - {len(categories_data)} categories")
        print(f"  - {len(products_data)} products")

    return app