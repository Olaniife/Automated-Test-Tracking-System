-- PROPOSED integrity fixes found by system testing (see docs/testing/Defect_Log.md: DEF-001, DEF-003).
-- NOT part of the approved schema yet: apply only after Syed Aziz (schema owner) approves.
-- Load order: draft_schema.sql, then this file, then sample_data.sql.
-- Verified with: QA_APPLY_FIXES=1 uv run python -m qa.db_tests   (and the functional and system suites).
-- If MySQL has binary logging on, the account that creates the function needs
-- log_bin_trust_function_creators=1 (set in docker-compose.yml).

USE automated_test_tracking;

DELIMITER $$

-- A status id may only be used for the record type its category names.
CREATE FUNCTION fn_status_in_category(p_status_id INT, p_category VARCHAR(20))
RETURNS BOOLEAN
DETERMINISTIC
READS SQL DATA
BEGIN
    RETURN EXISTS (SELECT 1 FROM statuses WHERE status_id = p_status_id AND category = p_category);
END$$

CREATE TRIGGER trg_projects_status_bi BEFORE INSERT ON projects FOR EACH ROW
BEGIN
    IF NOT fn_status_in_category(NEW.status_id, 'PROJECT') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'projects.status_id must be a PROJECT status';
    END IF;
END$$

CREATE TRIGGER trg_projects_status_bu BEFORE UPDATE ON projects FOR EACH ROW
BEGIN
    IF NOT fn_status_in_category(NEW.status_id, 'PROJECT') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'projects.status_id must be a PROJECT status';
    END IF;
END$$

CREATE TRIGGER trg_test_cases_status_bi BEFORE INSERT ON test_cases FOR EACH ROW
BEGIN
    IF NOT fn_status_in_category(NEW.status_id, 'TEST_CASE') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'test_cases.status_id must be a TEST_CASE status';
    END IF;
END$$

CREATE TRIGGER trg_test_cases_status_bu BEFORE UPDATE ON test_cases FOR EACH ROW
BEGIN
    IF NOT fn_status_in_category(NEW.status_id, 'TEST_CASE') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'test_cases.status_id must be a TEST_CASE status';
    END IF;
END$$

CREATE TRIGGER trg_test_results_status_bi BEFORE INSERT ON test_results FOR EACH ROW
BEGIN
    IF NOT fn_status_in_category(NEW.status_id, 'RESULT') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'test_results.status_id must be a RESULT status';
    END IF;
END$$

CREATE TRIGGER trg_test_results_status_bu BEFORE UPDATE ON test_results FOR EACH ROW
BEGIN
    IF NOT fn_status_in_category(NEW.status_id, 'RESULT') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'test_results.status_id must be a RESULT status';
    END IF;
END$$

-- Defects: right status category, and a Resolved/Closed defect must carry its dates.
CREATE TRIGGER trg_defects_status_bi BEFORE INSERT ON defects FOR EACH ROW
BEGIN
    DECLARE v_status VARCHAR(30);
    SELECT status_name INTO v_status FROM statuses WHERE status_id = NEW.status_id AND category = 'DEFECT';
    IF v_status IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'defects.status_id must be a DEFECT status';
    END IF;
    IF v_status IN ('Resolved', 'Closed') AND NEW.resolved_date IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A Resolved or Closed defect needs a resolved date';
    END IF;
    IF v_status = 'Closed' AND NEW.closed_date IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A Closed defect needs a closed date';
    END IF;
END$$

CREATE TRIGGER trg_defects_status_bu BEFORE UPDATE ON defects FOR EACH ROW
BEGIN
    DECLARE v_status VARCHAR(30);
    SELECT status_name INTO v_status FROM statuses WHERE status_id = NEW.status_id AND category = 'DEFECT';
    IF v_status IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'defects.status_id must be a DEFECT status';
    END IF;
    IF v_status IN ('Resolved', 'Closed') AND NEW.resolved_date IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A Resolved or Closed defect needs a resolved date';
    END IF;
    IF v_status = 'Closed' AND NEW.closed_date IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A Closed defect needs a closed date';
    END IF;
END$$

DELIMITER ;

-- Defect dates must be in order: reported <= assigned/resolved, resolved <= closed.
ALTER TABLE defects
    ADD CONSTRAINT ck_defects_assigned_after_reported CHECK (assigned_date IS NULL OR assigned_date >= reported_date),
    ADD CONSTRAINT ck_defects_resolved_after_reported CHECK (resolved_date IS NULL OR resolved_date >= reported_date),
    ADD CONSTRAINT ck_defects_closed_after_resolved   CHECK (closed_date IS NULL OR resolved_date IS NULL OR closed_date >= resolved_date);
