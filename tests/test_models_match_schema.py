"""Checks that every Flask model matches the table created by the SQL schema script."""

import pytest
from sqlalchemy import CheckConstraint, UniqueConstraint, inspect

from app.extensions import db

MODEL_TABLES = sorted(db.metadata.tables)


def test_every_table_has_a_model(app):
    with app.app_context():
        assert set(inspect(db.engine).get_table_names()) == set(db.metadata.tables)


@pytest.mark.parametrize("table_name", MODEL_TABLES)
def test_model_matches_table(app, table_name):
    model_table = db.metadata.tables[table_name]
    with app.app_context():
        inspector = inspect(db.engine)

        # Same column names, and the same required (NOT NULL) columns
        db_columns = {column["name"]: column for column in inspector.get_columns(table_name)}
        assert set(db_columns) == {column.name for column in model_table.columns}
        for column in model_table.columns:
            assert db_columns[column.name]["nullable"] == column.nullable, column.name

        # Same primary key
        assert inspector.get_pk_constraint(table_name)["constrained_columns"] == [
            column.name for column in model_table.primary_key.columns
        ]

        # Same foreign keys
        db_foreign_keys = {
            (
                tuple(fk["constrained_columns"]),
                fk["referred_table"],
                tuple(fk["referred_columns"]),
            )
            for fk in inspector.get_foreign_keys(table_name)
        }
        model_foreign_keys = {
            (
                tuple(element.parent.name for element in constraint.elements),
                constraint.referred_table.name,
                tuple(element.column.name for element in constraint.elements),
            )
            for constraint in model_table.foreign_key_constraints
        }
        assert db_foreign_keys == model_foreign_keys

        # Same unique columns
        db_unique = {
            tuple(constraint["column_names"])
            for constraint in inspector.get_unique_constraints(table_name)
        }
        model_unique = {
            tuple(column.name for column in constraint.columns)
            for constraint in model_table.constraints
            if isinstance(constraint, UniqueConstraint)
        }
        assert db_unique == model_unique

        # Same CHECK constraints
        db_checks = {constraint["name"] for constraint in inspector.get_check_constraints(table_name)}
        model_checks = {
            constraint.name
            for constraint in model_table.constraints
            if isinstance(constraint, CheckConstraint)
        }
        assert db_checks == model_checks
