"""Flask-SQLAlchemy models. Each class maps to one table in the MySQL schema.

The tables themselves are created by the SQL script in the database/ folder.
These classes only describe them; they never create or change tables.
"""

from app.models.defect import Defect
from app.models.environment import TestEnvironment
from app.models.execution import TestExecution, TestResult
from app.models.lookup import Priority, Status
from app.models.project import Project, ProjectAssignment
from app.models.test_case import TestCase
from app.models.user import Role, User

__all__ = [
    "Defect",
    "Priority",
    "Project",
    "ProjectAssignment",
    "Role",
    "Status",
    "TestCase",
    "TestEnvironment",
    "TestExecution",
    "TestResult",
    "User",
]
