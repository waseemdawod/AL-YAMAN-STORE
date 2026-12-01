
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///store.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Integer, nullable=False)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    product_id = db.Column(db.Integer, nullable=False)
    player_id = db.Column(db.String(100), nullable=False)
    method = db.Column(db.String(30), default="manual")
    status = db.Column(db.String(30), default="pending")

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    products = Product.query.order_by(Product.id).all()
    return render_template("index.html", products=products)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3 or len(password) < 8:
            flash("اسم المستخدم 3 أحرف على الأقل وكلمة المرور 8 أحرف.")
            return redirect(url_for("register"))

        if User.query.filter_by(username=username).first():
            flash("اسم المستخدم موجود مسبقاً.")
            return redirect(url_for("register"))

        user = User(
            username=username,
            password=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()
        flash("تم إنشاء الحساب، سجل الدخول.")
        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            return redirect(url_for("home"))

        flash("بيانات الدخول غير صحيحة.")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/order/<int:product_id>", methods=["POST"])
@login_required
def order(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return "المنتج غير موجود", 404

    player_id = request.form.get("player_id", "").strip()
    if not player_id or len(player_id) > 100:
        flash("أدخل معرف اللاعب أو الحساب.")
        return redirect(url_for("home"))

    new_order = Order(
        user_id=session["user_id"],
        product_id=product.id,
        player_id=player_id,
        method="manual"
    )
    db.session.add(new_order)
    db.session.commit()
    flash("تم استلام طلبك. بانتظار مراجعة الإدارة والدفع.")
    return redirect(url_for("home"))

@app.route("/admin")
def admin():
    return "لوحة الإدارة ستضاف بعد إعداد دخول المدير.", 403

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080, debug=False)
