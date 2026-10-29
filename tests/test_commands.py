import uuid

from app.extensions import db
from app.models import User


def test_create_admin_command(app):
    username = f"admin-{uuid.uuid4().hex[:8]}"
    arguments = [
        "create-admin",
        "--username", username,
        "--email", f"{username}@example.com",
        "--first-name", "Ada",
        "--last-name", "Admin",
        "--password", "sample-admin-password",
    ]
    runner = app.test_cli_runner()

    result = runner.invoke(args=arguments)
    assert result.exit_code == 0, result.output
    assert f"Administrator account '{username}' created." in result.output

    with app.app_context():
        user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one()
        assert user.role.role_name == "Administrator"
        assert user.check_password("sample-admin-password")
        db.session.remove()

    repeat = runner.invoke(args=arguments)
    assert repeat.exit_code != 0
    assert "already in use" in repeat.output
