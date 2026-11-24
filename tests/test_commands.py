import uuid

from app.extensions import db
from app.models import Defect, Project, User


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


def test_seed_sample_data_command(app):
    runner = app.test_cli_runner()
    result = runner.invoke(args=["seed-sample-data", "--password", "sample-demo-password"])
    assert result.exit_code == 0, result.output
    assert "sample.tester" in result.output

    with app.app_context():
        users = db.session.execute(
            db.select(User).where(User.username.like("sample.%"))
        ).scalars().all()
        assert {user.role.role_name for user in users} == {
            "Administrator",
            "Test Manager",
            "Tester",
            "Developer",
        }
        assert all(user.check_password("sample-demo-password") for user in users)
        project = db.session.execute(
            db.select(Project).filter_by(project_name="Sample: Student Portal")
        ).scalar_one()
        assert len(project.test_cases) == 3
        assert len(project.assignments) == 3
        defect = db.session.execute(
            db.select(Defect).filter_by(title="Wrong password is accepted")
        ).scalar_one()
        assert defect.status.status_name == "Assigned"
        assert defect.assignee.username == "sample.developer"
        db.session.remove()

    repeat = runner.invoke(args=["seed-sample-data", "--password", "sample-demo-password"])
    assert repeat.exit_code != 0
    assert "already been added" in repeat.output
