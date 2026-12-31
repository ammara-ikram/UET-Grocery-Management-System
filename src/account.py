import flet as ft
import Grocery_backend as gb
from core import core, GroceryError, money
from menu import text, PANEL, LINE, INK, MUTED

GOOD, WARN = "#1f7a3f", "#b45309"

def account_screen(page, session, name, set_status, warn, button, table):
    detail = text("", 13)

    def box():
        return ft.Container(detail, bgcolor=PANEL, border=ft.Border.all(1, LINE), padding=12)

    def rows_of(values, action, color=INK):
        return ft.DataRow(cells=[ft.DataCell(ft.Text(v, color=color), on_tap=action) for v in values])

    def show(message):
        detail.value = message
        page.update()

    if name == "My purchases":
        records = list(reversed(core.user_history(session.username)))
        rows = [rows_of([p["date"], p["day"], p["time"], str(sum(i["qty"] for i in p["items"])),
                         money(p["amount"]), p["payment_method"]],
                        lambda e, p=p: show(core.format_purchase(p))) for p in records]
        detail.value = ("Select a purchase to see what was in it." if records else
                        "No purchases yet. After you check out, your receipts show up here.")
        detail.font_family = "monospace"
        return ft.Column([table(["Date", "Day", "Time", "Items", "Total", "Paid with"], rows), box()])

    if name == "Account":
        def field(label):
            return ft.TextField(label=label, password=True, width=300, bgcolor=PANEL)
        new, again = field("New password"), field("Type it again")

        def save(e):
            if new.value != again.value:
                return warn("Passwords differ", "The two passwords do not match.")
            try:
                core.change_password(session.username, new.value)
            except GroceryError as ex:
                return warn("Can't change password", str(ex))
            new.value = again.value = ""
            set_status("Password changed.", GOOD)

        return ft.Column([text("Change password", 15, bold=True),
                          text(f"Signed in as {session.username}", 12, MUTED),
                          new, again, button("Save password", save)], spacing=12,
                         scroll=ft.ScrollMode.AUTO)

    # Contact us
    kind = ft.Dropdown(label="What is this about?", value=gb.COMPLAINT_TYPES[0], width=300,
                       options=[ft.DropdownOption(key=v, text=v) for v in gb.COMPLAINT_TYPES])
    subject = ft.TextField(label="Subject", bgcolor=PANEL)
    message = ft.TextField(label="Message", multiline=True, min_lines=4, max_lines=6, bgcolor=PANEL)
    history = ft.Container(height=220)

    def refresh():
        mine = list(reversed(gb.complaints_for(session.username)))
        rows = [rows_of([c["date"], c["type"], c["subject"], c["status"]],
                        lambda e, c=c: show(f"{c['type']}  -  {c['status']}\n\n{c['message']}"),
                        GOOD if c["status"] == "Resolved" else WARN) for c in mine]
        history.content = table(["Sent", "About", "Subject", "Status"], rows)
        show("Select one of your messages to read it." if mine
             else "You haven't sent us anything yet.")

    def send(e):
        try:
            gb.add_complaint(session.username, kind.value, subject.value,
                             (message.value or "").strip())
        except (GroceryError, gb.GroceryError) as ex:
            return warn("Can't send yet", str(ex))
        subject.value = message.value = ""
        set_status("Thank you - your message has been sent to the store.", GOOD)
        refresh()

    refresh()
    return ft.Column([kind, subject, message, button("Send message", send),
                      text("Your earlier messages", 15, bold=True), history, box()],
                     scroll=ft.ScrollMode.AUTO, spacing=10)
