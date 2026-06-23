from datetime import datetime

from models import db


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(200), nullable=False)

    slug = db.Column(db.String(200), nullable=False, unique=True)

    description = db.Column(db.Text)

    price = db.Column(db.Numeric(10, 2), nullable=False)

    stock = db.Column(db.Integer, default=0)

    image = db.Column(db.String(255))

    is_active = db.Column(db.Boolean, default=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id"),
        nullable=False
    )

    created_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    category = db.relationship(
        "Category",
        back_populates="products"
    )

    created_by = db.relationship(
        "User",
        back_populates="products"
    )

    def __repr__(self):
        return f"<Product {self.name}>"