from datetime import datetime

from models import db


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
    )

    status = db.Column(db.String(20), nullable=False, default="placed")

    shipping_name = db.Column(db.String(200), nullable=False)
    shipping_address = db.Column(db.String(255), nullable=False)
    shipping_city = db.Column(db.String(100), nullable=False)
    shipping_postal_code = db.Column(db.String(20), nullable=False)

    total = db.Column(db.Numeric(10, 2), nullable=False)

    # ------------------------------------------------------------------
    # INTENTIONALLY VULNERABLE (CWE-79: Stored Cross-Site Scripting)
    # ------------------------------------------------------------------
    # This field is stored verbatim (no HTML sanitization) and rendered
    # with Jinja2's |safe filter in orders/detail.html, which is shared
    # by both the customer-facing /orders/<id> route AND the admin-facing
    # /admin/orders/<id> route.
    #
    # A customer can submit a script payload here at checkout, e.g.:
    #   <script>alert('XSS: executing as the viewer of this order')</script>
    #
    # This payload executes in the browser session of WHOEVER views this
    # order detail page -- including an admin viewing it via
    # /admin/orders/<id>. Because it runs with the viewer's session and
    # privileges, a payload here could perform actions as the admin (e.g.
    # a forged request to /admin/products/<id>/deactivate), not just
    # display an alert box.
    #
    # A later lab should fix this by:
    #   1. Removing the |safe filter from the delivery_instructions render
    #      in orders/detail.html (Jinja2 autoescaping then handles it), OR
    #   2. Sanitizing the field at write time using a library like bleach:
    #      import bleach; order.delivery_instructions = bleach.clean(value)
    # ------------------------------------------------------------------
    delivery_instructions = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="orders")

    items = db.relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return f"<Order id={self.id} user_id={self.user_id} total={self.total}>"


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)

    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id"),
        nullable=False,
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id"),
        nullable=False,
    )

    # Snapshotted at time of purchase, so historical orders stay accurate
    # even if the product's name or price changes (or it's deleted) later.
    product_name = db.Column(db.String(200), nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)

    quantity = db.Column(db.Integer, nullable=False)

    order = db.relationship("Order", back_populates="items")

    product = db.relationship("Product")

    def __repr__(self):
        return f"<OrderItem product_name={self.product_name} qty={self.quantity}>"

    @property
    def subtotal(self):
        return self.unit_price * self.quantity