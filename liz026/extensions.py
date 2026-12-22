
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

# Database configuration
db = SQLAlchemy()

# User authentication configuration
login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.login_message_category = "info"
