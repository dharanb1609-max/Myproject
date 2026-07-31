import json
import os
from flask import Blueprint, render_template, request, redirect, url_for, session, flash

# Define Blueprint for routes
views_bp = Blueprint("views", __name__)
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

def load_data():
    if not os.path.exists(DATA_FILE):
        save_data(DEFAULT_DATA)
        return DEFAULT_DATA
    with open(DATA_FILE, "r") as f:
        try:
            data = json.load(f)
            # Fix: Ensure loaded data is a dictionary, not a list
            if not isinstance(data, dict):
                save_data(DEFAULT_DATA)
                return DEFAULT_DATA
            return data
        except json.JSONDecodeError:
            save_data(DEFAULT_DATA)
            return DEFAULT_DATA
def save_data(data):
    """Saves updated data back into the JSON file."""
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)


# -------------------------------------------------------------
# 1. LOGIN ROUTE (Home Page)
# -------------------------------------------------------------
@views_bp.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        data = load_data()
        users = data.get("users", {})

        # Verify user credentials
        if email in users and users[email]["password"] == password:
            session["user_email"] = email
            session["user_name"] = users[email]["name"]
            return redirect(url_for("views.menu"))
        else:
            flash("Invalid email or password. Please try again.", "error")
            return redirect(url_for("views.login"))

    return render_template("login.html")


# -------------------------------------------------------------
# 2. SIGNUP ROUTE
# -------------------------------------------------------------
@views_bp.route("/signup", methods=["GET", "POST"])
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
            return redirect(url_for("views.signup"))

        data = load_data()

        if email in data.get("users", {}):
            flash("Email already registered. Please log in.", "error")
            return redirect(url_for("views.login"))

        # Save new user to JSON dataset
        data["users"][email] = {
            "name": name,
            "phone": phone,
            "gender": gender,
            "password": password
        }
        save_data(data)

        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("views.login"))

    return render_template("signup.html")


# -------------------------------------------------------------
# 3. MENU ROUTE
# -------------------------------------------------------------
@views_bp.route("/menu")
def menu():
    if "user_email" not in session:
        return redirect(url_for("views.login"))

    data = load_data()
    return render_template(
        "menu.html", 
        menu_items=data.get("menu", []), 
        orders=data.get("orders", []), 
        user_name=session.get("user_name", "")
    )


# -------------------------------------------------------------
# 4. PAYMENT ROUTE
# -------------------------------------------------------------
@views_bp.route("/payment", methods=["GET", "POST"])
def payment():
    if "user_email" not in session:
        return redirect(url_for("views.login"))

    if request.method == "POST":
        customer_name = request.form.get("Name") or session.get("user_name")
        
        # Save temporary order choices into user session
        session["pending_order"] = {
            "customer_name": customer_name,
            "food_item": request.form.get("FoodItem"),
            "quantity": int(request.form.get("Quantity", 1)),
            "order_date": request.form.get("Date")
        }
        # FIXED: Pass 'name' directly so payment.html receives {{ name }}
        return render_template("payment.html", name=customer_name, order=session["pending_order"])

    return redirect(url_for("views.menu"))


# -------------------------------------------------------------
# 5. SUCCESS ROUTE
# -------------------------------------------------------------
@views_bp.route("/success", methods=["POST"])
def success():
    if "user_email" not in session:
        return redirect(url_for("views.login"))

    pending_order = session.get("pending_order")
    customer_name = request.form.get("FullName") or (pending_order["customer_name"] if pending_order else session.get("user_name"))

    if pending_order:
        data = load_data()
        current_order_id = data.get("next_order_id", 3001)

        new_order = {
            "order_id": current_order_id,
            "name": customer_name,
            "item": pending_order["food_item"],
            "quantity": pending_order["quantity"]
        }
        data["orders"].append(new_order)
        data["next_order_id"] = current_order_id + 1
        save_data(data)

        # Clear active order from temporary session
        session.pop("pending_order", None)

        # FIXED: Pass 'name' so success.html displays "Thank you, [Name]!"
        return render_template("success.html", name=customer_name, order_id=current_order_id)

    return redirect(url_for("views.menu"))


# -------------------------------------------------------------
# 6. LOGOUT ROUTE
# -------------------------------------------------------------
@views_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("views.login"))