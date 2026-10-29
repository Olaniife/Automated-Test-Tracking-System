from app.extensions import db


class TestCase(db.Model):
    __tablename__ = "test_cases"
    __test__ = False  # stops pytest from mistaking this model for a test class
    __table_args__ = (
        db.UniqueConstraint("project_id", "case_code", name="uq_test_cases_project_code"),
    )

    test_case_id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.project_id"), nullable=False)
    case_code = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    expected_result = db.Column(db.Text, nullable=False)
    priority_id = db.Column(db.Integer, db.ForeignKey("priorities.priority_id"), nullable=False)
    status_id = db.Column(db.Integer, db.ForeignKey("statuses.status_id"), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, onupdate=db.func.now())

    project = db.relationship("Project", back_populates="test_cases")
    priority = db.relationship("Priority")
    status = db.relationship("Status")
    creator = db.relationship("User", foreign_keys=[created_by])
    executions = db.relationship(
        "TestExecution",
        back_populates="test_case",
        order_by="TestExecution.execution_date",
        passive_deletes="all",
    )

    def __repr__(self):
        return f"<TestCase {self.case_code}>"
