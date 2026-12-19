"""QuickBite mobile app (Python and Kivy).

Start the server first (python app.py in the prototype folder), then run:
    python main.py

main.py holds what all screens share: the cart, the header, the tabs at the bottom
and the function that asks the server a question without freezing the screen.
"""
import os
import sys
import threading

os.environ.setdefault("KIVY_NO_ARGS", "1")  # our own command line options, not Kivy's

from kivy.config import Config  # noqa: E402

Config.set("graphics", "width", "390")   # the size of a phone screen when run on a computer
Config.set("graphics", "height", "780")
Config.set("input", "mouse", "mouse,disable_multitouch")

from kivy.app import App  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.metrics import dp  # noqa: E402
from kivy.storage.jsonstore import JsonStore  # noqa: E402
from kivy.uix.boxlayout import BoxLayout  # noqa: E402
from kivy.uix.screenmanager import NoTransition, ScreenManager  # noqa: E402

import screens  # noqa: E402
from api_client import ApiClient, ApiError  # noqa: E402
from widgets import COUNTER, INK, KETCHUP, MUSTARD, PAPER, AppButton, Row, Text, paint  # noqa: E402


class QuickBiteApp(App):
    title = "QuickBite"

    def __init__(self, server=None, data_file=None, **kwargs):
        super().__init__(**kwargs)
        self.server, self.data_file = server, data_file
        self.menu, self.cart, self.my_orders, self.busy = None, [], {}, False

    def build(self):
        Window.softinput_mode = "below_target"  # on a phone, keep the text box above the keyboard
        self.store = JsonStore(self.data_file or os.path.join(self.user_data_dir, "quickbite.json"))
        saved = self.store.get("app") if self.store.exists("app") else {}
        self.my_orders = saved.get("orders", {})
        self.api = ApiClient(self.server or saved.get("server", "http://127.0.0.1:5000"))

        header = Row(height=56, padding=(dp(16), dp(8)))
        paint(header, MUSTARD)
        header.add_widget(Text("Quick[color=c8231b]Bite[/color]", size=24, bold=True, markup=True,
                               pos_hint={"center_y": 0.5}))
        self.message = Text("", size=14, colour=PAPER, padding=(dp(14), dp(10)))
        self.message_colour = paint(self.message, INK)
        self.pages = ScreenManager(transition=NoTransition())
        for page in (screens.ConnectPage("connect"), screens.MenuPage("menu"), screens.ItemPage("item"),
                     screens.CartPage("cart"), screens.PayPage("pay"), screens.WalletPage("wallet"),
                     screens.FindPage("find"), screens.TrackPage("track")):
            self.pages.add_widget(page)
        self.tabs = Row(height=60, gap=8, padding=dp(6))
        paint(self.tabs, PAPER)
        self.layout = BoxLayout(orientation="vertical")
        paint(self.layout, COUNTER)
        for part in (header, self.pages, self.tabs):
            self.layout.add_widget(part)
        self.refresh_tabs()
        return self.layout

    def on_start(self):
        self.load_menu()

    # ---------- moving between screens ----------

    def open(self, name, **details):
        self.hide_message()
        self.pages.current = name
        self.pages.current_screen.show(**details)
        self.refresh_tabs()

    def refresh_tabs(self):
        """Rebuild the three tabs, so the number in the cart is always right."""
        self.tabs.clear_widgets()
        in_cart = sum(line["quantity"] for line in self.cart)
        belongs_to = {"item": "menu", "pay": "cart", "wallet": "cart", "track": "find"}
        current = belongs_to.get(self.pages.current, self.pages.current)
        for name, title in (("menu", "Menu"), ("cart", f"Cart ({in_cart})"), ("find", "Track")):
            self.tabs.add_widget(AppButton(title, lambda n=name: self.open_tab(n), ghost=name != current, height=48))

    def open_tab(self, name):
        if self.busy:
            return
        if name == "menu" or self.menu is None:
            self.load_menu()  # ask again every time, because an item may have sold out
        else:
            self.open(name)

    # ---------- messages ----------

    def notify(self, words, problem=False):
        """Show a message under the header for five seconds."""
        self.hide_message()
        self.message.text = words
        self.message_colour(KETCHUP if problem else INK)
        self.layout.add_widget(self.message, index=2)
        self.hide_timer = Clock.schedule_once(lambda _dt: self.hide_message(), 5)

    def hide_message(self):
        if self.message.parent:
            self.hide_timer.cancel()
            self.layout.remove_widget(self.message)

    # ---------- talking to the server ----------

    def ask(self, question, on_answer, on_problem=None):
        """Run question() in the background, then give its answer to on_answer().

        The screen keeps working while we wait. A second tap during that time is
        ignored, so one order can never be sent twice by accident.
        """
        if self.busy:
            return
        self.busy = True

        def background():
            try:
                result, problem = question(), None
            except ApiError as error:
                result, problem = None, error.message
            Clock.schedule_once(lambda _dt: finish(result, problem))

        def finish(result, problem):
            self.busy = False
            if problem is None:
                on_answer(result)
            elif on_problem:
                on_problem(problem)
            else:
                self.notify(problem, problem=True)
        threading.Thread(target=background, daemon=True).start()

    def load_menu(self):
        def loaded(menu):
            self.menu = menu
            self.open("menu")
        self.ask(self.api.menu, loaded, lambda _problem: self.open("connect"))

    def pay(self, order, method, details):
        """Send one payment attempt and open the screen that fits the result."""
        number, phone = order["order_no"], self.my_orders[order["order_no"]]

        def answered(both):
            result, latest = both
            if latest["status"] == "PENDING_PAYMENT":
                left = result["attempts_left"]
                self.open("pay", order=latest)
                self.notify(f"{result['reason']} You have {left} more {'try' if left == 1 else 'tries'}.", problem=True)
                return
            self.open("track", order=latest)
            if not result["approved"]:
                self.notify("Payment failed three times, so the order was cancelled.", problem=True)
            elif result["paid"]:
                self.notify(f"Payment approved: {result['label']}.")
            else:
                self.notify("The kitchen has your order. Please pay in cash when you receive it.")
        self.ask(lambda: (self.api.pay(number, phone, method, **details), self.api.track(number, phone)), answered)

    # ---------- saved on the phone ----------

    def remember_order(self, order_no, phone):
        self.my_orders[order_no] = phone
        self.save()

    def set_server(self, address):
        self.api = ApiClient(address if "://" in address else "http://" + address)
        self.save()

    def save(self):
        self.store.put("app", orders=self.my_orders, server=self.api.server)


if __name__ == "__main__":
    # The server address can also be given here: python main.py http://192.168.1.20:5000
    QuickBiteApp(server=sys.argv[1] if len(sys.argv) > 1 else None).run()
