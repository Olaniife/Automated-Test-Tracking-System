from app.extensions import db


def register_error_handlers(app):
    """Plain-text error responses until the error page templates are added in Sprint 4."""

    @app.errorhandler(400)
    def bad_request(error):
        return "The request could not be processed. Please reload the form and try again.", 400

    @app.errorhandler(403)
    def forbidden(error):
        return "You do not have permission to open this page.", 403

    @app.errorhandler(404)
    def not_found(error):
        return "Page not found.", 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return "An unexpected error occurred.", 500
