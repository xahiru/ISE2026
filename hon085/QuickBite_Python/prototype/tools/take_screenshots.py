"""Takes the website screenshots used in the report, by clicking through the real app.

Optional tool, not part of the app. It needs:  pip install playwright
and uses the Microsoft Edge browser that comes with Windows.
Run from the prototype folder:  python tools/take_screenshots.py
"""
import os
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from app import create_app  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "report", "screenshots")
URL = "http://127.0.0.1:5077"
GOOD = ("4242 4242 4242 4242", "12/28", "123")
BAD = ("4000 0000 0000 0002", "12/28", "123")


def start_server():
    db_file = os.path.join(tempfile.mkdtemp(), "screens.db")
    server = make_server("127.0.0.1", 5077, create_app(db_file), threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def shot(page, name, **options):
    page.screenshot(path=os.path.join(OUT, name + ".png"), **options)
    print("saved", name)


def choose(page, option):
    """Tick the option whose name is exactly this text."""
    page.locator("label.choice").filter(has=page.get_by_text(option, exact=True)).locator("input").check()


def add(page, item, *choices, quantity=1):
    page.goto(URL + "/")
    page.locator("article.card", has_text=item).get_by_role("link", name="Choose").click()
    for choice in choices:
        choose(page, choice)
    page.get_by_label("Quantity").fill(str(quantity))
    page.get_by_role("button", name="Add to cart").click()


def checkout(page, name, phone, delivery_address=None, promo=""):
    page.goto(URL + "/cart")
    if delivery_address:
        page.get_by_label("Delivery", exact=True).check()
        page.get_by_label("Delivery address").fill(delivery_address)
    page.get_by_label("Name").fill(name)
    page.get_by_label("Mobile number").fill(phone)
    page.get_by_label("Promo code").fill(promo)
    page.get_by_role("button", name="Place order and pay").click()


def choose_method(page, method):
    """method is the value of the radio button: WECHAT, ALIPAY, CARD or CASH."""
    page.locator(f"input[name=method][value={method}]").check()


def pay_by_card(page, card):
    choose_method(page, "CARD")
    page.get_by_label("Card number").fill(card[0])
    page.get_by_label("Expiry (MM/YY)").fill(card[1])
    page.get_by_label("Security code").fill(card[2])
    page.get_by_role("button", name="Continue with").click()


def pay(page, method):
    """WeChat Pay and Alipay need a second step, cash does not."""
    choose_method(page, method)
    page.get_by_role("button", name="Continue with").click()
    if method != "CASH":
        page.get_by_role("button", name="Confirm payment").click()


def order_no(page):
    return page.locator("h1.order-no").inner_text().strip()


def staff_move(staff, number, button):
    staff.goto(URL + "/staff")
    staff.locator("article.ticket", has_text=number).get_by_role("button", name=button).click()


def main():
    os.makedirs(OUT, exist_ok=True)
    server = start_server()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        size = {"width": 1366, "height": 860}
        page = browser.new_context(viewport=size).new_page()

        # Customer: browse, customise, cart, checkout
        page.goto(URL + "/")
        shot(page, "01-menu")
        page.locator("article.card", has_text="Firecracker Spicy Burger").get_by_role("link", name="Choose").click()
        choose(page, "Extra hot")
        choose(page, "Cheese slice")
        choose(page, "No mayo")
        page.get_by_label("Quantity").fill("2")
        shot(page, "02-customise-item")
        page.get_by_role("button", name="Add to cart").click()
        add(page, "Burger Combo", "Spicy burger", "Corn cob", "Lemon tea")
        add(page, "Egg Tart", "Box of 4")
        page.goto(URL + "/cart")
        shot(page, "03-cart")
        page.get_by_label("Delivery", exact=True).check()
        page.get_by_label("Delivery address").fill("Building 3, Room 402, Chenggong Campus")
        page.locator("section.panel", has_text="Checkout").screenshot(path=os.path.join(OUT, "04-delivery-mode.png"))
        page.get_by_label("Pickup", exact=True).check()
        page.get_by_label("Name").fill("Wang Fang")
        page.get_by_label("Mobile number").fill("12345")
        page.get_by_role("button", name="Place order and pay").click()
        shot(page, "05-checkout-validation")
        page.get_by_label("Mobile number").fill("13800138000")
        page.get_by_label("Note for the kitchen").fill("Extra napkins please")
        page.get_by_label("Promo code").fill("STUDENT10")
        shot(page, "06-checkout-filled")
        page.get_by_role("button", name="Place order and pay").click()
        shot(page, "07-payment")
        pay_by_card(page, BAD)
        shot(page, "08-payment-declined")
        choose_method(page, "CARD")
        shot(page, "07b-payment-card")
        choose_method(page, "WECHAT")
        page.get_by_role("button", name="Continue with").click()
        shot(page, "08b-wechat-pay")
        page.get_by_role("button", name="Confirm payment").click()
        first = order_no(page)
        shot(page, "09-tracking-received", full_page=True)

        # Two more customers so the board has something to show
        other = browser.new_context(viewport=size).new_page()
        add(other, "Family Bucket (8 pcs)", "Half spicy", "4 colas")
        checkout(other, "Li Na", "13912345678", delivery_address="Teaching Building 2, Room 210")
        pay(other, "CASH")
        second = order_no(other)
        shot(other, "09b-tracking-cash", full_page=True)
        add(other, "Popcorn Chicken", "Large", "Sweet chilli")
        add(other, "Cola", "Large", "Less ice")
        checkout(other, "Zhang Wei", "13698765432")
        choose_method(other, "ALIPAY")
        other.get_by_role("button", name="Continue with").click()
        shot(other, "08c-alipay")
        other.get_by_role("button", name="Confirm payment").click()
        third = order_no(other)
        add(other, "Egg Tart", "Box of 4")
        checkout(other, "Chen Jie", "13512349876")
        pay_by_card(other, GOOD)

        # Staff
        staff = browser.new_context(viewport=size).new_page()
        staff.goto(URL + "/staff/login")
        staff.get_by_label("Username").fill("staff")
        staff.get_by_label("Password").fill("wrong")
        staff.get_by_role("button", name="Sign in").click()
        shot(staff, "10-staff-login-error")
        staff.get_by_label("Username").fill("staff")
        staff.get_by_label("Password").fill("staff123")
        staff.get_by_role("button", name="Sign in").click()
        shot(staff, "11-staff-board-new")
        staff_move(staff, first, "Being prepared")
        staff_move(staff, second, "Being prepared")
        staff_move(staff, second, "Ready")
        staff.goto(URL + "/staff")
        shot(staff, "12-staff-board-progress")
        page.goto(URL + f"/track/{first}")
        shot(page, "13-tracking-preparing", full_page=True)
        staff_move(staff, first, "Ready")
        staff_move(staff, first, "Completed")
        page.goto(URL + f"/track/{first}")
        shot(page, "14-tracking-completed", full_page=True)
        staff_move(staff, second, "Out for delivery")
        staff_move(staff, second, "Cash received")
        staff_move(staff, third, "Cancel")

        # Manager
        staff.goto(URL + "/staff/login")
        staff.get_by_label("Username").fill("manager")
        staff.get_by_label("Password").fill("manager123")
        staff.get_by_role("button", name="Sign in").click()
        staff.goto(URL + "/staff/menu")
        staff.locator("tr", has_text="Chicken Wings").get_by_role("button").click()
        shot(staff, "15-manager-menu")
        staff.goto(URL + "/staff/sales")
        shot(staff, "16-manager-summary")
        staff.goto(URL + "/staff/orders")
        shot(staff, "17-all-orders")
        page.goto(URL + "/#cat-1")
        shot(page, "18-sold-out")

        lookup = browser.new_context(viewport=size).new_page()
        lookup.goto(URL + "/track")
        lookup.get_by_label("Order number").fill(first)
        lookup.get_by_label("Mobile number").fill("13900000000")
        lookup.get_by_role("button", name="Find my order").click()
        shot(lookup, "19-track-lookup-error")

        phone = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2).new_page()
        phone.goto(URL + "/")
        shot(phone, "20-mobile-menu")
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    main()
