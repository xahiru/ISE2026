"""Start the MediCare Hospital Management System development server.

Usage:
    python run.py
Then open http://127.0.0.1:5000 in a browser.
"""
import os
import sys

# Allow running from a checkout where Flask is vendored in ./vendor
HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(HERE, "vendor")
if os.path.isdir(VENDOR) and VENDOR not in sys.path:
    sys.path.insert(0, VENDOR)

from app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    print("=" * 58)
    print(" MediCare Hospital Management System")
    print(" Open http://127.0.0.1:5000  (Ctrl+C to stop)")
    print(" Demo logins: admin/admin123, reception1/recep123,")
    print("              dr.ali/doctor123, patient1/patient123")
    print("=" * 58)
    app.run(host="127.0.0.1", port=5000, debug=True)
