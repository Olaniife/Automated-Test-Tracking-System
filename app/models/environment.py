from app.extensions import db


class TestEnvironment(db.Model):
    __tablename__ = "test_environments"
    __test__ = False  # stops pytest from mistaking this model for a test class

    environment_id = db.Column(db.Integer, primary_key=True)
    environment_name = db.Column(db.String(100), nullable=False, unique=True)
    operating_system = db.Column(db.String(50), nullable=False)
    browser = db.Column(db.String(50))
    software_version = db.Column(db.String(50))
    configuration = db.Column(db.Text)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    executions = db.relationship(
        "TestExecution", back_populates="environment", passive_deletes="all"
    )

    def __repr__(self):
        return f"<TestEnvironment {self.environment_name}>"
