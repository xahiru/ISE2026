from . import db


# A laboratory supplies the pickup location shared by its equipment.
class Laboratory(db.Model):
    __tablename__ = "laboratories"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    location = db.Column(db.String(100), nullable=False)


class Equipment(db.Model):
    __tablename__ = "equipment"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(60), nullable=False)
    description = db.Column(db.String(240), nullable=False)
    status = db.Column(db.String(20), default="Available")
    # Every item belongs to one laboratory. The relationship gives templates access to its name and location.
    lab_id = db.Column(db.ForeignKey("laboratories.id"), nullable=False)
    lab = db.relationship(Laboratory)


# Each report tracks one issue with an item and identifies the user to notify on resolution.
class Maintenance(db.Model):
    __tablename__ = "maintenance"
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(240), nullable=False)
    status = db.Column(db.String(20), default="Open")
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    resolved_at = db.Column(db.DateTime)
    equipment_id = db.Column(db.ForeignKey("equipment.id"), nullable=False)
    reporter_id = db.Column(db.ForeignKey("users.id"), nullable=False)
    item = db.relationship(Equipment)
