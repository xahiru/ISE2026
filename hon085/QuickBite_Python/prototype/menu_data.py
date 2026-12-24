"""Starting data for QuickBite: the menu and the two staff accounts.

Prices are in fen (1 yuan = 100 fen). Keeping money as whole numbers
means we never get rounding errors such as 0.1 + 0.2 = 0.30000000000000004.

Each option group says how many choices the customer must make:
  "min": 1, "max": 1  -> pick exactly one (shown as radio buttons)
  "min": 0, "max": 3  -> pick up to three, or none (shown as checkboxes)
Each option is (name, extra price in fen).
"""

MENU = [
    {"category": "Fried chicken", "items": [
        {"name": "Original Crispy Drumsticks (2 pcs)", "price": 1800,
         "description": "Two drumsticks, pressure-fried and lightly peppered.",
         "groups": [{"name": "Flavour", "min": 1, "max": 1,
                     "options": [("Original", 0), ("Hot & spicy", 0), ("Honey garlic", 100)]}]},
        {"name": "Popcorn Chicken", "price": 1500,
         "description": "Bite-sized chicken pieces with a dipping sauce.",
         "groups": [{"name": "Size", "min": 1, "max": 1, "options": [("Regular", 0), ("Large", 600)]},
                    {"name": "Dip", "min": 0, "max": 2,
                     "options": [("Ketchup", 0), ("Sweet chilli", 0), ("Garlic mayo", 100)]}]},
        {"name": "Chicken Wings (4 pcs)", "price": 2000,
         "description": "Crunchy wings, tossed or plain.",
         "groups": [{"name": "Flavour", "min": 1, "max": 1,
                     "options": [("Plain", 0), ("Hot & spicy", 0), ("Smoky BBQ", 100)]}]},
    ]},
    {"category": "Burgers", "items": [
        {"name": "Firecracker Spicy Burger", "price": 2100,
         "description": "Spicy fillet, lettuce and mayo in a toasted bun.",
         "groups": [{"name": "Spice level", "min": 1, "max": 1,
                     "options": [("Mild", 0), ("Medium", 0), ("Extra hot", 0)]},
                    {"name": "Extras", "min": 0, "max": 3,
                     "options": [("Cheese slice", 300), ("Bacon", 500), ("Extra fillet", 900)]},
                    {"name": "Remove", "min": 0, "max": 2, "options": [("No mayo", 0), ("No lettuce", 0)]}]},
        {"name": "Classic Fillet Burger", "price": 1900,
         "description": "Original fillet with tomato, lettuce and mayo.",
         "groups": [{"name": "Extras", "min": 0, "max": 3,
                     "options": [("Cheese slice", 300), ("Bacon", 500), ("Extra fillet", 900)]},
                    {"name": "Remove", "min": 0, "max": 2, "options": [("No mayo", 0), ("No tomato", 0)]}]},
        {"name": "Pepper Chicken Wrap", "price": 1700,
         "description": "Strips, salad and pepper sauce in a grilled tortilla.",
         "groups": [{"name": "Sauce", "min": 1, "max": 1,
                     "options": [("Pepper", 0), ("Peking duck sauce", 0)]}]},
    ]},
    {"category": "Combos", "items": [
        {"name": "Burger Combo", "price": 3500,
         "description": "Any burger, a side and a drink.",
         "groups": [{"name": "Burger", "min": 1, "max": 1,
                     "options": [("Spicy burger", 0), ("Classic fillet burger", 0)]},
                    {"name": "Side", "min": 1, "max": 1,
                     "options": [("Fries", 0), ("Coleslaw", 0), ("Corn cob", 200)]},
                    {"name": "Drink", "min": 1, "max": 1,
                     "options": [("Cola", 0), ("Lemon tea", 0), ("Orange juice", 300)]},
                    {"name": "Make it large", "min": 0, "max": 1, "options": [("Large side and drink", 500)]}]},
        {"name": "Family Bucket (8 pcs)", "price": 8900,
         "description": "Eight mixed pieces, two large fries and four drinks.",
         "groups": [{"name": "Chicken mix", "min": 1, "max": 1,
                     "options": [("All original", 0), ("Half spicy", 0), ("All spicy", 0)]},
                    {"name": "Drinks", "min": 1, "max": 1,
                     "options": [("4 colas", 0), ("2 colas + 2 lemon teas", 0)]}]},
    ]},
    {"category": "Sides", "items": [
        {"name": "Fries", "price": 900, "description": "Golden fries with sea salt.",
         "groups": [{"name": "Size", "min": 1, "max": 1, "options": [("Regular", 0), ("Large", 400)]}]},
        {"name": "Coleslaw", "price": 700, "description": "Creamy cabbage and carrot slaw.", "groups": []},
        {"name": "Corn on the Cob", "price": 800, "description": "Buttered sweet corn.", "groups": []},
    ]},
    {"category": "Drinks", "items": [
        {"name": "Cola", "price": 700, "description": "Chilled cola.",
         "groups": [{"name": "Size", "min": 1, "max": 1, "options": [("Medium", 0), ("Large", 300)]},
                    {"name": "Ice", "min": 1, "max": 1,
                     "options": [("Normal ice", 0), ("Less ice", 0), ("No ice", 0)]}]},
        {"name": "Iced Lemon Tea", "price": 900, "description": "Black tea with fresh lemon.",
         "groups": [{"name": "Sweetness", "min": 1, "max": 1,
                     "options": [("Normal", 0), ("Half sugar", 0), ("No sugar", 0)]}]},
        {"name": "Hot Coffee", "price": 1200, "description": "Freshly brewed americano.",
         "groups": [{"name": "Milk", "min": 0, "max": 1, "options": [("Add milk", 100)]}]},
    ]},
    {"category": "Desserts", "items": [
        {"name": "Egg Tart", "price": 800, "description": "Flaky pastry with warm custard.",
         "groups": [{"name": "Pack", "min": 1, "max": 1, "options": [("Single", 0), ("Box of 4", 2200)]}]},
        {"name": "Soft-serve Sundae", "price": 1000, "description": "Vanilla soft-serve.",
         "groups": [{"name": "Topping", "min": 1, "max": 1,
                     "options": [("Chocolate", 0), ("Strawberry", 0)]}]},
    ]},
]

# The picture shown for each item (a file in static/icons/).
ICONS = {
    "Original Crispy Drumsticks (2 pcs)": "drumstick", "Popcorn Chicken": "popcorn",
    "Chicken Wings (4 pcs)": "wing", "Firecracker Spicy Burger": "burger", "Classic Fillet Burger": "burger",
    "Pepper Chicken Wrap": "wrap", "Burger Combo": "combo", "Family Bucket (8 pcs)": "bucket",
    "Fries": "fries", "Coleslaw": "salad", "Corn on the Cob": "corn", "Cola": "drink",
    "Iced Lemon Tea": "drink", "Hot Coffee": "coffee", "Egg Tart": "tart", "Soft-serve Sundae": "icecream",
}

# Demo staff accounts. The passwords are only stored as hashes in the database.
STAFF = [
    {"username": "staff", "name": "Li Wei (kitchen)", "role": "STAFF", "password": "staff123"},
    {"username": "manager", "name": "Chen Jing (manager)", "role": "MANAGER", "password": "manager123"},
]
