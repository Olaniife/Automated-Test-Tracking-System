from app.extensions import db


class Project(db.Model):
    __tablename__ = "projects"
    __table_args__ = (
        db.CheckConstraint(
            "end_date IS NULL OR end_date >= start_date", name="ck_projects_dates"
        ),
    )

    project_id = db.Column(db.Integer, primary_key=True)
    project_name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    status_id = db.Column(db.Integer, db.ForeignKey("statuses.status_id"), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    status = db.relationship("Status")
    creator = db.relationship("User", foreign_keys=[created_by])
    test_cases = db.relationship("TestCase", back_populates="project", passive_deletes="all")
    assignments = db.relationship(
        "ProjectAssignment",
        back_populates="project",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self):
        return f"<Project {self.project_name}>"


class ProjectAssignment(db.Model):
    __tablename__ = "project_assignments"

    project_id = db.Column(
        db.Integer,
        db.ForeignKey("projects.project_id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), primary_key=True)
    responsibility = db.Column(db.String(100))
    assigned_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    project = db.relationship("Project", back_populates="assignments")
    user = db.relationship("User", back_populates="assignments")

    def __repr__(self):
        return f"<ProjectAssignment project={self.project_id} user={self.user_id}>"
