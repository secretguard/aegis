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
