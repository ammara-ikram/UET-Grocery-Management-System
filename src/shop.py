import os
import flet as ft
from core import core, GroceryError, money
from menu import text, BG, PANEL, LINE, INK, MUTED, ACCENT
from account import account_screen

HEADER, BAD, GOOD, WARN = "#265f48", "#b91c1c", "#1f7a3f", "#b45309"
PICS = {"milk pack": "milk_pack.png", "eggs": "eggs.png", "butter": "butter.png",
        "biscuit": "biscuit.png", "sandwitch": "sandwitch.png", "chips": "chips.png"}
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
SORTS = {"Original order": None, "Price: high to low": "price",
         "Stock: most first": "quantity", "Name: A to Z": "name"}
TABS = ["Shop", "Cart", "My purchases", "Account", "Contact us"]

def button(label, action, accent=True, **kw):
    return ft.Button(label, on_click=action, bgcolor=ACCENT if accent else "#e4eae3",
                     color="white" if accent else INK, **kw)

def picture(name):
    # same rule as the original: special names first, otherwise <name>.png
    key = (name or "").strip().lower()
    f = PICS.get(key, key.replace(" ", "_") + ".png")
    found = os.path.exists(os.path.join(ASSETS, f))
    return ft.Image(src=f, width=44, height=44) if found else ft.Container(width=44)

def wide(page):
    return isinstance(page.width, (int, float)) and page.width >= 900

def table(headers, rows, fill=True):
    grid = ft.DataTable(
        columns=[ft.DataColumn(ft.Text(h, weight=ft.FontWeight.BOLD, color=INK)) for h in headers],
        rows=rows, bgcolor=PANEL, data_row_max_height=56, column_spacing=18)
    row = grid if fill else ft.Row([grid], scroll=ft.ScrollMode.AUTO)
    return ft.Column([row], expand=True, scroll=ft.ScrollMode.AUTO,
                     horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

def header_bar(title, subtitle, on_logout):
    return ft.Container(ft.Row([
        ft.Row([text(title, 20, "white", True), text(subtitle, 12, "#bcd6c6")],
               wrap=True, expand=True, spacing=12),
        ft.Button("Log out", on_click=lambda e: on_logout(), bgcolor="#b12429", color="white")]),
        bgcolor=HEADER, padding=14)

def tab_bar(page, tabs, on_menu):
    menu = button("<  Main menu", lambda e: on_menu())
    if wide(page):
        return ft.Row([tabs, menu], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
    return ft.Column([tabs, menu])

def customer_screen(page, session, tab, on_menu, on_logout, set_status, search="", category="All"):
    content = ft.Container(expand=True, padding=12)
    tab_row = ft.Row(scroll=ft.ScrollMode.AUTO)

    def warn(title, message):
        page.show_dialog(ft.AlertDialog(title=ft.Text(title), content=ft.Text(message),
                                        actions=[button("OK", lambda e: page.pop_dialog())]))

    def open_tab(name):
        count = sum(l["qty"] for l in session.cart)
        tab_row.controls = [button(f"Cart ({count})" if t == "Cart" and count else t,
                                   lambda e, t=t: open_tab(t), accent=t == name) for t in TABS]
        if name == "Shop":
            shop()
        elif name == "Cart":
            cart()
        else:
            content.content = account_screen(page, session, name, set_status, warn, button, lambda h, r: table(h, r, wide(page)))
        page.update()

    def shop():
        selected = {"code": None}
        results = ft.Container(expand=True)
        cats = ["All"] + core.categories()

        def dropdown(label, value, values):
            return ft.Dropdown(label=label, value=value, width=190, bgcolor=PANEL,
                               options=[ft.DropdownOption(key=v, text=v) for v in values],
                               on_select=lambda e: refresh())

        box = ft.TextField(label="Search", value=search, width=230, bgcolor=PANEL,
                           on_change=lambda e: refresh())
        cat = dropdown("Category", category if category in cats else "All", cats)
        sort = dropdown("Sort", "Original order", list(SORTS))
        qty = ft.TextField(label="Quantity", value="1", width=90, bgcolor=PANEL,
                           keyboard_type=ft.KeyboardType.NUMBER)

        def select(code):
            if selected["code"] == code:   # second tap = double-click
                return add()
            selected["code"] = code
            refresh()

        def add(e=None):
            if not selected["code"]:
                return set_status("Select an item first, then press Add to cart.", WARN)
            try:
                message = core.add_to_cart(session, selected["code"],
                                           core.parse_int(qty.value, "Quantity"))
            except GroceryError as ex:
                return warn("Can't add to cart", str(ex))
            set_status(message, GOOD)
            open_tab_bar()

        def refresh():
            rows = []
            for code, it in core.get_items(sort_by=SORTS[sort.value], search=box.value,
                                           category=cat.value):
                state, color = (("Expired", BAD) if core.is_expired(it) else
                                ("Low stock", WARN) if core.is_low_stock(it) else ("", INK))
                values = [code, it["name"], it["category"], money(it["price"]),
                          str(it["quantity"]), it["expiry"], state]
                chosen = code == selected["code"]
                cells = [ft.DataCell(ft.Text(v, color="white" if chosen else color),
                                     on_tap=lambda e, c=code: select(c)) for v in values]
                cells.insert(0, ft.DataCell(picture(it["name"])))
                rows.append(ft.DataRow(cells=cells, color=ACCENT if chosen else None))
            results.content = table(["", "Code", "Item", "Category", "Price", "Stock",
                                     "Expiry", ""], rows, wide(page))
            page.update()

        note = text("Amber = low stock.  Red = expired and cannot be bought.", 12, MUTED)
        filters = ft.Row([box, cat, sort], wrap=True)
        if wide(page):
            note.expand, note.text_align = True, ft.TextAlign.RIGHT
            content.content = ft.Column([filters, results,
                                         ft.Row([qty, button("Add to cart", add), note])])
        else:
            results.expand, results.height = None, 420
            content.content = ft.Column(
                [filters, results, ft.Row([qty, button("Add to cart", add)], wrap=True), note],
                scroll=ft.ScrollMode.AUTO)
        refresh()

    def open_tab_bar():
        count = sum(l["qty"] for l in session.cart)
        tab_row.controls[1].content = f"Cart ({count})" if count else "Cart"
        page.update()

    def cart():
        selected = {"code": None}
        payment = ft.Dropdown(label="Pay with", value=core.PAYMENT_METHODS[0], bgcolor=PANEL,
                              options=[ft.DropdownOption(key=v, text=v) for v in core.PAYMENT_METHODS])
        promo = ft.TextField(label="Promo code", bgcolor=PANEL, on_change=lambda e: update_bill())
        note, lines = ft.Text("", size=12), ft.Column()
        rule = ft.Text("", size=12, color=MUTED)
        items = ft.Container(height=300)
        pay = button("Pay and check out", lambda e: checkout())

        def update_bill():
            subtotal = core.cart_subtotal(session)
            bill = core.calculate_bill(subtotal, promo.value)
            rows = [("Subtotal", money(subtotal))]
            if bill["slab_rate"]:
                rows.append((f"Volume discount ({int(bill['slab_rate'] * 100)}%)",
                             "-" + money(bill["slab_discount"])))
            if bill["promo_code"]:
                rows.append((f"Promo {bill['promo_code']} ({int(bill['promo_rate'] * 100)}%)",
                             "-" + money(bill["promo_discount"])))
            rows.append(("Total", money(bill["total"])))
            lines.controls = [ft.Row([text(a, 15 if a == "Total" else 13, bold=a == "Total"),
                                      text(b, 15 if a == "Total" else 13, bold=a == "Total")],
                                     alignment=ft.MainAxisAlignment.SPACE_BETWEEN) for a, b in rows]
            note.value, note.color = "", MUTED
            if bill["promo_invalid"]:
                note.value, note.color = "That code isn't valid.", BAD
            elif bill["promo_code"]:
                note.value, note.color = f"{int(bill['promo_rate'] * 100)}% off applied.", GOOD
            rule.value = ""
            pay.disabled = not session.cart or subtotal < core.MIN_PURCHASE_AMOUNT
            if session.cart and pay.disabled:
                rule.value = (f"Add {money(core.MIN_PURCHASE_AMOUNT - subtotal)} more to reach the "
                              f"{money(core.MIN_PURCHASE_AMOUNT)} minimum.")
            page.update()

        def select(code):
            selected["code"] = code
            draw()

        def draw():
            rows = []
            for l in session.cart:
                chosen = l["code"] == selected["code"]
                values = [l["code"], l["name"], money(l["price"]), str(l["qty"]),
                          money(l["price"] * l["qty"])]
                cells = [ft.DataCell(ft.Text(v, color="white" if chosen else INK),
                                     on_tap=lambda e, c=l["code"]: select(c)) for v in values]
                cells.insert(0, ft.DataCell(picture(l["name"])))
                rows.append(ft.DataRow(cells=cells, color=ACCENT if chosen else None))
            items.content = table(["", "Code", "Item", "Price", "Qty", "Line total"], rows, wide(page))
            empty.visible = not session.cart
            update_bill()

        def do_remove(code, qty):
            try:
                message = core.remove_from_cart(session, code, qty)
            except GroceryError as ex:
                return warn("Can't remove", str(ex))
            set_status(message, GOOD)
            selected["code"] = None
            open_tab_bar()
            draw()

        def remove(e):
            line = core.cart_line(session, selected["code"])
            if not line:
                return set_status("Select a cart line first.", WARN)
            if line["qty"] == 1:
                return do_remove(line["code"], None)
            amount = ft.TextField(value=str(line["qty"]), keyboard_type=ft.KeyboardType.NUMBER)

            def ok(e):
                v = (amount.value or "").strip()
                if not v.isdigit() or not 1 <= int(v) <= line["qty"]:
                    amount.error = f"1 - {line['qty']}"
                    return page.update()
                page.pop_dialog()
                do_remove(line["code"], int(v))

            page.show_dialog(ft.AlertDialog(
                title=ft.Text("Remove from cart"),
                content=ft.Column([ft.Text(f"You have {line['qty']} x {line['name']}.\n"
                                           "How many do you want to remove?"), amount], tight=True),
                actions=[button("OK", ok), button("Cancel", lambda e: page.pop_dialog(), False)]))

        def receipt(body):
            async def copy(e):
                await ft.Clipboard().set(body)
                e.control.content = "Copied"
                page.update()

            page.show_dialog(ft.AlertDialog(
                modal=True, title=ft.Text("Receipt"),
                content=ft.Column([ft.Row([ft.Text(body, font_family="monospace", size=11)],
                                          scroll=ft.ScrollMode.AUTO)],
                                  tight=True, scroll=ft.ScrollMode.AUTO),
                actions=[button("Copy receipt", copy, False),
                         button("Done", lambda e: page.pop_dialog())]))

        def checkout():
            try:
                subtotal = core.validate_checkout(session)
            except GroceryError as ex:
                return warn("Can't check out", str(ex))
            total = core.calculate_bill(subtotal, promo.value)["total"]

            def yes(e):
                page.pop_dialog()
                try:
                    record, bill = core.checkout(session, promo.value, payment.value)
                except GroceryError as ex:
                    return warn("Can't check out", str(ex))
                promo.value = ""
                open_tab_bar()
                draw()
                set_status("Purchase complete. Thank you!", GOOD)
                receipt(core.format_receipt(record, bill, session.username))

            page.show_dialog(ft.AlertDialog(
                title=ft.Text("Confirm payment"),
                content=ft.Text(f"Pay {money(total)} with {payment.value}?"),
                actions=[button("Yes", yes), button("No", lambda e: page.pop_dialog(), False)]))

        empty = text("Your cart is empty. Add items from the Shop tab.", 12, MUTED)
        left = [items, ft.Row([button("Remove selected", remove, False), empty], wrap=True)]
        bill = ft.Container(ft.Column([text("Your bill", 15, bold=True), promo, note, payment,
                                       ft.Divider(color=LINE), lines, pay, rule],
                                      scroll=ft.ScrollMode.AUTO,
                                      horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                            border=ft.Border.all(1, LINE), padding=16)
        if wide(page):
            items.height, items.expand, bill.width = None, True, 320
            content.content = ft.Row([ft.Column(left, expand=True), bill], spacing=16,
                                     vertical_alignment=ft.CrossAxisAlignment.STRETCH)
        else:
            content.content = ft.Column(left + [bill], scroll=ft.ScrollMode.AUTO)
        draw()

    header = header_bar("UET Grocery Store", f"Signed in as {session.username}", on_logout)
    screen = ft.Column([header, ft.Container(height=4, bgcolor="#f59e0b"), tab_bar(page, tab_row, on_menu), content],
                       spacing=4, expand=True)
    open_tab(tab)
    return screen
