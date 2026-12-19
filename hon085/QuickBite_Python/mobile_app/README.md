# QuickBite phone app

The customer's side of QuickBite as a phone app, written in Python with Kivy. It shows the menu, the options of each item, the cart, four payment methods and live order tracking.

The app has no rules or prices of its own. It sends requests to the QuickBite server in `prototype/` and shows the answers.

## Run it

Start the server first (`python app.py` in `prototype/`). Then:

```
pip install -r requirements.txt
python main.py
```

On a computer the app opens in a window the size of a phone. If the server runs on another computer, start it there with `python app.py --lan` and give its address to the app:

```
python main.py http://192.168.1.20:5000
```

It has been tested as a phone-size window on Windows. Packing it as an Android installation file (APK) is future work.

## What each file does

| File | Job |
|---|---|
| `main.py` | Starts the app. Holds the cart, the header, the tabs and the saved orders. |
| `screens.py` | One class for each screen: menu, item, cart and checkout, payment, tracking. |
| `widgets.py` | The colours, buttons, cards and text boxes used on every screen. |
| `api_client.py` | Talks to the server. The only file that knows web addresses. |
| `assets/` | Pictures of the food and the payment methods. |
| `tests/` | 6 tests (MT-01 to MT-06) that use a real test server. |
| `tools/` | Optional scripts that make the pictures and the screenshots for the report. |

## How a request works

```
button pressed -> main.ask() -> api_client -> server (api.py) -> answer -> screen is drawn again
```

`main.ask()` sends the request in a second thread, so the screen does not freeze while it waits.

## Tests

```
python -m unittest
```
