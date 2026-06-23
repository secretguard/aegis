from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

from models.user import User
from models.category import Category
from models.product import Product
from models.cart import Cart, CartItem
from models.order import Order, OrderItem