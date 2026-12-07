-- Integrity rules found missing by system testing (docs/testing/Defect_Log.md: DEF-001, DEF-002, DEF-003).
-- STATUS: implemented and tested. Docker Compose loads this file after draft_schema.sql, and the test
-- helpers (qa/db.py, tests/conftest.py) load it too. Formal approval by the schema owner (Syed Aziz) is not
-- recorded in the repository. The file name still says "proposed" because other documents refer to it.
-- Load order: draft_schema.sql, then this file, then sample_data.sql.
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

-- DEF-002: a defect may only belong to an execution whose recorded result is Failed.
CREATE FUNCTION fn_execution_failed(p_execution_id INT)
RETURNS BOOLEAN
DETERMINISTIC
READS SQL DATA
BEGIN
    RETURN EXISTS (SELECT 1 FROM test_results tr JOIN statuses s ON s.status_id = tr.status_id
                   WHERE tr.execution_id = p_execution_id AND s.status_name = 'Failed');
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
    -- DEF-002: a result that has defects must stay a Failed result of the same execution.
    IF EXISTS (SELECT 1 FROM defects WHERE execution_id = OLD.execution_id)
       AND (NEW.execution_id <> OLD.execution_id OR NOT fn_status_in_category(NEW.status_id, 'RESULT')
            OR NOT EXISTS (SELECT 1 FROM statuses WHERE status_id = NEW.status_id AND status_name = 'Failed')) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A result with defects must stay a Failed result of the same execution';
    END IF;
END$$

CREATE TRIGGER trg_test_results_bd BEFORE DELETE ON test_results FOR EACH ROW
BEGIN
    IF EXISTS (SELECT 1 FROM defects WHERE execution_id = OLD.execution_id) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A result with defects cannot be deleted';
    END IF;
END$$

-- Defects: right status category, and a Resolved/Closed defect must carry its dates.
CREATE TRIGGER trg_defects_status_bi BEFORE INSERT ON defects FOR EACH ROW
BEGIN
    DECLARE v_status VARCHAR(30);
    IF NOT fn_execution_failed(NEW.execution_id) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A defect can only belong to an execution with a Failed result';
    END IF;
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
    IF NEW.execution_id <> OLD.execution_id AND NOT fn_execution_failed(NEW.execution_id) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A defect can only belong to an execution with a Failed result';
    END IF;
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
