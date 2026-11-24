from flask import Flask

from config import config_by_name
from app.extensions import csrf, db, login_manager


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app import models  # noqa: F401  (registers every model)
    from app.routes import register_blueprints
    from app.utils.cli import register_commands
    from app.utils.errors import register_error_handlers
    from app.utils.templating import register_template_helpers

    register_blueprints(app)
    register_error_handlers(app)
    register_commands(app)
    register_template_helpers(app)
    return app
