"""The screens of the mobile app, in the order a customer sees them.

Every screen has a show() function that builds its content each time it is opened.
Screens never decide prices or rules. They ask the server through app.ask().
"""
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from widgets import (ALIPAY, COUNTER, INK, INK_SOFT, KETCHUP, LINE, MUSTARD, PAPER, PICKLE, PICKLE_PALE, WECHAT,
                     AppButton, Choice, Field, Panel, Row, Stack, Stepper, Tappable, Text, icon_path, one_line, paint,
                     price_row, yuan)


class Page(Screen):
    """A screen with scrolling content. Every screen below is a Page."""

    def __init__(self, name):
        super().__init__(name=name)
        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.body = Stack(gap=12, pad=14)
        self.scroll.add_widget(self.body)
        self.add_widget(self.scroll)

    @property
    def app(self):
        return App.get_running_app()

    def start(self, *widgets):
        """Empty the page and fill it with these widgets."""
        self.body.clear_widgets()
        self.scroll.scroll_y = 1
        for widget in widgets:
            self.body.add_widget(widget)


def bill_panel(title, order):
    """The order lines, delivery fee, discount and total. Used on the payment and tracking screens."""
    bill = Panel(gap=2)
    bill.add_widget(Text(title, size=17, bold=True))
    for line in order["lines"]:
        bill.add_widget(price_row(f"{line['quantity']} × {line['name']}", yuan(line["line_total"])))
    if order["delivery_fee"]:
        bill.add_widget(price_row("Delivery", yuan(order["delivery_fee"])))
    if order["discount"]:
        bill.add_widget(price_row("Discount", "-" + yuan(order["discount"])))
    bill.add_widget(price_row("Total", yuan(order["total"]), bold=True))
    return bill


class ConnectPage(Page):
    """Shown only when the server cannot be reached. On a real phone its address is typed here."""

    def show(self):
        self.address = Field("Server address", self.app.api.server, "http://192.168.1.20:5000")
        panel = Panel()
        panel.add_widget(self.address)
        self.start(Text("No connection yet", size=24, bold=True),
                   Text("The app could not reach the QuickBite server. Start it with python app.py, "
                        "check the address below and try again.", colour=INK_SOFT),
                   panel, AppButton("Connect", self.connect))

    def connect(self):
        self.app.set_server(self.address.value)
        self.app.load_menu()


# ---------- UC-01 Place order ----------

class MenuPage(Page):
    """All menu items, one category after another."""

    def show(self):
        banner = Stack(gap=4, pad=16)
        paint(banner, KETCHUP, radius=14)
        banner.add_widget(Text("Hot, crispy and ready when you are.", size=22, colour=PAPER, bold=True))
        banner.add_widget(Text("Order ahead for pickup or delivery.", size=14, colour=PAPER))
        chips = GridLayout(cols=3, spacing=dp(8), size_hint_y=None, height=dp(80))
        self.start(banner, chips)
        for category in self.app.menu["categories"]:
            title = Text(category["name"], size=19, bold=True)
            chips.add_widget(AppButton(category["name"], lambda t=title: self.jump_to(t), ghost=True, height=36, size=13))
            self.body.add_widget(title)
            for item in category["items"]:
                self.body.add_widget(self.item_card(item))

    def jump_to(self, title):
        """Scroll until this category title is at the top of the screen."""
        hidden = self.body.height - self.scroll.height
        self.scroll.scroll_y = max(0, min(1, (title.top + dp(10) - self.scroll.height) / hidden))

    def item_card(self, item):
        available = bool(item["is_available"])
        card = Tappable(lambda: available and self.app.open("item", item=item), spacing=dp(12), padding=dp(12),
                        size_hint_y=None, height=dp(106), opacity=1 if available else 0.5)
        paint(card, PAPER, radius=14, border=LINE)
        card.add_widget(Image(source=icon_path(item["icon"]), size_hint_x=None, width=dp(58)))
        words = Stack(gap=2, pos_hint={"center_y": 0.5})
        words.add_widget(Text(item["name"], size=15, bold=True))
        words.add_widget(Text(item["description"], size=12, colour=INK_SOFT))
        words.add_widget(Text(yuan(item["price"]) if available else "Sold out", size=15, bold=True,
                              colour=KETCHUP if available else INK_SOFT))
        card.add_widget(words)
        return card


class ItemPage(Page):
    """One item with its option groups."""

    def show(self, item):
        self.item, self.quantity, self.choices = item, 1, []
        self.add_button = AppButton("", self.add_to_cart)
        head = Row(height=92)
        head.add_widget(Image(source=icon_path(item["icon"]), size_hint_x=None, width=dp(80)))
        words = Stack(gap=2, pos_hint={"center_y": 0.5})
        words.add_widget(Text(item["name"], size=19, bold=True))
        words.add_widget(Text(item["description"], size=13, colour=INK_SOFT))
        head.add_widget(words)
        self.start(head)
        for group in item["groups"]:
            self.body.add_widget(self.option_group(group))
        row = Row(height=44)
        row.add_widget(one_line("Quantity", 15, INK, bold=True))
        row.add_widget(Stepper(1, self.app.menu["max_quantity"], self.set_quantity))
        self.body.add_widget(row)
        self.body.add_widget(self.add_button)
        self.update_price()

    def option_group(self, group):
        """Radio buttons when exactly one answer is needed, otherwise tick boxes."""
        pick_one = group["min_select"] == 1 and group["max_select"] == 1
        panel = Panel()
        panel.add_widget(Text(group["name"], bold=True))
        panel.add_widget(Text("Choose one" if pick_one else f"Optional, up to {group['max_select']}", size=12,
                              colour=INK_SOFT))
        for number, option in enumerate(group["options"]):
            price = "+" + yuan(option["extra_price"]) if option["extra_price"] else ""
            choice = Choice(option["name"], price=price, group=f"group{group['id']}" if pick_one else None,
                            chosen=pick_one and number == 0, on_change=self.update_price)
            choice.option = option
            self.choices.append(choice)
            panel.add_widget(choice)
        return panel

    def set_quantity(self, quantity):
        self.quantity = quantity
        self.update_price()

    def update_price(self):
        """Only a preview for the button. The server works out the real price."""
        extras = sum(choice.option["extra_price"] for choice in self.choices if choice.chosen)
        self.add_button.text = f"Add to cart  {yuan((self.item['price'] + extras) * self.quantity)}"

    def add_to_cart(self):
        line = {"item_id": self.item["id"], "quantity": self.quantity,
                "option_ids": [choice.option["id"] for choice in self.choices if choice.chosen]}

        def added(_bill):
            self.app.cart.append(line)
            self.app.open("menu")
            self.app.notify(f"Added {self.item['name']} to your cart.")
        # A pickup quote for this one line makes the server check the options before they go in the cart.
        self.app.ask(lambda: self.app.api.quote([line], "PICKUP"), added)


class CartPage(Page):
    """The cart, pickup or delivery, and the customer's details."""

    def __init__(self, name):
        super().__init__(name)
        self.form = {"name": "", "phone": "", "address": "", "note": "", "promo_code": ""}
        self.fulfilment = "PICKUP"

    def show(self):
        title = Text("Your cart", size=24, bold=True)
        if self.app.cart:
            self.start(title)
            self.app.ask(lambda: self.app.api.quote(self.app.cart, "PICKUP"), self.fill, self.cannot_price)
        else:
            self.start(title, Text("Your cart is empty. Pick something from the menu to get started.",
                                   colour=INK_SOFT), AppButton("See the menu", lambda: self.app.open("menu")))

    def cannot_price(self, message):
        """For example when an item sold out after it was added."""
        self.start(Text("Your cart", size=24, bold=True), Text(message),
                   AppButton("Empty the cart", self.empty_cart, ghost=True))

    def empty_cart(self):
        self.app.cart.clear()
        self.app.open("cart")

    def fill(self, bill):
        self.start(Text("Your cart", size=24, bold=True))
        for index, line in enumerate(bill["lines"]):
            self.body.add_widget(self.line_card(index, line))
        self.body.add_widget(price_row("Subtotal", yuan(bill["subtotal"]), bold=True))

        panel = Panel(gap=10)
        panel.add_widget(Text("How do you want it?", bold=True))
        rule = f"{yuan(self.app.menu['delivery_fee'])} fee, food from {yuan(self.app.menu['delivery_minimum'])}"
        self.pickup = Choice("Pickup", "Collect at the counter", group="fulfilment",
                             chosen=self.fulfilment == "PICKUP")
        self.delivery = Choice("Delivery", rule, group="fulfilment", chosen=self.fulfilment == "DELIVERY")
        self.fields = {
            "name": Field("Name", self.form["name"], "Your name"),
            "phone": Field("Mobile number", self.form["phone"], "13800138000", numbers=True),
            "address": Field("Delivery address (delivery only)", self.form["address"], "Building, street and room"),
            "note": Field("Note for the kitchen", self.form["note"]),
            "promo_code": Field("Promo code", self.form["promo_code"], "e.g. STUDENT10"),
        }
        for widget in (self.pickup, self.delivery, *self.fields.values()):
            panel.add_widget(widget)
        self.body.add_widget(panel)
        self.body.add_widget(AppButton("Place order and pay", self.place_order))

    def line_card(self, index, line):
        card = Panel()
        card.add_widget(price_row(line["name"], yuan(line["line_total"])))
        if line["options"]:
            card.add_widget(Text(", ".join(line["options"]), size=12, colour=INK_SOFT))
        row = Row(height=38)
        row.add_widget(Stepper(line["quantity"], self.app.menu["max_quantity"],
                               lambda quantity: self.change(index, quantity)))
        row.add_widget(Widget())
        row.add_widget(AppButton("Remove", lambda: self.change(index, 0), ghost=True, height=38, size=13,
                              size_hint_x=None, width=dp(86)))
        card.add_widget(row)
        return card

    def keep_form(self):
        """Remember what was typed, so it is still there when the page is built again."""
        self.form = {name: field.value for name, field in self.fields.items()}
        self.fulfilment = "DELIVERY" if self.delivery.chosen else "PICKUP"

    def change(self, index, quantity):
        """Set a new quantity for one cart line. 0 removes the line."""
        if self.app.busy:
            return
        self.keep_form()
        if quantity:
            self.app.cart[index]["quantity"] = quantity
        else:
            self.app.cart.pop(index)
        self.app.open("cart")

    def place_order(self):
        self.keep_form()
        details = {**self.form, "fulfilment": self.fulfilment}

        def placed(order):
            self.app.cart.clear()
            self.form.update(note="", promo_code="")  # the name, phone and address are kept for next time
            self.app.remember_order(order["order_no"], details["phone"])
            self.app.open("pay", order=order)
        self.app.ask(lambda: self.app.api.place_order(self.app.cart, details), placed)


# ---------- UC-02 Pay for order ----------

class PayPage(Page):
    """The bill and the four payment methods."""

    def show(self, order):
        self.order = order
        bill = bill_panel(f"Order {order['order_no']}", order)

        at = "to the rider" if order["fulfilment"] == "DELIVERY" else "at the counter"
        notes = {"WECHAT": "Confirm in WeChat", "ALIPAY": "Confirm in Alipay", "CARD": "Enter your card details",
                 "CASH": f"Pay {at} when you get your food"}
        self.card_space = Stack()  # the card fields appear here when "Credit card" is chosen
        self.card = {"card_number": Field("Card number", hint="4242 4242 4242 4242", numbers=True),
                     "expiry": Field("Expiry (MM/YY)", hint="12/28"),
                     "cvv": Field("Security code", hint="123", numbers=True, secret=True)}
        self.start(bill, Text("How would you like to pay?", size=18, bold=True))
        self.methods = {}
        for code in ("WECHAT", "ALIPAY", "CARD", "CASH"):
            self.methods[code] = Choice(self.app.menu["payment_methods"][code], notes[code],
                                        icon="pay_" + code.lower(), group="method", on_change=self.show_card_fields)
            self.body.add_widget(self.methods[code])
        self.body.add_widget(self.card_space)
        self.body.add_widget(AppButton(f"Continue with {yuan(order['total'])}", self.pay))
        self.body.add_widget(Text("This is a simulated payment. No money is taken.", size=12, colour=INK_SOFT,
                                  align="center"))

    def chosen_method(self):
        return next((code for code, choice in self.methods.items() if choice.chosen), None)

    def show_card_fields(self):
        self.card_space.clear_widgets()
        if self.chosen_method() == "CARD":
            panel = Panel(gap=10)
            for field in self.card.values():
                if field.parent:
                    field.parent.remove_widget(field)
                panel.add_widget(field)
            self.card_space.add_widget(panel)

    def pay(self):
        method = self.chosen_method()
        if method is None:
            self.app.notify("Choose how you would like to pay.")
        elif method in ("WECHAT", "ALIPAY"):
            self.app.open("wallet", order=self.order, method=method)
        else:
            details = {name: field.value for name, field in self.card.items()} if method == "CARD" else {}
            self.app.pay(self.order, method, details)


class WalletPage(Page):
    """Stands in for the WeChat or Alipay app, where the customer confirms or cancels."""

    def show(self, order, method):
        name = self.app.menu["payment_methods"][method]
        colour = WECHAT if method == "WECHAT" else ALIPAY
        banner = Stack(gap=8, pad=20)
        paint(banner, colour, radius=14)
        banner.add_widget(Text(name, size=20, colour=PAPER, align="center", bold=True))
        self.start(banner, Widget(size_hint_y=None, height=dp(10)),
                   Image(source=icon_path("pay_" + method.lower()), size_hint_y=None, height=dp(88)),
                   Text("Pay to QuickBite", colour=INK_SOFT, align="center"),
                   Text(yuan(order["total"]), size=38, align="center", bold=True),
                   Text(f"Order {order['order_no']}", colour=INK_SOFT, align="center"),
                   Widget(size_hint_y=None, height=dp(16)),
                   AppButton("Confirm payment", lambda: self.app.pay(order, method, {"confirmed": True}), colour=colour),
                   AppButton("Cancel", lambda: self.app.pay(order, method, {"confirmed": False}), ghost=True),
                   Text(f"This screen stands in for the real {name} app. No money is taken.", size=12,
                        colour=INK_SOFT, align="center"))


# ---------- UC-03 Track order ----------

class FindPage(Page):
    """Find an order again: from the list on this phone, or by number and phone number."""

    def show(self):
        self.order_no = Field("Order number", hint="QB-1A2B3C")
        self.phone = Field("Mobile number", hint="The number you ordered with", numbers=True)
        self.start(Text("Track an order", size=24, bold=True))
        if self.app.my_orders:
            panel = Panel()
            panel.add_widget(Text("Orders from this phone", bold=True))
            for order_no, phone in reversed(list(self.app.my_orders.items())[-5:]):
                panel.add_widget(AppButton(order_no, lambda n=order_no, p=phone: self.find(n, p), ghost=True, height=42))
            self.body.add_widget(panel)
        panel = Panel(gap=10)
        panel.add_widget(self.order_no)
        panel.add_widget(self.phone)
        panel.add_widget(AppButton("Find my order", lambda: self.find(self.order_no.value.upper(), self.phone.value)))
        self.body.add_widget(panel)

    def find(self, order_no, phone):
        # Only letters, digits and "-" may become part of the web address.
        if not (order_no.isascii() and order_no.replace("-", "").isalnum() and phone.isascii()):
            self.app.notify("Enter the order number from your receipt, for example QB-1A2B3C.", problem=True)
            return

        def found(order):
            self.app.remember_order(order_no, phone)
            self.app.open("track", order=order)
        self.app.ask(lambda: self.app.api.track(order_no, phone), found)


class TrackPage(Page):
    """The live status of one order. It asks the server again every 10 seconds."""

    def show(self, order):
        self.on_leave()
        self.fill(order)
        self.timer = Clock.schedule_interval(lambda _dt: self.refresh(), 10)

    def on_leave(self, *_):
        """Stop asking when the customer goes to another screen."""
        if getattr(self, "timer", None):
            self.timer.cancel()

    def refresh(self):
        if self.order["status"] in ("COMPLETED", "CANCELLED"):
            self.timer.cancel()  # nothing can change any more
            return
        number = self.order["order_no"]
        self.app.ask(lambda: self.app.api.track(number, self.app.my_orders[number]), self.updated,
                     lambda _message: None)  # no connection for a moment: simply try again next time

    def updated(self, order):
        if self.app.pages.current == "track" and order != self.order:
            self.fill(order)

    def fill(self, order):
        self.order = order
        finished = order["status"] in ("COMPLETED", "CANCELLED")
        head = Panel()
        head.add_widget(Text("Order", size=13, colour=INK_SOFT))
        head.add_widget(Text(order["order_no"], size=32, bold=True))
        tag = Text(order["status_label"], size=16, bold=True, align="center", padding=(dp(8), dp(6)),
                   colour=PAPER if finished else INK)
        paint(tag, {"COMPLETED": PICKLE, "CANCELLED": INK}.get(order["status"], MUSTARD), radius=8)
        head.add_widget(tag)
        if not finished and order["status"] != "PENDING_PAYMENT":
            head.add_widget(Text(f"Ready about {order['minutes']} minutes after the kitchen received it.",
                                 size=13, colour=INK_SOFT))
        self.start(head)
        if order["status"] == "PENDING_PAYMENT":
            self.body.add_widget(AppButton("Pay now", lambda: self.app.open("pay", order=order)))
        elif order["status"] != "CANCELLED":
            self.body.add_widget(self.steps(order))
        if order["payment_status"] == "DUE":
            due = Text(f"Please have {yuan(order['total'])} ready in cash.", bold=True, padding=(dp(12), dp(10)))
            paint(due, PICKLE_PALE, radius=10)
            self.body.add_widget(due)

        bill = bill_panel("What you ordered", order)
        method = order["payment_method"] or "not chosen yet"
        bill.add_widget(Text(f"Payment: {method}, {order['payment_status'].lower()}", size=13, colour=INK_SOFT))
        self.body.add_widget(bill)
        if order["can_cancel"]:
            self.body.add_widget(AppButton("Cancel order", self.cancel, ghost=True))

    def steps(self, order):
        """One row per step: green when done, red for the current step, grey when still to come."""
        reached = [step["status"] for step in order["steps"]].index(order["status"])
        panel = Panel(gap=6)
        for number, step in enumerate(order["steps"]):
            if number < reached:
                background, words = PICKLE_PALE, PICKLE
            elif number == reached:
                background, words = KETCHUP, PAPER
            else:
                background, words = COUNTER, INK_SOFT
            row = Text(step["label"], colour=words, bold=number <= reached, padding=(dp(14), dp(9)))
            paint(row, background, radius=8)
            panel.add_widget(row)
        return panel

    def cancel(self):
        number = self.order["order_no"]

        def cancelled(order):
            self.fill(order)
            self.app.notify("Your order was cancelled. Anything you paid has been refunded.")
        self.app.ask(lambda: self.app.api.cancel(number, self.app.my_orders[number]), cancelled)
