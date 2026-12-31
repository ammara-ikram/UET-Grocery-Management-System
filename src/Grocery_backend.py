#Grocery Management System
#Handles inventory , user, cart & billing
#Uses filehandling for data storage

import json
import os
import ast
from datetime import date, datetime
import re
import sqlite3

# ---------------- DATABASE CONNECTION ----------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# FLET_APP_STORAGE_DATA is the writable, persistent folder in a packaged Flet app.
APP_DATA_DIR = os.getenv("FLET_APP_STORAGE_DATA") or BASE_DIR
DB_PATH = os.path.join(APP_DATA_DIR, "grocery.db")
COMPLAINTS_FILE = os.path.join(APP_DATA_DIR, "complaints.txt")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='inventory'").fetchone():
        with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
            sql = f.read()
        sql = re.sub(r"(?im)^\s*(CREATE DATABASE|USE)\b.*$", "", sql)
        sql = sql.replace("INT AUTO_INCREMENT PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
        conn.executescript(sql)
        conn.commit()
    return conn

# ---------------- FILES ----------------

INVENTORY_FILE = "inventory.txt"
USERS_FILE = "users.txt"

# ---------------- DATA STORAGE ----------------

inventory = { 
           "01": {"name": "Milk Pack", "category": "dairy", "price": 150, "quantity": 10, "expiry": "2027-12-31", "sales_count": 0},
            "02": {"name": "Rice", "category": "grains", "price": 400, "quantity": 20, "expiry": "2026-06-30", "sales_count": 0},
            "03": {"name": "Sugar", "category": "grocery", "price": 260, "quantity": 15, "expiry": "2026-03-31", "sales_count": 0},
            "04": {"name": "Bread", "category": "bakery", "price": 120, "quantity": 30, "expiry": "2027-12-25", "sales_count": 0},
            "05": {"name": "Eggs", "category": "dairy", "price": 50, "quantity": 50, "expiry": "2027-12-28", "sales_count": 0},
            "06": {"name": "butter", "category": "dairy", "price": 500, "quantity": 10, "expiry": "2027-12-31", "sales_count": 0},
            "07": {"name":"Cooking Oil", "category": "grocery", "price": 120, "quantity": 10, "expiry": "2026-03-02", "sales_count": 0},
            "08": {"name":"Biscuit", "category": "snacks", "price": 120, "quantity": 10, "expiry": "2027-12-30", "sales_count": 0},
            "09": {"name":"orbis", "category": "snacks", "price": 120, "quantity": 10, "expiry": "2027-12-27", "sales_count": 0},
            "10": {"name":"sandwitch", "category": "bakery", "price": 120, "quantity": 10, "expiry": "2027-12-22", "sales_count": 0},
            "11": {"name": "Brush", "category": "hygeine", "price": 120, "quantity": 10, "expiry": "no expiry", "sales_count": 0},
            "12": {"name":"facewash", "category": "hygeine", "price": 120, "quantity": 10, "expiry": "2026-02-28", "sales_count": 0},
            "13": {"name":"perfume", "category": "hygeine", "price": 100, "quantity": 24, "expiry": "2026-02-28", "sales_count": 0},
            "14": {"name":"Toothpaste", "category": "hygeine", "price": 120, "quantity": 50, "expiry": "2026-02-28", "sales_count": 0},
            "15": {"name":"moisturisure", "category": "hygeine", "price": 300, "quantity": 10, "expiry": "2026-02-28", "sales_count": 0},
            "16": {"name":"chart", "category": "grocery", "price": 60, "quantity": 100, "expiry": "2026-02-28", "sales_count": 0},
            "17": {"name":"vinegar", "category": "grocery", "price": 200, "quantity": 10, "expiry": "2026-02-28", "sales_count": 0},
            "18": {"name":"bakingsoda", "category": "grocery", "price": 400, "quantity": 105, "expiry": "2026-02-28", "sales_count": 0},
            "19": {"name":"matchbox","category": "grocery", "price": 120, "quantity": 40, "expiry": "2026-02-28", "sales_count":0},
            "20": {"name":"gluestick", "category": "grocery", "price": 400, "quantity": 90, "expiry": "2026-02-28", "sales_count":0}
              }
   # username -> {password, purchase_history}

users= {}
cart = []
current_user = None

#  if stock is less  than 5, then system will alert

LOW_STOCK_LIMIT = 5

# user cannot purchase any item if total bill is less than 500

MIN_PURCHASE_AMOUNT = 500

# user can get discounts after applying this promotion codess

PROMO_CODES = {"GYT45": 0.10, "HIRA": 0.20, "ABDULLAH": 0.30}

def parse_expiry(val):
    """Return datetime.date or None (for 'no expiry' / NULL)."""
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).strip()
    if s.lower() in {"no expiry", "none", "null"}:
        return None
    return datetime.strptime(s, "%Y-%m-%d").date()


def expiry_to_str(val):
    d = parse_expiry(val)
    return d.strftime("%Y-%m-%d") if d else "no expiry"

# ---------------- FILE HANDLING ----------------

# Loads inventery data from file or default values

def load_inventory():
    global inventory
    try:
        db_load_inventory()
        if not inventory:                      # DB empty → try file
            raise Exception("Empty DB")
        print("Inventory loaded from SQLite.")
    except Exception as e:
        # Fallback to file / defaults
        inventory = {}
        if os.path.exists(INVENTORY_FILE):
            with open(INVENTORY_FILE, "r") as f:
                for line in f:
                    parts = line.strip().split("|")
                    if len(parts) == 6:
                        code, name, cat, price, qty, expiry = parts
                        try:
                            inventory[code] = {"name": name, "category": cat,
                                               "price": float(price), "quantity": int(qty),
                                               "expiry": expiry_to_str(expiry), "sales_count": 0}
                        except ValueError:
                            continue
        else:
            default_items = {
                        "01": {"name": "Milk Pack", "category": "dairy", "price": 150, "quantity": 10, "expiry": "2027-12-31", "sales_count": 0},
                         "02": {"name": "Rice", "category": "grains", "price": 400, "quantity": 20, "expiry": "2026-06-30", "sales_count": 0},
                         "03": {"name": "Sugar", "category": "grocery", "price": 260, "quantity": 15, "expiry": "2026-03-31", "sales_count": 0},
                         "04": {"name": "Bread", "category": "bakery", "price": 120, "quantity": 30, "expiry": "2027-12-25", "sales_count": 0},
                         "05": {"name": "Eggs", "category": "dairy", "price": 50, "quantity": 50, "expiry": "2027-12-28", "sales_count": 0},
                         "06": {"name": "butter", "category": "dairy", "price": 500, "quantity": 10, "expiry": "2027-12-31", "sales_count": 0},
                         "07": {"name":"Cooking Oil", "category": "grocery", "price": 120, "quantity": 10, "expiry": "2026-03-02", "sales_count": 0},
                         "08": {"name":"Biscuit", "category": "snacks", "price": 120, "quantity": 10, "expiry": "2027-12-30", "sales_count": 0},
                         "09": {"name":"orbis", "category": "snacks", "price": 120, "quantity": 10, "expiry": "2027-12-27", "sales_count": 0},
                         "10": {"name":"sandwitch", "category": "bakery", "price": 120, "quantity": 10, "expiry": "2027-12-22", "sales_count": 0},
                         "11": {"name": "Brush", "category": "hygeine", "price": 120, "quantity": 10, "expiry": "no expiry", "sales_count": 0},
                         "12": {"name":"facewash", "category": "hygeine", "price": 120, "quantity": 10, "expiry": "2026-02-28", "sales_count": 0},
                         "13": {"name":"perfume", "category": "hygeine", "price": 100, "quantity": 24, "expiry": "2026-02-28", "sales_count": 0},
                         "14": {"name":"Toothpaste", "category": "hygeine", "price": 120, "quantity": 50, "expiry": "2026-02-28", "sales_count": 0},
                         "15": {"name":"moisturisure", "category": "hygeine", "price": 300, "quantity": 10, "expiry": "2026-02-28", "sales_count": 0},
                         "16": {"name":"chart", "category": "grocery", "price": 60, "quantity": 100, "expiry": "2026-02-28", "sales_count": 0},
                         "17": {"name":"vinegar", "category": "grocery", "price": 200, "quantity": 10, "expiry": "2026-02-28", "sales_count": 0},
                         "18": {"name":"bakingsoda", "category": "grocery", "price": 400, "quantity": 105, "expiry": "2026-02-28", "sales_count": 0},
                         "19": {"name":"matchbox","category": "grocery", "price": 120, "quantity": 40, "expiry": "2026-02-28", "sales_count":0},
                         "20": {"name":"gluestick", "category": "grocery", "price": 400, "quantity": 90, "expiry": "2026-02-28", "sales_count":0}
                           }
            inventory.update(default_items)
        save_inventory()
        print("Inventory loaded from file (DB unavailable).")

#saves updated inventory data to file

def save_inventory():
    with open(INVENTORY_FILE, "w") as f:
        for code, item in inventory.items():
            f.write(f"{code}|{item['name']}|{item['category']}|{item['price']}|{item['quantity']}|{item['expiry']}\n")
    try:
        db_save_inventory()
    except Exception as e:
        print(f"DB sync skipped: {e}")

#loads registered user and their purchases history

# ---------------- DATABASE: INVENTORY ----------------

def db_load_inventory():
    """Load inventory from SQLite into the global inventory dict."""
    global inventory
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT code, name, category, price, quantity, expiry, sales_count FROM inventory")
        rows = cursor.fetchall()
    finally:
        conn.close()
    inventory = {}
    for row in rows:
        inventory[row[0]] = {
            "name": row[1], "category": row[2], "price": float(row[3]),
            "quantity": int(row[4]), "expiry": row[5], "sales_count": int(row[6])
        }

def db_save_inventory():
    """Sync the in-memory inventory dict to SQLite (upsert)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        for code, item in inventory.items():
            db_exp = parse_expiry(item["expiry"])
            cursor.execute("""
                INSERT INTO inventory (code, name, category, price, quantity, expiry, sales_count)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(code) DO UPDATE SET
                    name=?, category=?, price=?, quantity=?, expiry=?, sales_count=?
            """, (code, item["name"], item["category"], item["price"],
                  item["quantity"], db_exp, item["sales_count"],
                  item["name"], item["category"], item["price"],
                  item["quantity"], db_exp, item["sales_count"]))
        conn.commit()
    finally:
        conn.close()

def db_delete_item(code):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM inventory WHERE code=?", (code,))
        conn.commit()
    finally:
        conn.close()

def load_users():
    global users
    try:
        db_load_users()
        print("Users loaded from SQLite.")
    except Exception:
        users = {}
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, "r") as f:
                for line in f:
                    if not line.strip():
                        continue
                    parts = line.strip().split("|", 2)
                    if len(parts) == 3:
                        username, password, history = parts
                        try:
                            parsed_hist = ast.literal_eval(history) if history else []
                        except (ValueError, SyntaxError):
                            parsed_hist = []
                        users[username] = {"password": password, "purchase_history": parsed_hist}
        print("Users loaded from file (DB unavailable).")

def save_users():

    #save all user credentials to file
    #store purchase history for future access

    with open(USERS_FILE, "w") as f:
        for uname, data in users.items():
            f.write(f"{uname}|{data['password']}|{data['purchase_history']}\n")
    # Sync to DB
    try:
        for uname, data in users.items():
            db_save_user(uname, data["password"])
    except Exception as e:
        print(f"DB user sync skipped: {e}")
        
# ---------------- DATABASE: USERS ----------------

def db_load_users():
    """Load users + their purchase history from SQLite."""
    global users
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT username, password FROM users")
        user_rows = cursor.fetchall()
        users = {}
        for uname, pwd in user_rows:
            users[uname] = {"password": pwd, "purchase_history": []}

        cursor.execute("""
            SELECT username, day, purchase_date, purchase_time, amount, payment_method, items
            FROM purchase_history ORDER BY id
        """)
        hist_rows = cursor.fetchall()
    finally:
        conn.close()
    for uname, day, pdate, ptime, amount, method, items_str in hist_rows:
        if uname in users:
            try:
                parsed_items = ast.literal_eval(items_str) if items_str else []
            except (ValueError, SyntaxError):
                parsed_items = []
            users[uname]["purchase_history"].append({
                "day": day, "date": str(pdate), "time": str(ptime),
                "amount": float(amount), "payment_method": method,
                "items": parsed_items
            })

def db_save_user(username, password):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (username, password) VALUES (?, ?)
            ON CONFLICT(username) DO UPDATE SET password=?
        """, (username, password, password))
        conn.commit()
    finally:
        conn.close()

def db_save_purchase(username, purchase_dict):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO purchase_history
            (username, day, purchase_date, purchase_time, amount, payment_method, items)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (username, purchase_dict["day"], purchase_dict["date"],
              purchase_dict["time"], purchase_dict["amount"],
              purchase_dict["payment_method"], str(purchase_dict["items"])))
        conn.commit()
    finally:
        conn.close()

                                        # ---------------- USER AUTH ----------------

# register a new user into the system
#stores username, password and purchase history

def register_user():

    # take username input from user

    global users
    uname = input("Enter new username: ").strip().lower()
    if not uname:
        print("Username cannot be empty.")
        return None

    #check if username already exists

    if uname in users:
        print("Username already exists.")
        return None
    pwd = input("Enter password: ").strip()
    if not pwd:
        print("Password cannot be empty.")
        return None
    users[uname] = {"password": pwd, "purchase_history": []}
    save_users()

    #After this user will get registered
    #store new user credentials

    print("User registered successfully.")
    return uname

# authenticates user credential
# Allow access to user menu

def login_user():
    global users
    uname = input("Username: ").strip().lower()
    pwd = input("Password: ").strip()

    # verify entered username and password

    if uname in users and users[uname]["password"] == pwd:
        print(f"Welcome {uname}!")
        return uname
    
    #update password in user record

    print("Invalid credentials.")
    return None

# updates password for logged in user
# save new password to file

def change_password(username):

    #take new password from user

    pwd = input("Enter new password: ")
    if not pwd:
        print("Password cannot be empty.")
        return
    users[username]["password"] = pwd
    save_users()

    #update password in user record

    print("Password changed successfully.")

#                                           ---------------- COMMON FUNCTIONS ----------------

#display all grocery items to user or admin
#we can sort items according to price or quantity

def view_items(sorted_by=None):

    #convert inventory dictionary to list

    items_list = list(inventory.items())

    #sort items if sorting option is selected

    if sorted_by == "price":
        items_list.sort(key=lambda x: x[1]["price"], reverse=True)
    elif sorted_by == "quantity":
        items_list.sort(key=lambda x: x[1]["quantity"], reverse=True)

#display items  detail to screen

    print("\n--- GROCERY ITEMS ---")
    for code, item in items_list:
        print(code, "|", item["name"], "|", item["category"],
              "| Rs.", item["price"], "| Qty:", item["quantity"], "| Expiry:", item["expiry"])
        
        #warn if stock is low

        if item["quantity"] <= LOW_STOCK_LIMIT:
            print(" Low Stock! Suggest Restock")

#searches grocery items by names or category
#helps user quickly find items

def search_item():

    #take screen keyword from user

    key = input("Enter name or category to search: ").lower()
    found = False
    for code, item in inventory.items():

        #match keyword with item name or category

        if key in item["name"].lower() or key in item["category"].lower():

            #display matching result

            print(code, "|", item["name"], "|", item["category"],
                  "| Rs.", item["price"], "| Qty:", item["quantity"], "| Expiry:", item["expiry"])
            found = True
    if not found:
        print("No item found.")

# scam items using code or name
# return item code if found

def scan_item():
    scan = input("Enter item CODE or NAME: ").strip().lower()
    for code, item in inventory.items():

        #scan item using code or name

        if scan == code.lower() or scan == item["name"].lower():

            #validate item existance

            print("Item:", item["name"], "| Price:", item["price"],
                  "| Available:", item["quantity"], "| Expiry:", item["expiry"])
            
            #return item code if found

            return code
    print("Item not found.")
    return None

# ---------------- USER FUNCTIONS ----------------

# ADD selected item to shopping cart
# we can check stock availability and expiry

def add_to_cart():

    #scan and select category item
    #validate stock quantity

    code = scan_item()
    if code is None:
        return
    choice = input("Do you want to add this item to cart? (Y/N): ").lower()
    if choice != 'y':
        print("Item not added to cart.")
        return
    try:
        qty = int(input("Enter quantity: "))
    except ValueError:
        print("Invalid quantity.")
        return
    if qty <= 0:
        print("Quantity must be greater than 0.")
        return
    if qty > inventory[code]["quantity"]:
        print("Not enough stock.")
        return
    
    try:
        expiry_date = parse_expiry(inventory[code]["expiry"])
    except ValueError:
        print("Invalid expiry date stored for this item.")
        return
    
    #check expiry date before adding

    if expiry_date is not None and expiry_date < datetime.now().date():
        print("Cannot add expired item.")
        return
    
    # Check if already in cart

    for c in cart:
        if c["code"] == code:
            if c["qty"] + qty > inventory[code]["quantity"]:
                print("Not enough stock for total cart quantity.")
                return
            c["qty"] += qty
            print("Item quantity updated in cart.")
            return
    cart.append({"code": code, "name": inventory[code]["name"], "price": inventory[code]["price"], "qty": qty})
    print("Item added to cart successfully!")
    
# option of removing item from cart
# updates cart list accordingly

def remove_from_cart():
    if not cart:
        print("Cart is empty.")
        return

    code = input("Enter item CODE to remove from cart: ").strip()
    for i, item in enumerate(cart):
        if item["code"] == code:
            if item["qty"] == 1:
                cart.pop(i)
                print(f"{item['name']} removed from cart.")
                return

            try:
                qty = int(input(f"You have {item['qty']} in cart. Enter quantity to remove: "))
            except ValueError:
                print("Invalid quantity.")
                return

            if qty <= 0:
                print("Quantity must be greater than 0.")
                return
            if qty > item["qty"]:
                print(f"Cannot remove {qty}. You only have {item['qty']} in cart.")
                return

            if qty == item["qty"]:
                cart.pop(i)
                print(f"{item['name']} removed from cart.")
            else:
                item["qty"] -= qty
                print(f"Removed {qty} of {item['name']}. Remaining in cart: {item['qty']}.")
            return

    print("Item not found in cart.")
# display items added to cart
# calculate subtotal of cart items

def view_cart():
    if not cart:
        print("Cart is empty.")
        return
    total = 0
    print("\n--- CART ---")

    #loop through cart items

    for item in cart:

        #calculate total cost

        cost = item["price"] * item["qty"]
        total += cost
        print(item["name"], "| Qty:", item["qty"], "| Cost:", cost)

        #display cart summary

    print("Subtotal:", total)

# processes billing and payment
# Applies discounts and saves purchase history

def checkout():
    global users
    if not cart:
        print("Cart empty.")
        return
    
    subtotal = 0
    
    for item in cart:
        cost = item["price"] * item["qty"]

        #calculate subtotal of cart
    subtotal = 0
    for item in cart:
        if item["code"] not in inventory or item["qty"] > inventory[item["code"]]["quantity"]:
            print(f"Stock issue for {item['name']}.")
            return
        subtotal += item["price"] * item["qty"]

    if subtotal < MIN_PURCHASE_AMOUNT:
        #Apply minimum purchase rule
        print(f"Cannot proceed. Minimum purchase amount is Rs. {MIN_PURCHASE_AMOUNT}")
        return
    
    purchased_items = []
    print("\n----- BILL -----")
    
    for item in cart:
        cost = item["price"] * item["qty"]
        print(item["name"], "| Qty:", item["qty"], "| Rs.", cost)

        #deduct purchase quantity from inventory
        inventory[item["code"]]["quantity"] -= item["qty"]
        inventory[item["code"]]["sales_count"] += item["qty"]
        purchased_items.append({"name": item["name"], "qty": item["qty"], "cost": cost})
    
    #Apply slab based discount
 
    discount_rate = 0
    if subtotal >= 5000:
        discount_rate = 0.20
    elif subtotal >= 3000:
        discount_rate = 0.15
    elif subtotal >= 2000:
        discount_rate = 0.10
    promo = input("Enter promo code (or press Enter to skip): ").strip().upper()

#Apply promocode discount

    promo_discount = 0
    if promo in PROMO_CODES:
        promo_discount = subtotal * PROMO_CODES[promo]
        print(f"Promo code applied: {promo} for {int(PROMO_CODES[promo]*100)}% extra discount")
    discount = subtotal * discount_rate + promo_discount
    total = subtotal - discount
    print("----------------")
    print("Subtotal:", subtotal)
    if discount_rate > 0:
        print(f"Discount ({int(discount_rate*100)}%): {subtotal * discount_rate}")
    if promo_discount > 0:
        print(f"Promo Discount: {promo_discount}")
    print("Total Payable:", total)

    #process payment method

    payment = input("Select payment method (Cash/Card/Wallet): ").strip().capitalize() or "Cash"
    print(f"Payment done via {payment}")
    current_time = datetime.now()
    purchase_record = {
        "day": current_time.strftime("%A"),
        "date": current_time.strftime("%Y-%m-%d"),
        "time": current_time.strftime("%H:%M:%S"),
        "amount": total,
        "items": purchased_items,
        "payment_method": payment
    }
    users[current_user]["purchase_history"].append(purchase_record)
    save_users()
    save_inventory()
    try:
        db_save_purchase(current_user, purchase_record)
    except Exception as e:
        print(f"DB purchase save skipped: {e}")
    cart.clear()
    print("Purchase Successful!")
    
    #display logged in user purchase history
    # shows date, items and payment details

def view_purchase_history():

    #save purchase history

    history = users[current_user]["purchase_history"]
    if not history:
        print("No purchases yet.")
        return
    print("\n--- PURCHASE HISTORY ---")

#clear cart after successful checkout

    for p in history:
        print(f"Day: {p['day']} | Date: {p['date']} | Time: {p['time']} | Total: {p['amount']} | Paid via: {p['payment_method']}")
        print("Items Purchased:")
        for item in p["items"]:
            print(f"  {item['name']} | Qty: {item['qty']} | Cost: {item['cost']}")
        print("-------------------------")

#---------------- ADMIN FUNCTIONS ----------------

#admin can add new items to inventory  
def add_item():
    
    code = input("Enter new item code: ").strip()
    if not code:
        print("Item code cannot be empty.")
        return
    if code in inventory:
        print("Item already exists.")
        return
    name = input("Name: ").strip()
    category = input("Category: ").strip()
    try:
        price = float(input("Price: "))
        qty = int(input("Quantity: "))
    except ValueError:
        print("Invalid price or quantity.")
        return
    expiry = input("Expiry date (YYYY-MM-DD or 'no expiry'): ").strip()
    try:
        expiry = expiry_to_str(expiry)
    except ValueError:
        print("Invalid date format. Use YYYY-MM-DD or 'no expiry'.")
        return
    inventory[code] = {"name": name, "category": category, "price": price, "quantity": qty, "expiry": expiry, "sales_count": 0}
    save_inventory()
    print("Item added.")

#update price, quantity or expiry of time
    
def update_item():
    code = input("Enter item code: ").strip()
    if code not in inventory:
        print("Item not found.")
        return

    item = inventory[code]

    print(f"\nUpdating {code}")
    print(f"1. Price    (current {item['price']})")
    print(f"2. Quantity (current {item['quantity']})")
    print(f"3. Expiry   (current {item['expiry']})")
    choice = input("What do you want to update?").strip()

    if choice == "":
        print("Cancelled.")
        return

    elif choice == "1":
        s = input("New price: ").strip()
        try:
            item["price"] = abs(float(s))
        except ValueError:
            print("Invalid price. Enter a number.")
            return

    elif choice == "2":
        s = input("New quantity: ").strip()
        try:
            item["quantity"] = abs(int(s))
        except ValueError:
            print("Invalid quantity. Enter a whole number.")
            return

    elif choice == "3":
        raw_exp = input("New expiry date (YYYY-MM-DD or 'no expiry'): ").strip()
        try:
            item["expiry"] = expiry_to_str(raw_exp)
        except ValueError:
            print("Invalid date format. Use YYYY-MM-DD or 'no expiry'.")
            return

    else:
        print("Invalid choice.")
        return

    save_inventory()
    print("Item updated.")
    
#delete items from inventory

def delete_item():

    code = input("Enter item code to delete: ")
    if code in inventory:
        del inventory[code]
        save_inventory()
        try:
            db_delete_item(code)
        except Exception as e:
            print(f"DB delete skipped: {e}")
        print("Item deleted.")
    else:
        print("Item not found.")

#restocking inventory items

def restock_item():

    code = input("Enter item code to restock: ")
    if code in inventory:
        try:
            qty = int(input("Enter quantity to add: "))
        except ValueError:
            print("Invalid quantity.")
            return
        if qty <= 0:
            print("Quantity must be greater than 0.")
            return
        inventory[code]["quantity"] += qty
        save_inventory()
        print(f"{inventory[code]['name']} restocked. New quantity: {inventory[code]['quantity']}")
    else:
        print("Item not found.")

# display items with low stock
# help admin plan restocking

def check_low_stock():

    print("\n--- LOW STOCK ITEMS ---")
    found = False
    for code, item in inventory.items():
        if item["quantity"] <= LOW_STOCK_LIMIT:
            print(code, item["name"], "| Qty:", item["quantity"])
            found = True
    if not found:
        print("No low stock items.")

# display expired grocery items

def check_expiry_items():
    print("\n--- EXPIRED ITEMS ---")
    today = datetime.now().date()
    found = False
    for code, item in inventory.items():
        try:
            expiry_date = parse_expiry(item["expiry"])
        except ValueError:
            continue
        if expiry_date is not None and expiry_date < today:
            print(code, item["name"], "| Expired on:", expiry_date.strftime("%Y-%m-%d"))
            found = True
    if not found:
        print("No expired items.")

# shows most sold grocery items
# based on sales count

def top_selling_items(n=5):

    sorted_items = sorted(inventory.items(), key=lambda x: x[1]["sales_count"], reverse=True)
    print(f"\n--- TOP {n} SELLING ITEMS ---")
    for i, (code, item) in enumerate(sorted_items[:n], 1):
        print(f"{i}. {item['name']} | Sold Qty: {item['sales_count']}")

#display purchase history of a specific user

def user_purchase_report(): 

    uname = input("Enter username to view purchase history: ")
    if uname in users:
        history = users[uname]["purchase_history"]
        if not history:
            print(f"No purchases yet for {uname}.")
            return
        print(f"\n--- PURCHASE HISTORY OF {uname} ---")
        for p in history:
            print(f"Day: {p['day']} | Date: {p['date']} | Time: {p['time']} | Total: {p['amount']} | Paid via: {p['payment_method']}")
            print("Items Purchased:")
            for item in p["items"]:
                print(f"  {item['name']} | Qty: {item['qty']} | Cost: {item['cost']}")
            print("-------------------------")
    else:
        print("User not found.")

#---------------CONTACT US/COMPLAINS--------------------------

COMPLAINT_TYPES = [
    "Complaint",
    "Problem with an item",
    "Billing issue",
    "Suggestion",
    "Other",
]


class GroceryError(Exception):
    """Domain error shown in frontend warning dialogs."""


def load_complaints():
    items = []
    if os.path.exists(COMPLAINTS_FILE):
        with open(COMPLAINTS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    items.append(json.loads(line))
                except ValueError:
                    continue  # skip a damaged line
    return items


def _save_complaints(items):
    with open(COMPLAINTS_FILE, "w", encoding="utf-8") as f:
        for c in items:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")


def add_complaint(username, kind, subject, message):
    subject = (subject or "").strip()
    message = (message or "").strip()
    if not subject:
        raise GroceryError("Please enter a subject.")
    items = load_complaints()
    new_id = max((c["id"] for c in items), default=0) + 1
    items.append({
        "id": new_id,
        "username": username,
        "type": kind,
        "subject": subject,
        "message": message,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "status": "Open",
    })
    _save_complaints(items)
    return new_id


def complaints_for(username):
    return [c for c in load_complaints() if c.get("username") == username]


def set_complaint_status(complaint_id, status):
    items = load_complaints()
    for c in items:
        if c["id"] == complaint_id:
            c["status"] = status
            _save_complaints(items)
            return
    raise GroceryError("That message no longer exists.")


def delete_complaint(complaint_id):
    items = load_complaints()
    kept = [c for c in items if c["id"] != complaint_id]
    if len(kept) == len(items):
        raise GroceryError("That message no longer exists.")
    _save_complaints(kept)

#---------------- MENUS ----------------

#display user menu options

def user_menu():
    while True:
        print(f"\n--- USER MENU ({current_user}) ---")
        print("1. View items")
        print("2. Search item")
        print("3. Scan & add to cart")
        print("4. View cart")
        print("5. Remove item from cart")
        print("6. Checkout")
        print("7. Purchase history")
        print("8. Change password")
        print("9. Back")

        ch = input("Choice: ")

        if ch == "1": view_items()
        elif ch == "2": search_item()
        elif ch == "3": add_to_cart()
        elif ch == "4": view_cart()
        elif ch == "5": remove_from_cart()
        elif ch == "6": checkout()
        elif ch == "7": view_purchase_history()
        elif ch == "8": change_password(current_user)
        elif ch == "9": break

# display admin control menu

def admin_menu():
    while True:
        print("\n--- ADMIN MENU ---")
        print("1. View items")
        print("2. Add item")
        print("3. Update item")
        print("4. Delete item")
        print("5. Restock item")
        print("6. Low stock report")
        print("7. Expiry report")
        print("8. Top selling items")
        print("9. User purchase report")
        print("10. Back")

        ch = input("Choice: ")
        
        if ch == "1": view_items()
        elif ch == "2": add_item()
        elif ch == "3": update_item()
        elif ch == "4": delete_item()
        elif ch == "5": restock_item()
        elif ch == "6": check_low_stock()
        elif ch == "7": check_expiry_items()
        elif ch == "8": top_selling_items()
        elif ch == "9": user_purchase_report()
        elif ch == "10": break

#---------------- MAIN PROGRAM ----------------

if __name__ == "__main__":
    load_inventory()
    load_users()
    while True:
        print("\n===== GROCERY MANAGEMENT SYSTEM =====")
        print("1. Register User")
        print("2. Login User")
        print("3. Admin Login")
        print("4. Exit")
        choice = input("Choice: ").strip()
        if choice == "1":
            uname = register_user()
            if uname:
                current_user = uname
                user_menu()
        elif choice == "2":
            uname = login_user()
            if uname:
                current_user = uname
                user_menu()
        elif choice == "3":
            admin_pwd = input("Enter admin password: ").strip()
            if admin_pwd == "admin123":
                admin_menu()
            else:
                print("Incorrect admin password.")
        elif choice == "4":
            print()
            print("Thankyou for shopping with us!")
            print("System Closed.")
            break
