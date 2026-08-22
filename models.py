from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    orders = db.relationship("Order", backref="user", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(140), unique=True, nullable=False)
    tagline = db.Column(db.String(200))
    description = db.Column(db.Text)
    price_cents = db.Column(db.Integer, nullable=False)
    compare_at_cents = db.Column(db.Integer)  # original price, for "on sale" strike-through
    category = db.Column(db.String(60), nullable=False)
    image_url = db.Column(db.String(500))
    accent = db.Column(db.String(7), default="#7C5CFF")  # per-product accent color for card glow
    badge = db.Column(db.String(30))  # e.g. "NEW", "SELLING FAST"
    stock = db.Column(db.Integer, default=50)
    rating = db.Column(db.Float, default=4.8)
    rating_count = db.Column(db.Integer, default=120)

    @property
    def price(self):
        return self.price_cents / 100

    @property
    def compare_at(self):
        return self.compare_at_cents / 100 if self.compare_at_cents else None


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    status = db.Column(db.String(20), default="paid")
    total_cents = db.Column(db.Integer, nullable=False)
    full_name = db.Column(db.String(120))
    address = db.Column(db.String(255))
    city = db.Column(db.String(120))
    postal_code = db.Column(db.String(20))
    country = db.Column(db.String(120))
    card_last4 = db.Column(db.String(4))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship("OrderItem", backref="order", lazy=True)

    @property
    def total(self):
        return self.total_cents / 100


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    product_name = db.Column(db.String(120), nullable=False)
    unit_price_cents = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

    product = db.relationship("Product")

    @property
    def line_total(self):
        return (self.unit_price_cents * self.quantity) / 100
