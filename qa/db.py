"""Direct MySQL access for the QA suites (reset, load scripts, run SQL)."""

import os
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parents[1]


def connect(database=None, autocommit=True):
    return pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "att_app"),
        password=os.getenv("DB_PASSWORD", "att-local-password"),
        database=database,
        autocommit=autocommit,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def statements(path):
    """Split an SQL script into statements, ignoring ';' and '--' inside string literals.

    Honors MySQL's `DELIMITER xx` lines so scripts with triggers and functions can be loaded.
    """
    text = Path(path).read_text(encoding="utf-8")
    result, current, quote, i, delimiter = [], [], None, 0, ";"
    while i < len(text):
        ch = text[i]
        if quote:
            current.append(ch)
            if ch == "\\":
                current.append(text[i + 1])
                i += 1
            elif ch == quote:
                if text[i + 1:i + 2] == quote:  # doubled quote inside a string
                    current.append(quote)
                    i += 1
                else:
                    quote = None
        elif ch in ("'", '"'):
            quote = ch
            current.append(ch)
        elif text.startswith("DELIMITER ", i) and (i == 0 or text[i - 1] == "\n"):
            end = text.find("\n", i)
            delimiter = text[i + len("DELIMITER "):end].strip()
            i = end + 1
            continue
        elif text.startswith("--", i):
            end = text.find("\n", i)
            if end == -1:
                break
            i = end
            continue
        elif text.startswith(delimiter, i):
            i += len(delimiter) - 1
            statement = "".join(current).strip()
            if statement:
                result.append(statement)
            current = []
        else:
            current.append(ch)
        i += 1
    tail = "".join(current).strip()
    if tail:
        result.append(tail)
    return result


def reset_database(with_sample_data=True, name="automated_test_tracking"):
    """Drop and rebuild the database from the schema script, then optionally load the sample data."""
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute(f"DROP DATABASE IF EXISTS `{name}`")
            for statement in statements(ROOT / "database" / "draft_schema.sql"):
                cur.execute(statement)
            if os.getenv("QA_APPLY_FIXES", "1") == "1":  # integrity triggers are part of the final schema (set 0 to skip)
                for statement in statements(ROOT / "database" / "proposed_integrity_fixes.sql"):
                    cur.execute(statement)
            if with_sample_data:
                for statement in statements(ROOT / "database" / "sample_data.sql"):
                    if statement.upper() in ("START TRANSACTION", "COMMIT"):
                        continue
                    cur.execute(statement)
    finally:
        conn.close()


def query(sql, args=None):
    conn = connect("automated_test_tracking")
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()
    finally:
        conn.close()


def scalar(sql, args=None):
    rows = query(sql, args)
    return next(iter(rows[0].values())) if rows else None


def execute(sql, args=None):
    """Run a statement; returns (ok, info). On failure info holds the MySQL error."""
    conn = connect("automated_test_tracking")
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return True, f"{cur.rowcount} row(s) affected"
    except pymysql.MySQLError as error:
        return False, f"MySQL error {error.args[0]}: {error.args[1]}"
    finally:
        conn.close()
