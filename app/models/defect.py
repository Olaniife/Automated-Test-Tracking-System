from app.extensions import db


class Defect(db.Model):
    __tablename__ = "defects"
    __table_args__ = (
        db.CheckConstraint(
            "severity IN ('Critical', 'Major', 'Minor', 'Trivial')",
            name="ck_defects_severity",
        ),
    )

    SEVERITIES = ("Critical", "Major", "Minor", "Trivial")

    defect_id = db.Column(db.Integer, primary_key=True)
    execution_id = db.Column(
        db.Integer, db.ForeignKey("test_executions.execution_id"), nullable=False
    )
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(20), nullable=False)
    priority_id = db.Column(db.Integer, db.ForeignKey("priorities.priority_id"), nullable=False)
    status_id = db.Column(db.Integer, db.ForeignKey("statuses.status_id"), nullable=False)
    reported_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    corrective_action = db.Column(db.Text)
    resolution_notes = db.Column(db.Text)
    reported_date = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    assigned_date = db.Column(db.DateTime)
    resolved_date = db.Column(db.DateTime)
    closed_date = db.Column(db.DateTime)

    execution = db.relationship("TestExecution", back_populates="defects")
    priority = db.relationship("Priority")
    status = db.relationship("Status")
    reporter = db.relationship(
        "User", back_populates="reported_defects", foreign_keys=[reported_by]
    )
    assignee = db.relationship(
        "User", back_populates="assigned_defects", foreign_keys=[assigned_to]
    )

    def __repr__(self):
        return f"<Defect {self.defect_id}: {self.title}>"
