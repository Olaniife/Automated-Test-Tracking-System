from app.extensions import db


class Priority(db.Model):
    __tablename__ = "priorities"

    priority_id = db.Column(db.Integer, primary_key=True)
    priority_name = db.Column(db.String(20), nullable=False, unique=True)
    sort_order = db.Column(db.SmallInteger, nullable=False)

    def __repr__(self):
        return f"<Priority {self.priority_name}>"


class Status(db.Model):
    __tablename__ = "statuses"
    __table_args__ = (
        db.UniqueConstraint("category", "status_name", name="uq_statuses_category_name"),
        db.CheckConstraint(
            "category IN ('PROJECT', 'TEST_CASE', 'RESULT', 'DEFECT')",
            name="ck_statuses_category",
        ),
    )

    # Values used in the category column
    PROJECT = "PROJECT"
    TEST_CASE = "TEST_CASE"
    RESULT = "RESULT"
    DEFECT = "DEFECT"

    status_id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(20), nullable=False)
    status_name = db.Column(db.String(30), nullable=False)

    @classmethod
    def lookup(cls, category, status_name):
        """Return the status with this category and name, for example ("RESULT", "Failed")."""
        return db.session.execute(
            db.select(cls).filter_by(category=category, status_name=status_name)
        ).scalar_one()

    def __repr__(self):
        return f"<Status {self.category}:{self.status_name}>"
