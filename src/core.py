"""
  BACKEND ADAPTER      glue between the window and your backend (see its comment)
  styling helpers      colours, fonts, table + dialog helpers
  App                  main window; swaps between the three screens
  LoginFrame           log in / create account / admin
  CustomerFrame        tabs: Shop, Cart, My purchases, Account
  AdminFrame           tabs: Inventory, Reports, Customers
  ItemDialog, ReceiptDialog   pop-up windows
"""
# =====================================================================
# BACKEND ADAPTER
# =====================================================================
import json
import os
import sys
from datetime import date, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Grocery_backend as gb       

# Keep complaints in the same writable location as the app's SQLite database.
APP_DATA_DIR = os.getenv("FLET_APP_STORAGE_DATA") or os.path.dirname(os.path.abspath(__file__))
COMPLAINTS_FILE = os.path.join(APP_DATA_DIR, "complaints.txt")
ADMIN_PASSWORD = "admin123"           
PAYMENT_METHODS = ["Cash", "Card", "Wallet"]
DISCOUNT_SLABS = [(5000, 0.20), (3000, 0.15), (2000, 0.10)]  

class GroceryError(Exception):
    """A problem the user can fix; the message is safe to show on screen."""

def money(value):
    return f"Rs. {value:,.2f}"

class Session:
    """The logged-in shopper. The cart is your backend's own gb.cart list."""
    def __init__(self, username=None):
        self.username = username
        gb.current_user = username
        gb.cart.clear()

    @property
    def cart(self):
        return gb.cart

class _Core:
    # settings and live data 
    MIN_PURCHASE_AMOUNT = gb.MIN_PURCHASE_AMOUNT
    LOW_STOCK_LIMIT = gb.LOW_STOCK_LIMIT
    PAYMENT_METHODS = PAYMENT_METHODS           

    @property
    def inventory(self):
        return gb.inventory

    @property
    def users(self):
        return gb.users

    db_online = False

    # ---- start-up -----------------------------------------------------
    def load_all(self):
        gb.load_inventory()
        gb.load_users()
        for it in gb.inventory.values():        # DB dates -> "YYYY-MM-DD" text
            try:
                it["expiry"] = gb.expiry_to_str(it["expiry"])
            except ValueError:
                pass
        try:
            gb.get_db_connection().close()
            self.db_online = True
        except Exception:
            self.db_online = False

    # ---- small helpers --------------------------------------------------
    def parse_int(self, text, label="Value"):
        try:
            return int(str(text).strip())
        except ValueError:
            raise GroceryError(f"{label} must be a whole number.")

    def _price(self, text):
        try:
            return float(str(text).strip())
        except ValueError:
            raise GroceryError("Price must be a number.")

    def _expiry(self, text):
        try:
            return gb.expiry_to_str(text)
        except ValueError:
            raise GroceryError("Expiry must look like 2027-12-31, or type: no expiry")

    def is_expired(self, item):
        try:
            d = gb.parse_expiry(item["expiry"])
        except ValueError:
            return False
        return d is not None and d < date.today()

    def is_low_stock(self, item):
        return item["quantity"] <= gb.LOW_STOCK_LIMIT

    # ---- accounts ---------------------------------------------------
    def register_user(self, username, password):
        uname, pwd = (username or "").strip().lower(), (password or "").strip()
        if not uname:
            raise GroceryError("Username cannot be empty.")
        if uname in gb.users:
            raise GroceryError("That username is already taken.")
        if not pwd:
            raise GroceryError("Password cannot be empty.")
        gb.users[uname] = {"password": pwd, "purchase_history": []}
        gb.save_users()
        return uname

    def login_user(self, username, password):
        uname, pwd = (username or "").strip().lower(), (password or "").strip()
        if uname in gb.users and gb.users[uname]["password"] == pwd:
            return uname
        raise GroceryError("Wrong username or password.")

    def check_admin_password(self, password):
        if (password or "").strip() != ADMIN_PASSWORD:
            raise GroceryError("Incorrect admin password.")

    def change_password(self, username, new_password):
        if not (new_password or "").strip():
            raise GroceryError("Password cannot be empty.")
        gb.users[username]["password"] = new_password
        gb.save_users()

    # ---- browsing -----------------------------------------------------------
    def categories(self):
        return sorted({it["category"] for it in gb.inventory.values()})

    def get_items(self, sort_by=None, search="", category=None):
        key = (search or "").strip().lower()
        rows = []
        for code, it in gb.inventory.items():
            if key and key not in it["name"].lower() and key not in it["category"].lower() \
                    and key not in code.lower():
                continue
            if category and category != "All" and it["category"] != category:
                continue
            rows.append((code, it))
        if sort_by == "price":
            rows.sort(key=lambda r: r[1]["price"], reverse=True)
        elif sort_by == "quantity":
            rows.sort(key=lambda r: r[1]["quantity"], reverse=True)
        elif sort_by == "name":
            rows.sort(key=lambda r: r[1]["name"].lower())
        return rows

    # ---- cart  ------------
    def cart_line(self, session, code):
        return next((l for l in gb.cart if l["code"] == code), None)

    def cart_subtotal(self, session):
        return sum(l["price"] * l["qty"] for l in gb.cart)

    def add_to_cart(self, session, code, qty):
        item = gb.inventory.get(code)
        if item is None:
            raise GroceryError("Item not found.")
        if qty <= 0:
            raise GroceryError("Quantity must be greater than 0.")
        if qty > item["quantity"]:
            raise GroceryError(f"Not enough stock - only {item['quantity']} available.")
        try:
            expiry = gb.parse_expiry(item["expiry"])
        except ValueError:
            raise GroceryError("This item has an invalid expiry date stored.")
        if expiry is not None and expiry < date.today():
            raise GroceryError(f"{item['name']} expired on {expiry:%Y-%m-%d} and cannot be added.")
        line = self.cart_line(session, code)
        if line:
            if line["qty"] + qty > item["quantity"]:
                raise GroceryError(f"Not enough stock for that total - you already have "
                                   f"{line['qty']} in the cart and only {item['quantity']} exist.")
            line["qty"] += qty
            return f"Updated {item['name']}: {line['qty']} in cart."
        gb.cart.append({"code": code, "name": item["name"], "price": item["price"], "qty": qty})
        return f"Added {qty} x {item['name']} to the cart."

    def remove_from_cart(self, session, code, qty=None):
        line = self.cart_line(session, code)
        if line is None:
            raise GroceryError("That item is not in the cart.")
        if qty is None or qty == line["qty"]:
            gb.cart.remove(line)
            return f"Removed {line['name']} from the cart."
        if qty <= 0:
            raise GroceryError("Quantity must be greater than 0.")
        if qty > line["qty"]:
            raise GroceryError(f"You only have {line['qty']} of {line['name']} in the cart.")
        line["qty"] -= qty
        return f"Removed {qty} of {line['name']}. {line['qty']} left in the cart."

    # ---- billing ---------------------------------------------------------
    def calculate_bill(self, subtotal, promo=""):
        slab_rate = next((r for minimum, r in DISCOUNT_SLABS if subtotal >= minimum), 0.0)
        code = (promo or "").strip().upper()
        promo_rate = gb.PROMO_CODES.get(code, 0.0)
        slab_discount, promo_discount = subtotal * slab_rate, subtotal * promo_rate
        return {"subtotal": subtotal, "slab_rate": slab_rate, "slab_discount": slab_discount,
                "promo_code": code if promo_rate else "", "promo_rate": promo_rate,
                "promo_discount": promo_discount, "promo_invalid": bool(code) and not promo_rate,
                "discount": slab_discount + promo_discount,
                "total": subtotal - slab_discount - promo_discount}

    def validate_checkout(self, session):
        if not gb.cart:
            raise GroceryError("Your cart is empty.")
        subtotal = 0
        for line in gb.cart:
            item = gb.inventory.get(line["code"])
            if item is None or line["qty"] > item["quantity"]:
                raise GroceryError(f"Stock problem with {line['name']} - please adjust your cart.")
            subtotal += line["price"] * line["qty"]
        if subtotal < gb.MIN_PURCHASE_AMOUNT:
            raise GroceryError(f"Minimum purchase is {money(gb.MIN_PURCHASE_AMOUNT)}. "
                               f"Your cart is {money(subtotal)}.")
        return subtotal

    def checkout(self, session, promo="", payment="Cash"):
        subtotal = self.validate_checkout(session)
        bill = self.calculate_bill(subtotal, promo)
        payment = (payment or "").strip().capitalize() or "Cash"
        purchased = []
        for line in gb.cart:
            cost = line["price"] * line["qty"]
            gb.inventory[line["code"]]["quantity"] -= line["qty"]
            gb.inventory[line["code"]]["sales_count"] += line["qty"]
            purchased.append({"name": line["name"], "qty": line["qty"], "cost": cost})
        now = datetime.now()
        record = {"day": now.strftime("%A"), "date": now.strftime("%Y-%m-%d"),
                  "time": now.strftime("%H:%M:%S"), "amount": round(bill["total"], 2),
                  "items": purchased, "payment_method": payment}
        gb.users[session.username]["purchase_history"].append(record)
        gb.save_users()
        gb.save_inventory()
        try:
            gb.db_save_purchase(session.username, record)
        except Exception as e:
            print(f"DB purchase save skipped: {e}")
        gb.cart.clear()
        return record, bill

    def user_history(self, username):
        if username not in gb.users:
            raise GroceryError("User not found.")
        return gb.users[username]["purchase_history"]

    # ---- admin ----------------------------------------- -----------------
    def add_item(self, code, name, category, price, quantity, expiry):
        code, name, category = (code or "").strip(), (name or "").strip(), (category or "").strip()
        if not code:
            raise GroceryError("Item code cannot be empty.")
        if code in gb.inventory:
            raise GroceryError(f"Code {code} is already used by {gb.inventory[code]['name']}.")
        if not name:
            raise GroceryError("Name cannot be empty.")
        price, qty = self._price(price), self.parse_int(quantity, "Quantity")
        if price < 0 or qty < 0:
            raise GroceryError("Price and quantity cannot be negative.")
        gb.inventory[code] = {"name": name, "category": category or "general", "price": price,
                              "quantity": qty, "expiry": self._expiry(expiry), "sales_count": 0}
        gb.save_inventory()

    def update_item(self, code, name=None, category=None, price=None, quantity=None, expiry=None):
        if code not in gb.inventory:
            raise GroceryError("Item not found.")
        changes = {}
        if name is not None:
            if not name.strip():
                raise GroceryError("Name cannot be empty.")
            changes["name"] = name.strip()
        if category is not None:
            changes["category"] = category.strip() or "general"
        if price is not None:
            p = self._price(price)
            if p < 0:
                raise GroceryError("Price cannot be negative.")
            changes["price"] = p
        if quantity is not None:
            q = self.parse_int(quantity, "Quantity")
            if q < 0:
                raise GroceryError("Quantity cannot be negative.")
            changes["quantity"] = q
        if expiry is not None:
            changes["expiry"] = self._expiry(expiry)
        gb.inventory[code].update(changes)
        gb.save_inventory()

    def delete_item(self, code):
        if code not in gb.inventory:
            raise GroceryError("Item not found.")
        del gb.inventory[code]
        gb.save_inventory()
        try:
            gb.db_delete_item(code)
        except Exception as e:
            print(f"DB delete skipped: {e}")

    def restock_item(self, code, qty):
        if code not in gb.inventory:
            raise GroceryError("Item not found.")
        if qty <= 0:
            raise GroceryError("Quantity must be greater than 0.")
        gb.inventory[code]["quantity"] += qty
        gb.save_inventory()
        return gb.inventory[code]["quantity"]

    def low_stock_items(self):
        return [(c, it) for c, it in gb.inventory.items() if self.is_low_stock(it)]

    def expired_items(self):
        return [(c, it, gb.parse_expiry(it["expiry"])) for c, it in gb.inventory.items()
                if self.is_expired(it)]

    def top_selling(self, n=5):
        return sorted(gb.inventory.items(), key=lambda r: r[1]["sales_count"], reverse=True)[:n]
    
    # ---- text for receipts and history ------------------------------------------------
    def format_purchase(self, p):
        lines = [f"{p['day']}  {p['date']}  {p['time']}",
                 f"Total {money(p['amount'])}  -  paid by {p['payment_method']}"]
        for it in p["items"]:
            lines.append(f"   {it['name']:<22} x{it['qty']:<4} {money(it['cost']):>14}")
        return "\n".join(lines)

    def format_bill_lines(self, bill):
        w = 42
        lines = [f"{'Subtotal':<{w - 16}}{money(bill['subtotal']):>16}"]
        if bill["slab_rate"]:
            label = f"Volume discount ({int(bill['slab_rate'] * 100)}%)"
            lines.append(f"{label:<{w - 16}}{'-' + money(bill['slab_discount']):>16}")
        if bill["promo_code"]:
            label = f"Promo {bill['promo_code']} ({int(bill['promo_rate'] * 100)}%)"
            lines.append(f"{label:<{w - 16}}{'-' + money(bill['promo_discount']):>16}")
        lines += ["-" * w, f"{'TOTAL PAYABLE':<{w - 16}}{money(bill['total']):>16}"]
        return "\n".join(lines)

    def format_receipt(self, record, bill, username):
        w = 42
        out = ["=" * w, "GROCERY STORE".center(w), "=" * w, f"Customer : {username}",
               f"Date     : {record['date']} ({record['day']}) {record['time']}",
               "-" * w, f"{'Item':<22}{'Qty':>4}{'Cost':>16}"]
        for it in record["items"]:
            out.append(f"{it['name'][:21]:<22}{it['qty']:>4}{it['cost']:>16,.2f}")
        out += ["-" * w, self.format_bill_lines(bill), f"Paid via : {record['payment_method']}",
                "=" * w, "Thank you for shopping with us!".center(w)]
        return "\n".join(out)
    
    # ---- contact us / complaints (kept in complaints.txt) ----------
        COMPLAINT_TYPES = ["Complaint", "Problem with an item", "Billing issue", "Suggestion", "Other"]

        def load_complaints(self):
            items = []
            if os.path.exists(COMPLAINTS_FILE):
                with open(COMPLAINTS_FILE, "r", encoding="utf-8") as f:
                    for line in f:
                        try:
                            items.append(json.loads(line))
                        except ValueError:
                            continue                      # skip a damaged line
            return items

        def _save_complaints(self, items):
            with open(COMPLAINTS_FILE, "w", encoding="utf-8") as f:
                for c in items:
                    f.write(json.dumps(c) + "\n")

        def add_complaint(self, username, kind, subject, message):
            subject, message = (subject or "").strip(), (message or "").strip()
            if not subject:
                raise GroceryError("Please enter a subject.")
            if len(message) < 10:
                raise GroceryError("Please describe the problem in a little more detail "
                                   "(at least 10 characters).")
            items = self.load_complaints()
            new_id = max([c["id"] for c in items], default=0) + 1
            items.append({"id": new_id, "username": username, "type": kind, "subject": subject,
                          "message": message, "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                          "status": "Open"})
            self._save_complaints(items)
            return new_id

        def complaints_for(self, username):
            return [c for c in self.load_complaints() if c["username"] == username]

        def set_complaint_status(self, complaint_id, status):
            items = self.load_complaints()
            for c in items:
                if c["id"] == complaint_id:
                    c["status"] = status
                    return self._save_complaints(items)
            raise GroceryError("That message no longer exists.")

        def delete_complaint(self, complaint_id):
            items = self.load_complaints()
            kept = [c for c in items if c["id"] != complaint_id]
            if len(kept) == len(items):
                raise GroceryError("That message no longer exists.")
            self._save_complaints(kept)
    
core = _Core()
core.Session = Session

import traceback
