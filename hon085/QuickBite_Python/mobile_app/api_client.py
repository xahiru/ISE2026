"""Talks to the QuickBite server. This is the only file that knows web addresses.

Every function sends one request and returns the answer as normal Python data.
If something is wrong it raises ApiError with a message that can be shown to the customer.
Only Python's own urllib is used, so there is nothing extra to install.
"""
import json
import urllib.error
import urllib.request


class ApiError(Exception):
    """A problem, with a message written for the customer."""

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class ApiClient:
    def __init__(self, server="http://127.0.0.1:5000"):
        self.server = server.rstrip("/")

    def send(self, path, data=None, phone=None):
        """GET when there is no data, POST (as JSON) when there is."""
        headers = {"Content-Type": "application/json"}
        if phone:
            headers["X-Customer-Phone"] = phone
        body = None if data is None else json.dumps(data).encode("utf-8")
        try:
            request = urllib.request.Request(self.server + path, data=body, headers=headers)
            with urllib.request.urlopen(request, timeout=6) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as error:  # the server answered, but with a problem
            try:
                message = json.load(error)["error"]
            except (ValueError, KeyError, TypeError):
                message = "The server had a problem. Please try again."
            raise ApiError(message) from None
        except (OSError, ValueError):  # no answer at all, or an address that makes no sense
            raise ApiError(f"Cannot reach QuickBite at {self.server}.") from None

    def menu(self):
        return self.send("/api/menu")

    def quote(self, cart, fulfilment, promo_code=""):
        return self.send("/api/quote", {"cart": cart, "fulfilment": fulfilment, "promo_code": promo_code})

    def place_order(self, cart, details):
        return self.send("/api/orders", {"cart": cart, **details})

    def track(self, order_no, phone):
        return self.send(f"/api/orders/{order_no}", phone=phone)

    def pay(self, order_no, phone, method, **details):
        return self.send(f"/api/orders/{order_no}/pay", {"phone": phone, "method": method, **details})

    def cancel(self, order_no, phone):
        return self.send(f"/api/orders/{order_no}/cancel", {"phone": phone})
