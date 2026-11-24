from app.routes.auth import bp as auth_bp
from app.routes.dashboard import bp as dashboard_bp
from app.routes.defects import bp as defects_bp
from app.routes.environments import bp as environments_bp
from app.routes.executions import bp as executions_bp
from app.routes.projects import bp as projects_bp
from app.routes.reports import bp as reports_bp
from app.routes.search import bp as search_bp
from app.routes.test_cases import bp as test_cases_bp
from app.routes.users import bp as users_bp


def register_blueprints(app):
    """Register the application's route groups."""
    for blueprint in (
        auth_bp,
        dashboard_bp,
        users_bp,
        environments_bp,
        projects_bp,
        test_cases_bp,
        executions_bp,
        defects_bp,
        search_bp,
        reports_bp,
    ):
        app.register_blueprint(blueprint)
