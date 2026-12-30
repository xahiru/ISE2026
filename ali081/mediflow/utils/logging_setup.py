"""Basic application logging (console, UTC timestamps, no request bodies)."""

import logging
import time


class UTCFormatter(logging.Formatter):
    converter = time.gmtime


def configure_logging(app):
    handler = logging.StreamHandler()
    handler.setFormatter(UTCFormatter("%(asctime)sZ %(levelname)s [%(name)s] %(message)s"))
    app.logger.handlers.clear()  # create_app may run many times (tests)
    app.logger.addHandler(handler)
    app.logger.setLevel(getattr(logging, app.config["LOG_LEVEL"]))
