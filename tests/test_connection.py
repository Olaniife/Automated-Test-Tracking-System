from sqlalchemy import text


def test_connects_to_mysql(session):
    version = session.execute(text("SELECT VERSION()")).scalar()
    assert version.split(".")[0] in {"8", "9"}


def test_uses_the_test_database(session):
    database = session.execute(text("SELECT DATABASE()")).scalar()
    assert database.endswith("_test")


def test_db_check_command(app):
    result = app.test_cli_runner().invoke(args=["db-check"])
    assert result.exit_code == 0, result.output
    assert "Connected to MySQL" in result.output
    assert "(11 tables)" in result.output


def test_home_page_sends_signed_out_visitors_to_sign_in(app):
    response = app.test_client().get("/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
