import json
import os
from copy import deepcopy
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = "ngp_food_ordering_secret_key"

DATA_FILE = "data.json"

DEFAULT_DATA = {
    "users": {},
    "menu": [
        {"id": 201, "name": "Chicken Biryani", "category": "Main Course", "price": 180},
        {"id": 202, "name": "Veg Fried Rice", "category": "Main Course", "price": 120},
        {"id": 203, "name": "Paneer Butter Masala", "category": "Side Dish", "price": 150},
        {"id": 204, "name": "Cold Coffee", "category": "Beverage", "price": 80}
    ],
    "orders": [
        {"order_id": 3001, "name": "JEEVA", "item": "Chicken Biryani", "quantity": 2},
        {"order_id": 3002, "name": "GURU", "item": "Veg Fried Rice", "quantity": 1}
    ],
    "next_order_id": 3003
}
def _ensure_data_structure(data):
    if not isinstance(data, dict):
        return deepcopy(DEFAULT_DATA)

    users = data.get("users")
    if not isinstance(users, dict):
        users = {}

    menu = data.get("menu")
    if not isinstance(menu, list):
        menu = deepcopy(DEFAULT_DATA["menu"])

    orders = data.get("orders")
    if not isinstance(orders, list):
        orders = []

    next_order_id = data.get("next_order_id", 3003)
    if not isinstance(next_order_id, int):
        next_order_id = 3003

    return {
        "users": users,
        "menu": menu,
        "orders": orders,
        "next_order_id": next_order_id
    }

def load_data():
    """Loads JSON data or initializes default dataset if file doesn't exist."""
    if not os.path.exists(DATA_FILE):
        save_data(deepcopy(DEFAULT_DATA))
        return deepcopy(DEFAULT_DATA)

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        save_data(deepcopy(DEFAULT_DATA))
        return deepcopy(DEFAULT_DATA)

    fixed_data = _ensure_data_structure(data)
    if fixed_data != data:
        save_data(fixed_data)
    return fixed_data

def save_data(data):
    """Saves updated data back into the JSON file."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(_ensure_data_structure(data), f, indent=4)

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        data = load_data()
        users = data.get("users", {})

        user = users.get(email)
        if user and user.get("password") == password:
            session["user_email"] = email
            session["user_name"] = user.get("name", "")
            return redirect(url_for("menu"))
        else:
            flash("Invalid email or password. Please try again.", "error")
            return redirect(url_for("login"))

    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name")
        phone = request.form.get("phone")
        email = request.form.get("email")
        gender = request.form.get("Gender")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if password != confirm_password:
            flash("Passwords do not match!", "error")
            return redirect(url_for("signup"))

        data = load_data()
        users = data.get("users", {})

        if email in users:
            flash("Email already registered. Please log in.", "error")
            return redirect(url_for("login"))

        users[email] = {
            "name": name,
            "phone": phone,
            "gender": gender,
            "password": password
        }
        data["users"] = users
        save_data(data)

        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("signup.html")

@app.route("/menu")
def menu():
    if "user_email" not in session:
        return redirect(url_for("login"))

    data = load_data()
    return render_template(
        "menu.html",
        menu_items=data.get("menu", []),
        orders=data.get("orders", []),
        user_name=session.get("user_name", "")
    )

@app.route("/payment", methods=["GET", "POST"])
def payment():
    if "user_email" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        session["pending_order"] = {
            "customer_name": request.form.get("Name") or session.get("user_name"),
            "food_item": request.form.get("FoodItem"),
            "quantity": int(request.form.get("Quantity", 1)),
            "order_date": request.form.get("Date")
        }
        return render_template("payment.html", name=session["pending_order"]["customer_name"])

    return redirect(url_for("menu"))

@app.route("/success", methods=["POST"])
def success():
    if "user_email" not in session:
        return redirect(url_for("login"))

    pending_order = session.get("pending_order")

    customer_name = request.form.get("FullName") or (
        pending_order.get("customer_name") if pending_order else session.get("user_name")
    )

    if pending_order:
        data = load_data()

        current_order_id = data.get("next_order_id", 3003)
        
        new_order = {
            "order_id": current_order_id,
            "name": customer_name,
            "item": pending_order.get("food_item"),
            "quantity": pending_order.get("quantity", 1)
        }

        data["orders"].append(new_order)
        data["next_order_id"] = current_order_id + 1
        save_data(data)

        session.pop("pending_order", None)

    return render_template("success.html", name=customer_name)
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)