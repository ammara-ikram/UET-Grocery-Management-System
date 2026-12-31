import flet as ft
import Grocery_backend as gb
from core import core, GroceryError, money
from menu import text, PANEL, LINE, INK, MUTED, ACCENT
from shop import button, table, wide, header_bar, tab_bar, BAD, GOOD, WARN

TABS = ["Inventory", "Reports", "Customers", "Complaints"]

def admin_screen(page, tab, on_menu, on_logout, set_status):
    content = ft.Container(expand=True, padding=12)
    tab_row = ft.Row(scroll=ft.ScrollMode.AUTO)

    def close(e=None):
        page.pop_dialog()

    def dialog(title, body, *actions):
        page.show_dialog(ft.AlertDialog(title=ft.Text(title), content=body, actions=list(actions)))

    def warn(title, message):
        dialog(title, ft.Text(message), button("OK", close))

    def ask(title, message, yes):
        def go(e):
            close()
            yes()
        dialog(title, ft.Text(message), button("Yes", go), button("No", close, False))

    def cells(values, action, color=INK, chosen=False):
        return ft.DataRow(color=ACCENT if chosen else None, cells=[ft.DataCell(
            ft.Text(str(v), color="white" if chosen else color), on_tap=action) for v in values])

    def box(control):
        return ft.Container(control, bgcolor=PANEL, border=ft.Border.all(1, LINE), padding=12)

    def open_tab(name):
        waiting = sum(1 for c in gb.load_complaints() if c["status"] == "Open")
        tab_row.controls = [button(f"Complaints ({waiting})" if t == "Complaints" and waiting else t,
                                   lambda e, t=t: open_tab(t), t == name) for t in TABS]
        {"Inventory": inventory, "Reports": reports,
         "Customers": customers, "Complaints": complaints}[name]()
        page.update()

    def inventory():
        selected = {"code": None}
        results = ft.Container(expand=True)
        search = ft.TextField(label="Search", bgcolor=PANEL, on_change=lambda e: refresh())

        def select(code):
            if selected["code"] == code:   # second tap = double-click
                return item_dialog(code)
            selected["code"] = code
            refresh()

        def refresh():
            rows = []
            for code, it in core.get_items(search=search.value):
                state, color = (("Expired", BAD) if core.is_expired(it) else
                                ("Low stock", WARN) if core.is_low_stock(it) else ("", INK))
                rows.append(cells([code, it["name"], it["category"], money(it["price"]),
                                   it["quantity"], it["sales_count"], it["expiry"], state],
                                  lambda e, c=code: select(c), color, code == selected["code"]))
            results.content = table(["Code", "Item", "Category", "Price", "Stock", "Sold",
                                     "Expiry", ""], rows, wide(page))
            page.update()

        def chosen():
            if selected["code"] not in core.inventory:
                set_status("Select an item in the table first.", WARN)
                return None
            return selected["code"]

        def changed(message):
            set_status(message, GOOD)
            refresh()

        def item_dialog(code=None):
            it = core.inventory[code] if code else {"name": "", "category": "", "price": "",
                                                    "quantity": "", "expiry": "no expiry"}
            values = dict(it, code=code or "")
            fields = {k: ft.TextField(label=label, value=str(values[k])) for k, label in
                      (("code", "Item code"), ("name", "Name"), ("category", "Category"),
                       ("price", "Price (Rs.)"), ("quantity", "Quantity in stock"),
                       ("expiry", "Expiry date"))}
            fields["code"].disabled = bool(code)
            fields["category"].helper = "Existing: " + ", ".join(core.categories())
            error = ft.Text("", color=BAD)

            def save(e):
                v = {k: f.value for k, f in fields.items()}
                try:
                    if code:
                        core.update_item(code, name=v["name"], category=v["category"],
                                         price=v["price"], quantity=v["quantity"], expiry=v["expiry"])
                    else:
                        core.add_item(v["code"], v["name"], v["category"], v["price"],
                                      v["quantity"], v["expiry"])
                except GroceryError as ex:
                    error.value = str(ex)
                    return page.update()
                close()
                name = v["name"].strip()
                changed(f"Saved changes to {name}." if code else f"Added {name}.")

            dialog("Edit item" if code else "Add item",
                   ft.Column([*fields.values(), text("Use 2027-12-31, or type: no expiry", 12, MUTED),
                              error], tight=True, scroll=ft.ScrollMode.AUTO),
                   button("Cancel", close, False),
                   button("Save changes" if code else "Add item", save))

        def edit(e):
            if chosen():
                item_dialog(selected["code"])

        def restock(e):
            code = chosen()
            if not code:
                return
            name = core.inventory[code]["name"]
            amount = ft.TextField(value="10", keyboard_type=ft.KeyboardType.NUMBER)

            def ok(e):
                v = (amount.value or "").strip()
                if not v.isdigit() or int(v) < 1:
                    amount.error = "Minimum 1"
                    return page.update()
                close()
                try:
                    new = core.restock_item(code, int(v))
                except GroceryError as ex:
                    return warn("Can't restock", str(ex))
                changed(f"{name} restocked. {new} now in stock.")

            dialog("Restock", ft.Column([ft.Text(f"How many units of {name} are you adding?"),
                                         amount], tight=True),
                   button("OK", ok), button("Cancel", close, False))

        def delete(e):
            code = chosen()
            if not code:
                return
            name = core.inventory[code]["name"]

            def yes():
                try:
                    core.delete_item(code)
                except GroceryError as ex:
                    return warn("Can't delete", str(ex))
                changed(f"Deleted {name}.")

            ask("Delete item", f"Delete {name} (code {code}) permanently?", yes)

        content.content = ft.Column([
            ft.Row([button("Add item", lambda e: item_dialog()), button("Edit", edit),
                    button("Restock", restock), button("Delete", delete), search], wrap=True),
            results, text("Double-click a row to edit it.  Amber = low stock, red = expired.",
                          12, MUTED)])
        if not wide(page):
            results.expand, results.height = None, 420
            content.content.scroll = ft.ScrollMode.AUTO
        refresh()

    def reports():
        def section(title, headers, rows, empty, color=INK):
            rows = rows or [["", empty, ""]]
            return ft.Column(expand=wide(page), controls=[text(title, 15, bold=True),
                              ft.Container(table(headers, [cells(r, None, color) for r in rows], False),
                                           height=None if wide(page) else 240,
                                           expand=wide(page))])
        sold = [it for c, it in core.top_selling(5) if it["sales_count"] > 0]
        parts = [
            section("Low stock", ["Code", "Item", "Left"],
                    [[c, i["name"], i["quantity"]] for c, i in core.low_stock_items()],
                    "Nothing is running low", WARN),
            section("Expired", ["Code", "Item", "Expired on"],
                    [[c, i["name"], w.strftime("%Y-%m-%d")] for c, i, w in core.expired_items()],
                    "Nothing has expired", BAD),
            section("Best sellers", ["#", "Item", "Sold"],
                    [[n, i["name"], i["sales_count"]] for n, i in enumerate(sold, 1)],
                    "No sales yet")]
        layout = (ft.Row(parts, expand=True, vertical_alignment=ft.CrossAxisAlignment.STRETCH)
                  if wide(page) else ft.Column(parts, expand=True, scroll=ft.ScrollMode.AUTO))
        content.content = ft.Column([layout, text(f"Low stock means {core.LOW_STOCK_LIMIT} or fewer in stock.", 12,MUTED)])

    def customers():
        detail = text("Select a customer to see their purchases." if core.users
                      else "No customers have registered yet.", font_family="monospace")

        def show(name):
            history = core.user_history(name)
            detail.value = ("\n\n".join(core.format_purchase(p) for p in reversed(history))
                            if history else f"{name} hasn't bought anything yet.")
            page.update()

        rows = []
        for name in sorted(core.users):
            h = core.users[name]["purchase_history"]
            rows.append(cells([name, len(h), money(sum(p["amount"] for p in h))],
                              lambda e, n=name: show(n)))
        # like the original: both halves fill the window, side by side
        grid = table(["Customer", "Purchases", "Total spent"], rows, wide(page))
        right = box(ft.Column([detail], scroll=ft.ScrollMode.AUTO,
                              horizontal_alignment=ft.CrossAxisAlignment.STRETCH))
        right.expand = True
        if wide(page):
            left = ft.Container(grid, bgcolor=PANEL, expand=True)
            content.content = ft.Row([left, right], spacing=14,
                                     vertical_alignment=ft.CrossAxisAlignment.STRETCH)
        else:
            content.content = ft.Column([grid, right])

    def complaints():
        selected = {"id": None}
        results = ft.Container(expand=True)
        detail = text("")
        show = ft.Dropdown(label="Show", value="Open", width=160, on_select=lambda e: refresh(),
                           options=[ft.DropdownOption(key=v, text=v)
                                    for v in ("All", "Open", "Resolved")])

        def select(c):
            selected["id"] = c["id"]
            detail.value = (f"From: {c['username']}    {c['date']}    [{c['status']}]\n"
                            f"{c['type']}: {c['subject']}\n\n{c['message']}")
            refresh()

        def refresh():
            everything = gb.load_complaints()
            shown = [c for c in reversed(everything) if show.value in ("All", c["status"])]
            if selected["id"] not in [c["id"] for c in shown]:
                selected["id"] = None
                detail.value = ("Select a message to read it." if everything
                                else "No customer messages yet.")
            rows = [cells([c["id"], c["date"], c["username"], c["type"], c["subject"], c["status"]],
                          lambda e, c=c: select(c), GOOD if c["status"] == "Resolved" else WARN,
                          c["id"] == selected["id"]) for c in shown]
            results.content = table(["#", "Sent", "Customer", "About", "Subject", "Status"], rows, wide(page))
            page.update()

        def act(function, args, title, done):
            try:
                function(*args)
            except (GroceryError, gb.GroceryError) as ex:
                return warn(title, str(ex))
            set_status(done, GOOD)
            open_tab("Complaints")

        def chosen():
            if selected["id"] is None:
                set_status("Select a message first.", WARN)
            return selected["id"]

        def mark(status):
            cid = chosen()
            if cid is not None:
                act(gb.set_complaint_status, (cid, status), "Can't update",
                    f"Message #{cid} marked {status.lower()}.")

        def delete(e):
            cid = chosen()
            if cid is not None:
                ask("Delete message", f"Delete message #{cid} permanently?",
                    lambda: act(gb.delete_complaint, (cid,), "Can't delete",
                                f"Message #{cid} deleted."))

        content.content = ft.Column([
            ft.Row([button("Mark resolved", lambda e: mark("Resolved")),
                    button("Reopen", lambda e: mark("Open"), False),
                    button("Delete", delete, False), show], wrap=True), results, box(detail)])
        refresh()

    header = header_bar("Admin desk", "Manage stock and review sales", on_logout)
    screen = ft.Column([header, ft.Container(height=4, bgcolor="#f59e0b"), tab_bar(page, tab_row, on_menu), content],
                       spacing=4, expand=True)
    open_tab(tab)
    return screen
