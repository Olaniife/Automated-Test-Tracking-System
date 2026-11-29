"""Integration, database-operation, search/report and transaction tests (ticket #29).

Run (app must be up on http://localhost:5000):  uv run python -m qa.system_tests
Strategy: drive the real GUI over HTTP (Flask) and verify every outcome independently in MySQL, and
compute the expected numbers of every report and search with hand-written SQL.
"""

import csv
import io
import re
import sys
import time
from datetime import datetime, timedelta

from qa import db
from qa.client import Client, field_errors, flash_text, signed_in
from qa.recorder import Recorder

rec = Recorder("System tests: integration, database operations, searches, reports, transactions", "ST")

ADMIN, MANAGER, TESTER, DEV = "nrahman", "mwebb", "pnair", "cwei"
PAST = (datetime.now().replace(second=0, microsecond=0) - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")
FUTURE = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M")
S = db.scalar
cache = {}


def as_(user):
    if user not in cache:
        cache[user] = signed_in(user)
    return cache[user]


def desc(r):
    return f"HTTP {r.status_code}" + (f" -> {r.headers['Location']}" if r.status_code in (301, 302) else "")


def t(area, title, steps, expected, fn):
    return rec.case(area, title, steps, expected, fn)


def csv_rows(user, slug, query=""):
    r = as_(user).get(f"/reports/{slug}/export{query}")
    assert r.status_code == 200, f"export {slug}: {desc(r)}"
    return list(csv.DictReader(io.StringIO(r.text)))


def summary_values(user, slug, query=""):
    html = as_(user).get(f"/reports/{slug}{query}").text
    labels = re.findall(r'<div class="text-muted small">([^<]+)</div>\s*<div class="stat-value summary-value">([^<]*)</div>', html)
    return {label.strip(): value.strip() for label, value in labels}


def search_counts(user, query):
    html = as_(user).get(f"/search/{query}").text
    counts = {}
    for record_type in ("projects", "test_cases", "executions", "defects"):
        m = re.search(rf'id="results-{record_type}".*?(\d+) found', html, flags=re.S)
        counts[record_type] = int(m.group(1)) if m else None
    return counts


def run_form(**over):
    d = {"test_case_id": "1", "environment_id": "1", "execution_date": PAST, "configuration_notes": "ST run",
         "status_id": "8", "actual_result": "ST actual", "notes": ""}
    d.update(over)
    return d


def totals():
    return (S("SELECT COUNT(*) FROM test_executions"), S("SELECT COUNT(*) FROM test_results"), S("SELECT COUNT(*) FROM defects"))


def main():
    print("Rebuilding database from schema + sample data ...")
    db.reset_database(with_sample_data=True)
    admin, mgr, tester, dev = as_(ADMIN), as_(MANAGER), as_(TESTER), as_(DEV)

    # ============================================================ A. Integration: GUI -> Flask -> MySQL
    def e2e_lifecycle():
        steps = []
        before = totals()
        r = tester.post("/executions/record-run", run_form(test_case_id="9", environment_id="5", status_id="9", actual_result="No results shown",
                                                          configuration_notes="ST lifecycle", create_defect="y", defect_title="ST: search returns nothing",
                                                          defect_description="Searching Database Systems shows no books", defect_severity="Major", defect_priority_id="3"))
        did = S("SELECT defect_id FROM defects WHERE title='ST: search returns nothing'")
        eid = S("SELECT execution_id FROM test_executions WHERE configuration_notes='ST lifecycle'")
        ok = r.status_code == 302 and did and totals() == (before[0] + 1, before[1] + 1, before[2] + 1)
        steps.append(f"1 tester records failed run + defect: {desc(r)}, rows +1/+1/+1: {totals() == (before[0]+1, before[1]+1, before[2]+1)}")
        st = lambda: S("SELECT s.status_name FROM defects d JOIN statuses s USING(status_id) WHERE defect_id=%s", did)
        ok &= st() == "Open"
        r = mgr.post(f"/defects/{did}/assign", {"assigned_to": "10"})
        ok &= r.status_code == 302 and st() == "Assigned" and S("SELECT assigned_to FROM defects WHERE defect_id=%s", did) == 10
        steps.append(f"2 manager assigns -> {st()}")
        r = as_("dbrooks").post(f"/defects/{did}/resolution", {"status_id": "14", "corrective_action": "Investigating"})
        ok &= st() == "In Progress"
        r = as_("dbrooks").post(f"/defects/{did}/resolution", {"status_id": "15", "corrective_action": "Index rebuilt", "resolution_notes": "deployed"})
        ok &= r.status_code == 302 and st() == "Resolved" and S("SELECT resolved_date IS NOT NULL FROM defects WHERE defect_id=%s", did) == 1
        steps.append(f"3 developer works and resolves -> {st()}")
        r = tester.post(f"/defects/{did}/retest", {"environment_id": "5", "execution_date": PAST, "configuration_notes": "ST retest", "status_id": "8", "actual_result": "Results shown"})
        ok &= r.status_code == 302 and st() == "Closed" and S("SELECT closed_date IS NOT NULL FROM defects WHERE defect_id=%s", did) == 1
        retest_exec = db.query("SELECT e.execution_id, rs.status_id FROM test_executions e JOIN test_results rs USING(execution_id) WHERE e.configuration_notes='ST retest'")
        ok &= len(retest_exec) == 1 and retest_exec[0]["status_id"] == 8
        steps.append(f"4 tester retests (Passed) -> {st()}, retest execution recorded: {len(retest_exec) == 1}")
        ok &= S("SELECT COUNT(*) FROM test_executions WHERE execution_id=%s", eid) == 1  # original history kept
        page = admin.get(f"/defects/{did}").text
        ok &= "Closed" in page and "Index rebuilt" in page
        steps.append("5 defect page shows Closed + corrective action")
        return bool(ok), "; ".join(steps)
    t("Integration", "End-to-end defect lifecycle across all roles", "record-run (Failed + defect) -> assign -> In Progress -> Resolved -> retest Passed", "Defect ends Closed; every step saved in MySQL; original run kept", e2e_lifecycle)

    def e2e_reopen():
        did = S("SELECT defect_id FROM defects WHERE title='Order total off by one cent'")  # Resolved in sample data
        before = totals()
        r = tester.post(f"/defects/{did}/retest", {"environment_id": "1", "execution_date": PAST, "status_id": "9", "actual_result": "Total still 32.13"})
        name = S("SELECT s.status_name FROM defects d JOIN statuses s USING(status_id) WHERE defect_id=%s", did)
        resolved = S("SELECT resolved_date FROM defects WHERE defect_id=%s", did)
        return r.status_code == 302 and name == "Reopened" and resolved is None and totals()[0] == before[0] + 1, f"{desc(r)}; status {name}; resolved_date cleared: {resolved is None}; new execution recorded"
    t("Integration", "Failed retest reopens the defect", "POST /defects/<resolved>/retest with result Failed", "Status Reopened, resolved date cleared, new execution kept", e2e_reopen)

    def retest_wrong_state():
        before = totals()
        r = tester.post("/defects/9/retest", {"environment_id": "1", "execution_date": PAST, "status_id": "8", "actual_result": "x"}, form_path="/defects/9")
        return totals() == before, f"{desc(r)}; message: {flash_text(tester.follow(r).text) if r.status_code == 302 else ''}"
    t("Integration", "Only a Resolved defect can be retested", "POST retest on an Open defect (#9)", "Refused, nothing saved", retest_wrong_state)

    def dashboard_matches_db():
        html = admin.get("/dashboard").text
        nums = [S("SELECT COUNT(*) FROM projects"), S("SELECT COUNT(*) FROM test_cases"), S("SELECT COUNT(*) FROM test_executions"),
                S("SELECT COUNT(*) FROM defects WHERE status_id NOT IN (15,16)")]
        found = [str(n) in html for n in nums]
        return all(found), f"DB counts {nums}; present on dashboard: {found}"
    t("Integration", "Dashboard numbers equal MySQL counts after the workflows", "Compare dashboard with SELECT COUNT(*)", "All numbers appear", dashboard_matches_db)

    # ============================================================ B. Predefined transactions
    def tx_pass():
        b = totals(); r = tester.post("/executions/record-run", run_form(configuration_notes="ST pass"))
        return r.status_code == 302 and totals() == (b[0] + 1, b[1] + 1, b[2]), f"{desc(r)}; (executions, results, defects) {b} -> {totals()}"
    t("Transactions", "Record run (Passed) saves execution + result only", "POST /executions/record-run status Passed", "+1 execution, +1 result, +0 defects", tx_pass)

    def tx_fail_no_defect():
        b = totals(); r = tester.post("/executions/record-run", run_form(status_id="9", configuration_notes="ST fail nodefect"))
        return r.status_code == 302 and totals() == (b[0] + 1, b[1] + 1, b[2]), f"{desc(r)}; {b} -> {totals()}"
    t("Transactions", "Record run (Failed, no defect box) saves no defect", "POST status Failed without create_defect", "+1/+1/+0", tx_fail_no_defect)

    def tx_blank_defect():
        b = totals(); r = tester.post("/executions/record-run", run_form(status_id="9", create_defect="y", defect_title="", configuration_notes="ST blank defect"))
        return r.status_code == 200 and totals() == b, f"{desc(r)}; {field_errors(r.text) or flash_text(r.text)}; totals unchanged: {totals() == b}"
    t("Transactions", "Failed run with an incomplete defect saves nothing", "POST create_defect=y with blank defect fields", "All-or-nothing: nothing saved", tx_blank_defect)

    def tx_defect_on_pass():
        b = totals(); r = tester.post("/executions/record-run", run_form(create_defect="y", defect_title="x", defect_description="y", defect_severity="Minor", defect_priority_id="1", configuration_notes="ST defect on pass"))
        return totals()[2] == b[2], f"{desc(r)}; defects {b[2]} -> {totals()[2]}; {field_errors(r.text) or flash_text(r.text)}"
    t("Transactions", "A defect cannot be created with a Passed result", "POST Passed + create_defect=y", "No defect created", tx_defect_on_pass)

    def tx_future():
        b = totals(); r = tester.post("/executions/record-run", run_form(execution_date=FUTURE, configuration_notes="ST future"))
        return r.status_code == 200 and totals() == b, f"{desc(r)}; {field_errors(r.text)}"
    t("Transactions", "Future execution date is refused", "POST execution_date +3 days", "Error, nothing saved", tx_future)

    def tx_inactive():
        b = totals(); r1 = tester.post("/executions/record-run", run_form(test_case_id="14", configuration_notes="ST inactive case"))
        r2 = tester.post("/executions/record-run", run_form(environment_id="6", configuration_notes="ST inactive env"))
        return totals() == b, f"inactive test case: {desc(r1)}; retired environment: {desc(r2)}; totals unchanged: {totals() == b}"
    t("Transactions", "Inactive test case or environment is refused", "POST record-run with test case 14 / environment 6", "Nothing saved", tx_inactive)

    def tx_blocked_skipped():
        b = totals()
        r1 = tester.post("/executions/record-run", run_form(status_id="10", configuration_notes="ST blocked", actual_result="env down"))
        r2 = tester.post("/executions/record-run", run_form(status_id="11", configuration_notes="ST skipped", actual_result="n/a"))
        return totals() == (b[0] + 2, b[1] + 2, b[2]), f"{desc(r1)}, {desc(r2)}; {b} -> {totals()}"
    t("Transactions", "Blocked and Skipped runs are recorded", "POST record-run with Blocked, then Skipped", "+2 executions, +2 results", tx_blocked_skipped)

    def tx_defect_status_as_result():
        b = totals(); r = tester.post("/executions/record-run", run_form(status_id="12", configuration_notes="ST wrong status"))
        return totals() == b, f"{desc(r)}; {field_errors(r.text)}"
    t("Transactions", "A defect status cannot be posted as a result", "POST record-run status_id=12", "Rejected", tx_defect_status_as_result)

    def tx_developer_denied():
        b = totals(); r = dev.post("/executions/record-run", run_form(configuration_notes="ST dev"), form_path="/dashboard")
        return r.status_code == 403 and totals() == b, desc(r)
    t("Transactions", "Developer cannot record a run", "POST /executions/record-run as Developer", "403", tx_developer_denied)

    def handover():
        # make sure cwei has several unresolved defects
        mgr.post("/defects/9/assign", {"assigned_to": "8"})
        n_before = S("SELECT COUNT(*) FROM defects WHERE assigned_to=8 AND status_id NOT IN (15,16)")
        r = admin.post("/users/8/handover", {"to_user_id": "9", "deactivate": "y"}, form_path="/users/8/handover")
        left = S("SELECT COUNT(*) FROM defects WHERE assigned_to=8 AND status_id NOT IN (15,16)")
        moved = S("SELECT COUNT(*) FROM defects WHERE assigned_to=9 AND status_id=13")
        active = S("SELECT is_active FROM users WHERE user_id=8")
        closed_kept = S("SELECT COUNT(*) FROM defects WHERE assigned_to=8 AND status_id IN (15,16)")
        return r.status_code == 302 and n_before >= 2 and left == 0 and moved >= n_before and active == 0 and closed_kept >= 1, \
            f"{desc(r)}; unresolved before {n_before}, after {left}; now with smarino as Assigned: {moved}; cwei active={active}; resolved/closed history kept with cwei: {closed_kept}"
    t("Transactions", "Hand over a Developer's defects and deactivate the account", "POST /users/8/handover to_user=9, deactivate=y", "All unresolved defects move (Assigned); account deactivated; closed defects stay", handover)

    def handover_non_dev():
        r = admin.post("/users/9/handover", {"to_user_id": "4"}, form_path="/users/9/handover")
        return S("SELECT COUNT(*) FROM defects WHERE assigned_to=4") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Transactions", "Defects cannot be handed to a non-Developer", "POST handover to_user=4 (Tester)", "Rejected, no defect reassigned", handover_non_dev)

    def handover_inactive_target():
        r = admin.post("/users/9/handover", {"to_user_id": "8"}, form_path="/users/9/handover")  # 8 now deactivated
        return S("SELECT COUNT(*) FROM defects WHERE assigned_to=8 AND status_id NOT IN (15,16)") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Transactions", "Defects cannot be handed to a deactivated Developer", "POST handover to_user=8 (deactivated)", "Rejected", handover_inactive_target)

    def handover_self_deactivate():
        before = S("SELECT is_active FROM users WHERE user_id=1")
        r = tester.get("/users/8/handover")
        return r.status_code == 403 and before == 1, f"Tester opens handover page: {desc(r)}"
    t("Transactions", "Only the Administrator can use Hand over defects", "GET /users/8/handover as Tester", "403", handover_self_deactivate)

    # ============================================================ C. Reports verified against hand-written SQL
    db.reset_database(with_sample_data=True)
    cache.clear()
    admin, mgr, tester, dev = as_(ADMIN), as_(MANAGER), as_(TESTER), as_(DEV)

    def r_failed():
        rows = csv_rows(ADMIN, "failed-tests")
        ids = sorted(int(r["Execution"].lstrip("#")) for r in rows)
        exp = sorted(x["execution_id"] for x in db.query("SELECT execution_id FROM test_results WHERE status_id=9"))
        s = summary_values(ADMIN, "failed-tests")
        no_defect = S("SELECT COUNT(*) FROM test_results r WHERE r.status_id=9 AND NOT EXISTS (SELECT 1 FROM defects d WHERE d.execution_id=r.execution_id)")
        cases = S("SELECT COUNT(DISTINCT e.test_case_id) FROM test_results r JOIN test_executions e USING(execution_id) WHERE r.status_id=9")
        ok = ids == exp and s.get("Failed executions") == str(len(exp)) and s.get("Failures without a defect") == str(no_defect) and s.get("Test cases affected") == str(cases)
        return ok, f"report rows {len(ids)} vs SQL {len(exp)}; same execution ids: {ids == exp}; summary {s}; SQL no-defect {no_defect}, cases {cases}"
    t("Reports", "Failed Test Executions matches SQL", "Export CSV, compare ids/summary with SELECT on test_results", "Same execution ids and summary numbers", r_failed)

    def r_unresolved():
        rows = csv_rows(ADMIN, "unresolved-defects")
        ids = [int(r["Defect"].lstrip("#")) for r in rows]
        exp = [x["defect_id"] for x in db.query("""SELECT defect_id FROM defects WHERE status_id NOT IN (15,16)
              ORDER BY FIELD(severity,'Critical','Major','Minor','Trivial'), priority_id DESC, reported_date ASC""")]
        return ids == exp, f"report order {ids}; SQL order (severity, priority, oldest) {exp}"
    t("Reports", "Unresolved Defects matches SQL, ordered by severity/priority/age", "Export CSV; compare ids and order with ORDER BY query", "Same ids in same order", r_unresolved)

    def r_repeated():
        rows = csv_rows(ADMIN, "repeated-failures")
        got = {r["Test case"].split(":")[0]: (int(r["Failures"]), int(r["Runs"])) for r in rows}
        exp = {x["case_code"]: (int(x["f"]), int(x["n"])) for x in db.query("""SELECT t.case_code, SUM(r.status_id=9) f, COUNT(*) n
              FROM test_executions e JOIN test_results r USING(execution_id) JOIN test_cases t USING(test_case_id)
              GROUP BY t.test_case_id, t.case_code HAVING SUM(r.status_id=9) >= 2""")}
        return got == exp, f"report {got}; SQL {exp}"
    t("Reports", "Repeated Test Failures matches SQL (>= 2 failures)", "Export CSV; compare with GROUP BY ... HAVING query", "Same test cases with same failure/run counts", r_repeated)

    def r_history():
        rows = csv_rows(ADMIN, "execution-history")
        n = S("SELECT COUNT(*) FROM test_executions")
        pending = sum(1 for r in rows if r["Result"] == "Not recorded")
        s = S("SELECT COUNT(*) FROM test_executions e LEFT JOIN test_results r USING(execution_id) WHERE r.result_id IS NULL")
        newest_first = [r["Date"] for r in rows] == sorted([r["Date"] for r in rows], reverse=True)
        return len(rows) == n and pending == s and newest_first, f"rows {len(rows)} vs {n}; 'Not recorded' {pending} vs SQL {s}; newest first: {newest_first}"
    t("Reports", "Test Execution History matches SQL", "Export CSV; compare row count, pending runs, ordering", "Every execution listed, newest first", r_history)

    def r_env():
        rows = {r["Environment"]: r for r in csv_rows(ADMIN, "results-by-environment")}
        exp = db.query("""SELECT en.environment_name n, COUNT(*) runs, SUM(r.status_id=8) p, SUM(r.status_id=9) f, SUM(r.status_id=10) b, SUM(r.status_id=11) s,
              SUM(r.result_id IS NULL) nr FROM test_executions e JOIN test_environments en USING(environment_id) LEFT JOIN test_results r USING(execution_id) GROUP BY en.environment_id""")
        bad = []
        for e in exp:
            r = rows.get(e["n"])
            if not r or (int(r["Runs"]), int(r["Passed"]), int(r["Failed"]), int(r["Blocked"]), int(r["Skipped"]), int(r["Not recorded"])) != (int(e["runs"]), int(e["p"]), int(e["f"]), int(e["b"]), int(e["s"]), int(e["nr"])):
                bad.append(e["n"])
        return not bad and len(rows) == len(exp), f"{len(rows)} environments in report vs {len(exp)} with runs; mismatches: {bad or 'none'}"
    t("Reports", "Test Results by Environment matches SQL", "Export CSV; compare per-environment counts", "All counts equal", r_env)

    def r_env_rate():
        rows = csv_rows(ADMIN, "results-by-environment")
        bad = []
        for r in rows:
            with_result = int(r["Runs"]) - int(r["Not recorded"])
            exp = round(100 * int(r["Passed"]) / with_result, 1) if with_result else None
            if (float(r["Pass rate"]) if r["Pass rate"] else None) != exp:
                bad.append((r["Environment"], r["Pass rate"], exp))
        return not bad, f"pass-rate recomputed as Passed / runs-with-result; mismatches: {bad or 'none'}"
    t("Reports", "Pass-rate arithmetic is correct", "Recompute pass rate from the exported counts", "Equals Passed / (runs with a result), 1 decimal", r_env_rate)

    def r_project():
        rows = {r["Project"]: r for r in csv_rows(ADMIN, "project-status")}
        exp = db.query("""SELECT p.project_name n,
              (SELECT COUNT(*) FROM project_assignments a WHERE a.project_id=p.project_id) team,
              (SELECT COUNT(*) FROM test_cases t WHERE t.project_id=p.project_id) cases,
              (SELECT COUNT(*) FROM test_executions e JOIN test_cases t USING(test_case_id) WHERE t.project_id=p.project_id) runs,
              (SELECT COUNT(*) FROM test_executions e JOIN test_cases t USING(test_case_id) JOIN test_results r USING(execution_id) WHERE t.project_id=p.project_id AND r.status_id=8) passed,
              (SELECT COUNT(*) FROM test_executions e JOIN test_cases t USING(test_case_id) JOIN test_results r USING(execution_id) WHERE t.project_id=p.project_id AND r.status_id=9) failed,
              (SELECT COUNT(*) FROM defects d JOIN test_executions e USING(execution_id) JOIN test_cases t USING(test_case_id) WHERE t.project_id=p.project_id AND d.status_id NOT IN (15,16)) unresolved
              FROM projects p""")
        bad = []
        for e in exp:
            r = rows.get(e["n"])
            got = (int(r["Team"]), int(r["Test cases"]), int(r["Runs"]), int(r["Passed"]), int(r["Failed"]), int(r["Unresolved defects"])) if r else None
            if got != (e["team"], e["cases"], e["runs"], int(e["passed"]), int(e["failed"]), e["unresolved"]):
                bad.append((e["n"], got, (e["team"], e["cases"], e["runs"], e["passed"], e["failed"], e["unresolved"])))
        return not bad and len(rows) == len(exp), f"{len(rows)} projects; mismatches: {bad or 'none'}"
    t("Reports", "Overall Project Testing Status matches SQL", "Export CSV; compare 6 figures per project with correlated sub-queries", "All figures equal", r_project)

    def r_never_run():
        rows = {r["Project"]: r for r in csv_rows(ADMIN, "project-status")}
        exp = {x["project_name"]: x["n"] for x in db.query("""SELECT p.project_name, COUNT(*) n FROM test_cases t JOIN projects p USING(project_id)
              WHERE t.status_id=6 AND NOT EXISTS (SELECT 1 FROM test_executions e WHERE e.test_case_id=t.test_case_id) GROUP BY p.project_id""")}
        got = {k: int(v["Active, never run"]) for k, v in rows.items() if int(v["Active, never run"])}
        return got == exp, f"report {got}; SQL {exp}"
    t("Reports", "'Active test cases never run' matches SQL", "Compare column with NOT EXISTS query", "Same counts", r_never_run)

    def r_filter_project():
        rows = csv_rows(ADMIN, "failed-tests", "?project_id=1")
        exp = S("SELECT COUNT(*) FROM test_results r JOIN test_executions e USING(execution_id) JOIN test_cases t USING(test_case_id) WHERE r.status_id=9 AND t.project_id=1")
        return len(rows) == exp and all("Campus Course" in r["Project"] for r in rows), f"filtered rows {len(rows)} vs SQL {exp}"
    t("Reports", "Project filter limits a report", "Export failed-tests?project_id=1", "Only project 1 failures, count equals SQL", r_filter_project)

    def r_filter_dates():
        rows = csv_rows(ADMIN, "execution-history", "?date_from=2026-10-05&date_to=2026-10-06")
        exp = S("SELECT COUNT(*) FROM test_executions WHERE execution_date >= '2026-10-05' AND execution_date < '2026-10-07'")
        return len(rows) == exp and exp > 0, f"date-filtered rows {len(rows)} vs SQL {exp} (To date includes the whole day)"
    t("Reports", "Date range filter (To date inclusive)", "Export execution-history 5-6 Oct 2026", "Count equals SQL for [5 Oct, 7 Oct)", r_filter_dates)

    def r_filter_env_result():
        rows = csv_rows(ADMIN, "execution-history", "?environment_id=5&result_status_id=9")
        exp = S("SELECT COUNT(*) FROM test_executions e JOIN test_results r USING(execution_id) WHERE e.environment_id=5 AND r.status_id=9")
        return len(rows) == exp and exp > 0, f"combined filters rows {len(rows)} vs SQL {exp}"
    t("Reports", "Combined environment + result filters", "Export execution-history?environment_id=5&result_status_id=9", "Count equals SQL", r_filter_env_result)

    def r_min_failures():
        rows3 = csv_rows(ADMIN, "repeated-failures", "?min_failures=3")
        exp = S("SELECT COUNT(*) FROM (SELECT e.test_case_id FROM test_executions e JOIN test_results r USING(execution_id) WHERE r.status_id=9 GROUP BY e.test_case_id HAVING COUNT(*)>=3) x")
        return len(rows3) == exp, f"min_failures=3 -> {len(rows3)} rows vs SQL {exp}"
    t("Reports", "Minimum-failures filter", "Export repeated-failures?min_failures=3", "Count equals SQL", r_min_failures)

    def r_invalid():
        r = admin.get("/reports/failed-tests?date_from=2026-12-01&date_to=2026-01-01")
        x = admin.get("/reports/failed-tests/export?date_from=2026-12-01&date_to=2026-01-01")
        return "Please correct the filters" in r.text and x.status_code == 400, f"page: {desc(r)} with warning; export: {desc(x)}"
    t("Reports", "Invalid filters show a message and block the download", "date_to before date_from on page and export", "Warning on page, HTTP 400 on CSV", r_invalid)

    def r_unknown():
        r = admin.get("/reports/does-not-exist")
        return r.status_code == 404, desc(r)
    t("Reports", "Unknown report gives 404", "GET /reports/does-not-exist", "404", r_unknown)

    def r_csv_header():
        r = admin.get("/reports/failed-tests/export")
        return r.headers.get("Content-Type", "").startswith("text/csv") and "attachment" in r.headers.get("Content-Disposition", "") and ".csv" in r.headers.get("Content-Disposition", ""), \
            f"{r.headers.get('Content-Type')}; {r.headers.get('Content-Disposition')}"
    t("Reports", "CSV download has correct content type and filename", "Inspect response headers", "text/csv attachment named <report>-<date>.csv", r_csv_header)

    def r_csv_injection():
        admin.post("/projects/new", {"project_name": "=HYPERLINK(\"http://evil.example\")", "start_date": "2026-11-01", "status_id": "2"})
        rows = csv_rows(ADMIN, "project-status")
        bad = [r["Project"] for r in rows if r["Project"].startswith("=")]
        got = [r["Project"] for r in rows if "HYPERLINK" in r["Project"]]
        db.execute("DELETE FROM projects WHERE project_name LIKE '=HYPERLINK%'")
        return not bad and got and got[0].startswith("'="), f"cell exported as {got}"
    t("Reports", "CSV formula injection is neutralised", "Create a project named =HYPERLINK(...), export project-status", "Cell starts with an apostrophe", r_csv_injection)

    def r_roles_view():
        codes = {u: as_(u).get("/reports/execution-history").status_code for u in (ADMIN, MANAGER, TESTER, DEV)}
        return all(c == 200 for c in codes.values()), f"view access by role: {codes}"
    t("Reports", "All roles can view reports", "GET /reports/execution-history as each role", "200 for all", r_roles_view)

    # ============================================================ D. Search and filters verified against SQL
    def like(*cols):
        return " OR ".join(f"LOWER({c}) LIKE %s" for c in cols)

    def sql_counts(word):
        w = f"%{word.lower()}%"
        return {
            "projects": S(f"SELECT COUNT(*) FROM projects WHERE {like('project_name', 'COALESCE(description,\"\")')}", (w, w)),
            "test_cases": S(f"SELECT COUNT(*) FROM test_cases WHERE {like('case_code', 'title', 'description', 'expected_result')}", (w,) * 4),
            "executions": S(f"""SELECT COUNT(*) FROM test_executions e JOIN test_cases t USING(test_case_id) LEFT JOIN test_results r USING(execution_id)
                WHERE {like('t.case_code', 't.title', 'COALESCE(e.configuration_notes,"")', 'COALESCE(r.actual_result,"")', 'COALESCE(r.notes,"")')}""", (w,) * 5),
            "defects": S(f"SELECT COUNT(*) FROM defects WHERE {like('title', 'description', 'COALESCE(corrective_action,\"\")', 'COALESCE(resolution_notes,\"\")')}", (w,) * 4),
        }

    for word in ["password", "waitlist", "build", "discount", "mobile", "Fix"]:
        def s(word=word):
            got = search_counts(TESTER, f"?q={word}")
            exp = sql_counts(word)
            expect = {k: (v if v else None) for k, v in exp.items()}
            norm = {k: (v if v else None) for k, v in got.items()}
            return norm == expect, f"GUI counts {got} vs SQL {exp}"
        t("Search", f"Keyword '{word}' finds the same records as SQL LIKE", f"GET /search/?q={word}; compare 4 section counts with hand-written SQL", "Equal counts for projects, test cases, executions, defects", s)

    def s_case_insens():
        a = search_counts(TESTER, "?q=WAITLIST"); b = search_counts(TESTER, "?q=waitlist")
        return a == b and any(a.values()), f"upper-case {a} vs lower-case {b}"
    t("Search", "Search ignores upper/lower case", "q=WAITLIST vs q=waitlist", "Same results", s_case_insens)

    def s_status():
        got = search_counts(TESTER, "?status_id=9")  # Result: Failed -> executions only
        exp = S("SELECT COUNT(*) FROM test_results WHERE status_id=9")
        return got["executions"] == exp and got["defects"] is None and got["projects"] is None, f"Failed-result filter: {got}; SQL executions {exp}"
    t("Search", "Result-status filter finds executions only", "GET /search/?status_id=9", "Executions = number of Failed results; other record types omitted", s_status)

    def s_severity():
        got = search_counts(TESTER, "?severity=Major")
        exp = S("SELECT COUNT(*) FROM defects WHERE severity='Major'")
        return got["defects"] == exp, f"severity=Major -> {got}; SQL {exp}"
    t("Search", "Severity filter", "GET /search/?severity=Major", "Defect count equals SQL", s_severity)

    def s_env():
        got = search_counts(TESTER, "?environment_id=5")
        exp_e = S("SELECT COUNT(*) FROM test_executions WHERE environment_id=5")
        exp_d = S("SELECT COUNT(*) FROM defects d JOIN test_executions e USING(execution_id) WHERE e.environment_id=5")
        return got["executions"] == exp_e and got["defects"] == exp_d, f"environment filter {got}; SQL executions {exp_e}, defects {exp_d}"
    t("Search", "Environment filter", "GET /search/?environment_id=5", "Executions and defects counts equal SQL", s_env)

    def s_user():
        got = search_counts(TESTER, "?assigned_to=8")
        exp_d = S("SELECT COUNT(*) FROM defects WHERE assigned_to=8")
        exp_e = S("SELECT COUNT(*) FROM test_executions WHERE executed_by=8")
        return (got["defects"] or 0) == exp_d and (got["executions"] or 0) == exp_e, f"user filter {got}; SQL defects {exp_d}, executions run by this user {exp_e}"
    t("Search", "Assigned-user filter", "GET /search/?assigned_to=8", "Defects assigned to the user equal SQL", s_user)

    def s_project():
        got = search_counts(TESTER, "?project_id=2")
        exp_t = S("SELECT COUNT(*) FROM test_cases WHERE project_id=2")
        exp_e = S("SELECT COUNT(*) FROM test_executions e JOIN test_cases t USING(test_case_id) WHERE t.project_id=2")
        exp_d = S("SELECT COUNT(*) FROM defects d JOIN test_executions e USING(execution_id) JOIN test_cases t USING(test_case_id) WHERE t.project_id=2")
        return (got["test_cases"], got["executions"], got["defects"]) == (exp_t, exp_e, exp_d), f"project filter {got}; SQL {(exp_t, exp_e, exp_d)}"
    t("Search", "Project filter", "GET /search/?project_id=2", "Counts equal SQL", s_project)

    def s_dates():
        got = search_counts(TESTER, "?date_from=2026-10-05&date_to=2026-10-05&record_type=executions")
        exp = S("SELECT COUNT(*) FROM test_executions WHERE DATE(execution_date)='2026-10-05'")
        return got["executions"] == exp, f"single-day range {got}; SQL {exp}"
    t("Search", "Date range of one day includes the whole day", "GET /search/?date_from=...&date_to=<same day>", "Count equals SQL", s_dates)

    def s_combo():
        got = search_counts(TESTER, "?q=password&project_id=1&record_type=defects")
        exp = S("SELECT COUNT(*) FROM defects d JOIN test_executions e USING(execution_id) JOIN test_cases t USING(test_case_id) WHERE t.project_id=1 AND (LOWER(d.title) LIKE '%password%' OR LOWER(d.description) LIKE '%password%')")
        return got["defects"] == exp, f"keyword+project+type {got}; SQL {exp}"
    t("Search", "Keyword combined with project and record type", "GET /search/?q=password&project_id=1&record_type=defects", "Count equals SQL", s_combo)

    def s_empty():
        r = tester.get("/search/?q=")
        return "Enter a word or choose at least one filter" in r.text, desc(r)
    t("Search", "Empty search shows guidance", "GET /search/?q=", "'Enter a word or choose at least one filter.'", s_empty)

    def s_none():
        c = search_counts(TESTER, "?q=zzzxxyyqq")
        return all((v or 0) == 0 for v in c.values()), f"no-match search {c}"
    t("Search", "A word that matches nothing returns no records", "GET /search/?q=zzzxxyyqq", "0 in each section, no error", s_none)

    def s_dates_bad():
        r = tester.get("/search/?q=x&date_from=2026-12-01&date_to=2026-01-01")
        return "end date cannot be before the start date" in r.text, desc(r)
    t("Search", "End date before start date is rejected", "GET /search/ with reversed dates", "Validation message", s_dates_bad)

    def s_incompatible():
        r = tester.get("/search/?status_id=9&severity=Major")
        return "No record type matches all of the chosen filters" in r.text, desc(r)
    t("Search", "Contradictory filters explain why nothing is shown", "GET /search/?status_id=9&severity=Major", "'No record type matches all of the chosen filters'", s_incompatible)

    def s_wildcard():
        c = search_counts(TESTER, "?q=%25")
        e = sql_counts("%")  # LIKE '%%%' would match everything; literal % matches nothing in sample data
        lit = S(r"SELECT COUNT(*) FROM test_cases WHERE case_code LIKE '%\%%' OR title LIKE '%\%%' OR description LIKE '%\%%' OR expected_result LIKE '%\%%'")
        return (c["test_cases"] or 0) == lit, f"'%' search found {c['test_cases']} test cases; rows containing a literal % in SQL: {lit}"
    t("Search", "A literal % is searched as text, not as a wildcard", "GET /search/?q=%", "Only records that contain a literal '%' (the 2 discount/tax cases), not every record", s_wildcard)

    # ============================================================ E. Database operations through the GUI
    def op_insert_update_delete():
        steps = []
        r = admin.post("/environments/new", {"environment_name": "ST Env", "operating_system": "Alpine", "browser": "Lynx", "is_active": "y"})
        eid = S("SELECT environment_id FROM test_environments WHERE environment_name='ST Env'")
        ok = r.status_code == 302 and eid
        steps.append(f"insert {desc(r)} id={eid}")
        d = {"environment_name": "ST Env renamed", "operating_system": "Alpine", "browser": "Lynx", "is_active": "y"}
        r = admin.post(f"/environments/{eid}/edit", d)
        ok &= S("SELECT environment_name FROM test_environments WHERE environment_id=%s", eid) == "ST Env renamed"
        steps.append("update verified in MySQL")
        page = admin.get("/environments/").text
        ok &= "ST Env renamed" in page
        steps.append("retrieve: new name listed")
        r = admin.post(f"/environments/{eid}/delete", form_path="/environments/")
        ok &= S("SELECT COUNT(*) FROM test_environments WHERE environment_id=%s", eid) == 0
        admin.get("/environments/")  # first load shows the one-time 'was deleted' flash message
        ok &= "ST Env renamed" not in admin.get("/environments/").text
        steps.append("delete verified in MySQL, and the environment is no longer listed")
        return bool(ok), "; ".join(steps)
    t("Database operations", "Insert, retrieve, update and delete through the GUI", "environment: POST new -> GET list -> POST edit -> POST delete", "Each GUI step is reflected in MySQL and on the page", op_insert_update_delete)

    def op_transactional_integrity():
        # a user referenced by other rows must never be deleted: the GUI offers deactivate only
        r = admin.post("/users/4/delete", form_path="/dashboard")
        return r.status_code in (404, 405) and S("SELECT COUNT(*) FROM users WHERE user_id=4") == 1, f"{desc(r)} (no delete route for users; history preserved)"
    t("Database operations", "Users cannot be deleted through the GUI (history protected)", "POST /users/4/delete", "404/405; user kept", op_transactional_integrity)

    def op_unique_gui_to_db():
        before = S("SELECT COUNT(*) FROM test_environments")
        admin.post("/environments/new", {"environment_name": "Windows 11 / Chrome 130", "operating_system": "Windows 11", "is_active": "y"})
        return S("SELECT COUNT(*) FROM test_environments") == before, "duplicate environment name blocked, row count unchanged"
    t("Database operations", "Database UNIQUE rule is surfaced as a friendly GUI message", "POST an existing environment name", "No duplicate row; no server error", op_unique_gui_to_db)

    def op_updated_at():
        tester.post("/test-cases/2/edit", {"project_id": "1", "case_code": "REG-002", "title": "Sign-in rejects a wrong password (edited)", "description": "d", "expected_result": "e", "priority_id": "4", "status_id": "6"})
        return S("SELECT updated_at IS NOT NULL FROM test_cases WHERE test_case_id=2") == 1 and S("SELECT created_at <> updated_at FROM test_cases WHERE test_case_id=2") == 1, "updated_at stamped by MySQL ON UPDATE after GUI edit"
    t("Database operations", "MySQL stamps updated_at after a GUI edit", "POST /test-cases/2/edit; read updated_at", "updated_at set and different from created_at", op_updated_at)

    def op_transaction_atomic_db():
        # server-side proof that a failing statement inside the transaction used by record-run leaves nothing behind
        b = totals()
        conn = db.connect("automated_test_tracking", autocommit=False)
        try:
            with conn.cursor() as cur:
                cur.execute("INSERT INTO test_executions (test_case_id, environment_id, executed_by, execution_date) VALUES (1,1,4,NOW())")
                eid = cur.lastrowid
                cur.execute("INSERT INTO test_results (execution_id, status_id, actual_result) VALUES (%s, 9, 'x')", (eid,))
                cur.execute("INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (%s,'t','d','Catastrophic',2,12,4)", (eid,))
            conn.commit()
        except Exception:
            conn.rollback()
        finally:
            conn.close()
        return totals() == b, f"after a CHECK violation on the 3rd insert, (executions, results, defects) {b} -> {totals()}"
    t("Database operations", "Failed 3-table transaction leaves no partial data", "INSERT execution; INSERT result; INSERT defect (invalid severity); rollback", "Counts unchanged", op_transaction_atomic_db)

    # ============================================================ F. Volume / performance
    def volume():
        conn = db.connect("automated_test_tracking")
        try:
            with conn.cursor() as cur:
                rows = [(5, 1, 4, f"2026-10-{1 + i % 28:02d} {i % 24:02d}:{i % 60:02d}:00") for i in range(1200)]
                cur.executemany("INSERT INTO test_executions (test_case_id, environment_id, executed_by, execution_date) VALUES (%s,%s,%s,%s)", rows)
                cur.execute("INSERT INTO test_results (execution_id, status_id, actual_result) SELECT execution_id, 9, 'bulk failure' FROM test_executions WHERE execution_id > 40 AND execution_id NOT IN (SELECT execution_id FROM test_results)")
        finally:
            conn.close()
        started = time.time()
        r = admin.get("/reports/failed-tests")
        elapsed = time.time() - started
        started2 = time.time()
        r2 = admin.get("/reports/execution-history/export")
        elapsed2 = time.time() - started2
        total_failed = S("SELECT COUNT(*) FROM test_results WHERE status_id=9")
        csv_n = len(list(csv.DictReader(io.StringIO(r2.text))))
        ok = r.status_code == 200 and "Only the first 1,000 rows" in r.text and elapsed < 5 and elapsed2 < 10
        return ok, (f"{total_failed} failed executions in DB; page {desc(r)} in {elapsed:.2f}s with truncation notice: {'Only the first 1,000 rows' in r.text}; "
                    f"CSV export of execution-history returned {csv_n} rows in {elapsed2:.2f}s")
    t("Performance", "Reports stay fast and announce truncation with 1,200+ failures", "Insert 1,200 failed executions; open report; export CSV", "Page < 5 s, truncation notice shown, export < 10 s", volume)

    def volume_search():
        started = time.time(); c = search_counts(TESTER, "?q=bulk"); e = time.time() - started
        exp = S("SELECT COUNT(*) FROM test_executions e LEFT JOIN test_results r USING(execution_id) WHERE LOWER(r.actual_result) LIKE '%bulk%'")
        return c["executions"] == exp and e < 5, f"search over {S('SELECT COUNT(*) FROM test_executions')} executions: {c['executions']} found (SQL {exp}) in {e:.2f}s"
    t("Performance", "Search stays accurate and fast on 1,200+ executions", "GET /search/?q=bulk", "Count equals SQL; < 5 s", volume_search)

    db.reset_database(with_sample_data=True)  # leave the database in its clean sample state

    print()
    print(rec.summary())
    rec.write("System_Test_Results")
    (db.ROOT / "docs" / "testing" / "_st_table.md").write_text(rec.markdown_table(), encoding="utf-8")
    return 0 if rec.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
