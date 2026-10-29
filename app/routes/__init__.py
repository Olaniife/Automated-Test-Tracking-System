from app.routes.dashboard import bp as dashboard_bp


def register_blueprints(app):
    """Register the application's route groups.

    Only a placeholder dashboard exists in Sprint 3. The auth, users, environments,
    projects, test case, execution, and defect blueprints are added in Sprint 4 (issue #21).
    """
    app.register_blueprint(dashboard_bp)
