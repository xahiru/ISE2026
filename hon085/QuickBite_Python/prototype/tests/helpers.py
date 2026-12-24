"""Small helpers shared by the tests."""
import database


def fresh_db():
    """A brand-new database in memory, so every test starts from the same menu."""
    return database.setup(":memory:")


def item_id(db, name):
    return db.execute("SELECT id FROM menu_items WHERE name = ?", (name,)).fetchone()["id"]


def option_id(db, item_name, option_name):
    return db.execute(
        """SELECT o.id FROM options o JOIN option_groups g ON g.id = o.group_id
           JOIN menu_items m ON m.id = g.item_id WHERE m.name = ? AND o.name = ?""",
        (item_name, option_name)).fetchone()["id"]
