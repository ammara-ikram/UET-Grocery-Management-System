import flet as ft
from core import core

BG, PANEL, LINE, INK, MUTED = "#e8fbf2", "#ffffff", "#d3dcd2", "#1c2b24", "#5f6f66"
CARD, GREEN_D, GREEN, BANNER, DRAWER = "#f4fbf7", "#1f6f3a", "#2fa04f", "#d9f2e1", "#0f3a28"
ACCENT, BOLD = "#215838", ft.FontWeight.BOLD
PICS = {"vegetables": "carrot.png", "fruits": "apple.png", "dairy": "milk_pack.png",
        "snacks": "chips.png", "grocery": "cooking_oil.png", "hygeine": "toothbrush.png",
        "bakery": "bread.png", "grains": "rice.png"}
LABELS = {"hygeine": "Hygiene"}
BANNER_PICTURES = ["tomato.png", "carrot.png", "broccoli.png", "orange.png", "strawberry.png"]

def text(value, size=13, color=INK, bold=False, **kw):
    return ft.Text(value, size=size, color=color, weight=BOLD if bold else None, **kw)

def circle(src, size):
    return ft.Container(ft.Image(src=src, fit=ft.BoxFit.COVER), width=size, height=size,
                        border_radius=size / 2, bgcolor=PANEL, clip_behavior=ft.ClipBehavior.HARD_EDGE)

def build_menu(page, username, open_screen, on_logout):
    wide = isinstance(page.width, (int, float)) and page.width >= 900
    square = ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10))
    admin = username is None
    if admin:
        heading = "Admin desk"
        options = [("Inventory", "Add, edit, restock or delete items"),
                   ("Reports", "Low stock, expired items and best sellers"),
                   ("Customers", "See each customer's purchase history"),
                   ("Complaints", "Read messages and issues sent by customers")]
    else:
        heading = f"Welcome, {username}!"
        options = [("Shop", "Browse items, search and add to your cart"),
                   ("Cart", "Review your cart, use a promo code, check out"),
                   ("My purchases", "Look back at your past receipts"),
                   ("Account", "Change your password"),
                   ("Contact us", "Send a complaint or a message")]

    def clickable(control, action):
        return ft.Container(control, on_click=lambda e: action(), ink=True)

    parts = [
        ft.Row([ft.Stack([ft.Icon(ft.Icons.SHOPPING_CART_OUTLINED, size=48, color=GREEN_D),
                          ft.Icon(ft.Icons.ECO, size=22, color=GREEN, left=16, top=4)]),
                text("UET", 44, GREEN_D, True)], alignment=ft.MainAxisAlignment.CENTER),
        text("G R O C E R Y    S T O R E", 13, GREEN, True, text_align=ft.TextAlign.CENTER),
        text("Store management" if admin else "Fresh food. Fair prices, every day.", 13, MUTED, text_align=ft.TextAlign.CENTER)]

    if not admin:
        search = ft.TextField(hint_text="Search fresh groceries...", expand=True, color=INK,
                              border=ft.InputBorder.NONE, dense=True)
        go = lambda e: open_screen("Shop", search=(search.value or "").strip())
        search.on_submit = go
        parts.append(ft.Container(
            ft.Row([search, ft.Button("Search", on_click=go, bgcolor=GREEN, color="white", style=square)]),
            bgcolor="white", border=ft.Border.all(1, LINE), border_radius=14,
            padding=ft.Padding.only(left=8, right=4, top=2, bottom=2)))

    banner = [text(heading, 22, GREEN_D, True),
              text("Manage stock and review sales" if admin else
                   "Stock checked daily. Promo codes at checkout.", 12, "#4b5d54")]
    if not admin:
        banner.append(ft.Button("Shop Now  \u2192", bgcolor=GREEN_D, color="white", style=square,
                                on_click=lambda e: open_screen("Shop")))
    parts.append(ft.Container(ft.Row([
        ft.Column(banner, tight=True),
        ft.Row([circle(f, 66 if wide else 60) for f in BANNER_PICTURES], spacing=-12, tight=True)],
        wrap=not wide, alignment=ft.MainAxisAlignment.SPACE_BETWEEN), bgcolor=BANNER, padding=16, border_radius=18))

    section = [text("Quick actions" if admin else "Shop by Category", 15, INK, True)]
    if not admin:
        section.append(clickable(text("See All  \u2192", 12, GREEN, True), lambda: open_screen("Shop")))
    parts.append(ft.Row(section, alignment=ft.MainAxisAlignment.SPACE_BETWEEN))

    if admin:
        tiles = [ft.Container(ft.Column([text(t, 15, INK, True), text(d, 12, MUTED)]),
                              width=160, height=130, padding=16, bgcolor=PANEL, ink=True,
                              border=ft.Border.all(1, LINE), border_radius=16,
                              on_click=lambda e, t=t: open_screen(t)) for t, d in options]
        facts = [(f"{len(core.inventory)} items listed", "In the inventory"),
                 (f"{len(core.low_stock_items())} low on stock", "Time to restock"),
                 (f"{len(core.expired_items())} expired", "Cannot be sold")]
    else:
        counts = {}
        for item in core.inventory.values():
            counts[item["category"]] = counts.get(item["category"], 0) + 1
        tiles = []
        for c in sorted(counts, key=lambda k: (-counts[k], k))[:8]:
            column = [circle(PICS[c], 62)] if c in PICS else []
            column += [text(LABELS.get(c, c.title()), 12, INK, True),
                       text(f"{counts[c]} items", 11, MUTED)]
            tiles.append(ft.Container(
                ft.Column(column, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2),
                width=88, ink=True, on_click=lambda e, c=c: open_screen("Shop", category=c)))
        facts = [("Always fresh", "Expiry dates tracked"), ("Promo codes", "Save at checkout"),
                 ("Digital receipts", "See every purchase")]
    parts.append(ft.Row(tiles, wrap=not wide, alignment=ft.MainAxisAlignment.SPACE_AROUND
                        if wide else ft.MainAxisAlignment.CENTER))
    parts.append(ft.Divider(color=LINE))
    parts.append(ft.Row([ft.Column([text(h, 12, INK, True), text(s, 11, MUTED)], expand=True,
                                   horizontal_alignment=ft.CrossAxisAlignment.CENTER)
                         for h, s in facts]))

    drawer = ft.Container(width=310, bgcolor=DRAWER, left=0, top=0, bottom=0, visible=False, padding=18)

    def toggle(e=None):
        drawer.visible = not drawer.visible
        page.update()

    rows = [ft.Row([text("MENU", 12, "#9fcdb5", True),
                    ft.IconButton(ft.Icons.CLOSE, icon_color="white", on_click=toggle)],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN)]
    for t, d in options:
        rows.append(ft.Container(ft.Column([text(t, 14, "white", True), text(d, 11, "#9fcdb5")], spacing=1),
                                 padding=12, ink=True, on_click=lambda e, t=t: open_screen(t)))
    drawer.content = ft.Column([
        ft.Column(rows, expand=True, scroll=ft.ScrollMode.AUTO),
        ft.Button("Log out", bgcolor="#b12429", color="white", width=274,
                  on_click=lambda e: on_logout())])

    burger = ft.IconButton(ft.Icons.MENU, icon_color="white", bgcolor=ACCENT, on_click=toggle,
                           width=42, height=42,
                           style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)))
    logo = circle("logo.png", 42)
    card = ft.Container(ft.Column(parts, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                  spacing=6, scroll=ft.ScrollMode.AUTO),
                        bgcolor=CARD, border_radius=30, padding=18)
    if wide:
        card.left = card.right = 84
        card.top = card.bottom = 10
        burger.left, burger.top = 14, 14
        logo.right, logo.top = 14, 14
        layers = [card, burger, logo]
    else:
        card.expand = True
        layers = [ft.Container(ft.Column([
            ft.Row([burger, logo], alignment=ft.MainAxisAlignment.SPACE_BETWEEN), card]),
            padding=16, left=0, right=0, top=0, bottom=0)]
    return ft.Stack([
        ft.Image(src="background.jpg", fit=ft.BoxFit.COVER, left=0, right=0, top=0, bottom=0),
        *layers, drawer], expand=True)
