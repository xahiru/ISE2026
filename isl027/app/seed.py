import click
from flask.cli import with_appcontext
from . import db
from .inventory import Equipment, Laboratory
from .users import User

SAMPLES = {
    "Electronics": ["Oscilloscope", "Multimeter", "Power supply", "Signal generator", "Logic analyzer"],
    "Physics": ["Optical bench", "Photogate", "Force sensor", "Air track", "Spectrometer"],
    "Materials": ["Microscope", "Balance", "Caliper", "Hardness tester", "Drying oven"],
}


@click.command("init-db")
@with_appcontext
def init_db():
    db.create_all()
    if not User.query.filter_by(role="Admin", is_active=True).first():
        email = click.prompt("Administrator email").strip().lower()
        password = click.prompt("Administrator password", hide_input=True, confirmation_prompt=True)
        if not 8 <= len(password) <= 128 or "@" not in email or not 3 <= len(email) <= 160:
            raise click.ClickException("Enter a valid email and an 8 to 128 character password.")
        user = User(name="Administrator", email=email, university_id="ADMIN", role="Admin")
        user.set_password(password)
        db.session.add(user)
    # An empty laboratory table triggers creation of the sample rooms and their equipment.
    if not Laboratory.query.first():
        for room, (name, names) in enumerate(SAMPLES.items(), start=101):
            lab = Laboratory(name=name, location=f"Room {room}")
            db.session.add(lab)
            for label in names:
                db.session.add(Equipment(name=label, category=name, lab=lab, description=f"{label} for teaching."))
    db.session.commit()
    click.echo("Database initialized.")
