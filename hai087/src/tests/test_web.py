"""End-to-end smoke test through the web interface."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app

class WebTests(unittest.TestCase):   # TC-36 .. TC-40
    def setUp(self):
        self.path = tempfile.mktemp(suffix=".db")
        self.app = create_app({"DATABASE": self.path, "TESTING": True})
        self.c = self.app.test_client()
    def tearDown(self):
        os.remove(self.path)
    def login(self, email, pw): return self.c.post("/login", data={"email": email, "password": pw}, follow_redirects=True)
    def test_requires_login(self):
        self.assertEqual(self.c.get("/stations").status_code, 302)
    def test_user_cannot_open_admin(self):
        self.login("user@demo.com", "User@123")
        self.assertEqual(self.c.get("/admin").status_code, 403)
    def test_admin_can_open_admin(self):
        self.login("admin@powerbank.local", "Admin@123")
        self.assertEqual(self.c.get("/admin").status_code, 200)
    def test_full_user_journey(self):
        self.login("user@demo.com", "User@123")
        self.assertIn(b"Library Station", self.c.get("/stations").data)
        self.assertIn(b"Power bank unlocked", self.c.post("/rent", data={"qr_code": "PB-0001"}, follow_redirects=True).data)
        self.assertIn(b"Return the power bank", self.c.get("/rental").data)
        r = self.c.post("/return", data={"rental_id": 1, "station_id": 1}, follow_redirects=True)
        self.assertIn(b"Confirm payment", r.data)
        self.assertIn(b"Receipt", self.c.post("/pay/1", data={}, follow_redirects=True).data)
        self.assertIn(b"completed", self.c.get("/history").data)
    def test_wrong_password(self):
        self.assertIn(b"Wrong email or password", self.login("user@demo.com", "bad").data)

if __name__ == "__main__":
    unittest.main()
