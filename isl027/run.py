from secrets import token_hex
import webbrowser
from threading import Timer
from app import create_app

# Expose the Flask app to a server importing this module. Direct execution also starts the local server.
app = create_app()

if __name__ == "__main__":
    # Invalidate previous login sessions on server restart.
    app.secret_key = token_hex(32)
    # Open the website automatically in the default browser.
    Timer(1, webbrowser.open, args=("http://127.0.0.1:5000/",)).start()
    app.run(port=5000, use_reloader=False)
