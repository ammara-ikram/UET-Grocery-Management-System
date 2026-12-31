import os, shutil
import flet as ft

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.getenv("FLET_APP_STORAGE_DATA")
if DATA:   # Android: the text files must live in the writable folder
    for n in ("users.txt", "complaints.txt", "inventory.txt"):
        if os.path.exists(os.path.join(HERE, n)) and not os.path.exists(os.path.join(DATA, n)):
            shutil.copy(os.path.join(HERE, n), DATA)
os.chdir(DATA or HERE)

from core import core, GroceryError
from menu import build_menu
from shop import customer_screen
from admin import admin_screen

BG, PANEL, HEADER, ACCENT = "#e8fbf2", "#ffffff", "#265f48", "#215838"
LINE, INK, MUTED, BAD, GOOD = "#d3dcd2", "#1c2b24", "#5f6f66", "#b91c1c", "#1f7a3f"

def main(page: ft.Page):
    page.title = "Grocery Management System"
    page.bgcolor, page.padding, page.spacing = BG, 0, 0
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)

    core.load_all()
    status = ft.Text("", size=13, color=MUTED, expand=True)
    source = ft.Text("Data: SQLite" if core.db_online else "Data: text files (SQLite not connected)",
                     size=12, color=MUTED)
    bar = ft.Container(ft.Row([status, source]), bgcolor="#e6ece5",
                       padding=ft.Padding.symmetric(horizontal=14, vertical=6))
    body = ft.Container(expand=True)

    def show_login():
        status.value = ""
        error = ft.Text("", color=BAD, size=13)

        def fail(message):
            error.value = message
            page.update()

        def opened(message, username=None):
            status.value, status.color = message, GOOD

            def show_menu():
                body.content = build_menu(page, username, open_screen, show_login)
                page.update()

            session = core.Session(username) if username else None

            def set_status(message, color):
                status.value, status.color = message, color
                page.update()

            def open_screen(name, **filters):
                if session:
                    body.content = customer_screen(page, session, name, show_menu, show_login,
                                                   set_status, **filters)
                else:
                    body.content = admin_screen(page, name, show_menu, show_login, set_status)
                page.update()

            show_menu()

        def field(label, hide=False):
            return ft.TextField(label=label, password=hide, bgcolor=PANEL,
                                border_color=LINE, color=INK)

        def button(text, action):
            return ft.Button(text, on_click=action, bgcolor=ACCENT, color="white",
                             style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=4)))

        l_user, l_pass = field("Username"), field("Password", True)
        r_user = field("Choose a username")
        r_pass = field("Choose a password", True)
        r_pass2 = field("Type the password again", True)
        a_pass = field("Admin password", True)

        def do_login(e):
            try:
                username = core.login_user(l_user.value, l_pass.value)
            except GroceryError as ex:
                l_pass.value = ""
                return fail(str(ex))
            opened(f"Welcome, {username}.", username)

        def do_register(e):
            if r_pass.value != r_pass2.value:
                return fail("The two passwords do not match.")
            try:
                username = core.register_user(r_user.value, r_pass.value)
            except GroceryError as ex:
                return fail(str(ex))
            opened(f"Welcome, {username}.", username)

        def do_admin(e):
            try:
                core.check_admin_password(a_pass.value)
            except GroceryError as ex:
                a_pass.value = ""
                return fail(str(ex))
            opened("Admin desk opened.")

        def go_to(target):
            async def handler(e):
                await target.focus()
            return handler

        l_user.on_submit = go_to(l_pass)
        l_pass.on_submit = do_login
        r_pass2.on_submit = do_register
        a_pass.on_submit = do_admin

        def tab(*controls):
            return ft.Container(ft.Column(list(controls), spacing=12,
                                horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                                padding=ft.Padding.symmetric(horizontal=10, vertical=14))

        tabs = ft.Tabs(length=3, on_change=lambda e: fail(""), content=ft.Column([
            ft.TabBar(tabs=[ft.Tab(label="Log in"), ft.Tab(label="Create account"),
                            ft.Tab(label="Admin")]),
            ft.TabBarView(height=280, controls=[
                tab(l_user, l_pass, button("Log in", do_login)),
                tab(r_user, r_pass, r_pass2, button("Create account", do_register)),
                tab(a_pass, button("Open admin desk", do_admin))])], tight=True))

        card = ft.Container(ft.Column([tabs, error], tight=True), width=380,
                            padding=ft.Padding.symmetric(horizontal=26, vertical=20),
                            border=ft.Border.all(1, LINE))
        band = ft.Container(ft.Row([
            ft.Image(src="logo.png", width=70, height=70),
            ft.Column([
                ft.Text("UET Grocery Store", size=24, weight=ft.FontWeight.BOLD, color="white"),
                ft.Text("Log in to shop, or open the admin desk.", size=13, color="#bcd6c6")],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER, expand=True)]),
            bgcolor=HEADER, height=110, padding=ft.Padding.symmetric(horizontal=24))
        body.content = ft.Column([
            band, ft.Container(height=4, bgcolor="#f59e0b"),
            ft.Column([card], expand=True, scroll=ft.ScrollMode.AUTO,
                      alignment=ft.MainAxisAlignment.CENTER,
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER)],
            spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        page.update()

    page.add(ft.SafeArea(ft.Column([body, bar], spacing=0), expand=True))
    show_login()

ft.run(main, assets_dir=os.path.join(HERE, "assets"))
