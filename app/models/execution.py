from app.extensions import db


class TestExecution(db.Model):
    __tablename__ = "test_executions"
    __test__ = False  # stops pytest from mistaking this model for a test class

    execution_id = db.Column(db.Integer, primary_key=True)
    test_case_id = db.Column(
        db.Integer, db.ForeignKey("test_cases.test_case_id"), nullable=False
    )
    environment_id = db.Column(
        db.Integer, db.ForeignKey("test_environments.environment_id"), nullable=False
    )
    executed_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    execution_date = db.Column(db.DateTime, nullable=False)
    configuration_notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    test_case = db.relationship("TestCase", back_populates="executions")
    environment = db.relationship("TestEnvironment", back_populates="executions")
    tester = db.relationship("User", back_populates="executions")
    result = db.relationship(
        "TestResult", back_populates="execution", uselist=False, passive_deletes="all"
    )
    defects = db.relationship("Defect", back_populates="execution", passive_deletes="all")

    def __repr__(self):
        return f"<TestExecution {self.execution_id}>"


class TestResult(db.Model):
    __tablename__ = "test_results"
    __test__ = False

    result_id = db.Column(db.Integer, primary_key=True)
    execution_id = db.Column(
        db.Integer,
        db.ForeignKey("test_executions.execution_id"),
        nullable=False,
        unique=True,
    )
    status_id = db.Column(db.Integer, db.ForeignKey("statuses.status_id"), nullable=False)
    actual_result = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text)
    recorded_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    execution = db.relationship("TestExecution", back_populates="result")
    status = db.relationship("Status")

    def __repr__(self):
        return f"<TestResult execution={self.execution_id}>"
