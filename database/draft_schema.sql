-- Automated Test Tracking System: MySQL schema (tables, indexes, stored procedures and views).
-- Source: Sprint 2 Flask Architecture and Database-Connection Plan, Section 8.3; implemented in Sprint 3
-- (issue #16) and extended in Sprint 5 and 6 with stored procedures and views.
-- Status: implemented and tested. Formal approval by the schema owner is not recorded in the repository.
-- The file name keeps "draft" because other documents and Docker Compose refer to it.
-- Business-rule triggers and extra CHECK constraints are in proposed_integrity_fixes.sql (load it next).
-- Requires MySQL 8.0.16 or newer (CHECK constraints are enforced from 8.0.16).

CREATE DATABASE IF NOT EXISTS automated_test_tracking
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE automated_test_tracking;

-- ---------------------------------------------------------------
-- Lookup tables
-- ---------------------------------------------------------------

CREATE TABLE roles (
    role_id      INT          NOT NULL AUTO_INCREMENT,
    role_name    VARCHAR(50)  NOT NULL,
    description  VARCHAR(255) NULL,
    CONSTRAINT pk_roles PRIMARY KEY (role_id),
    CONSTRAINT uq_roles_role_name UNIQUE (role_name)
) ENGINE = InnoDB;

CREATE TABLE priorities (
    priority_id    INT         NOT NULL AUTO_INCREMENT,
    priority_name  VARCHAR(20) NOT NULL,
    sort_order     TINYINT     NOT NULL,
    CONSTRAINT pk_priorities PRIMARY KEY (priority_id),
    CONSTRAINT uq_priorities_priority_name UNIQUE (priority_name)
) ENGINE = InnoDB;

CREATE TABLE statuses (
    status_id    INT         NOT NULL AUTO_INCREMENT,
    category     VARCHAR(20) NOT NULL,
    status_name  VARCHAR(30) NOT NULL,
    CONSTRAINT pk_statuses PRIMARY KEY (status_id),
    CONSTRAINT uq_statuses_category_name UNIQUE (category, status_name),
    CONSTRAINT ck_statuses_category
        CHECK (category IN ('PROJECT', 'TEST_CASE', 'RESULT', 'DEFECT'))
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- Users and projects
-- ---------------------------------------------------------------

CREATE TABLE users (
    user_id        INT          NOT NULL AUTO_INCREMENT,
    role_id        INT          NOT NULL,
    first_name     VARCHAR(50)  NOT NULL,
    last_name      VARCHAR(50)  NOT NULL,
    username       VARCHAR(50)  NOT NULL,
    email          VARCHAR(255) NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_users PRIMARY KEY (user_id),
    CONSTRAINT uq_users_username UNIQUE (username),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT fk_users_role FOREIGN KEY (role_id)
        REFERENCES roles (role_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE projects (
    project_id    INT          NOT NULL AUTO_INCREMENT,
    project_name  VARCHAR(100) NOT NULL,
    description   TEXT         NULL,
    start_date    DATE         NOT NULL,
    end_date      DATE         NULL,
    status_id     INT          NOT NULL,
    created_by    INT          NOT NULL,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_projects PRIMARY KEY (project_id),
    CONSTRAINT uq_projects_project_name UNIQUE (project_name),
    CONSTRAINT ck_projects_dates CHECK (end_date IS NULL OR end_date >= start_date),
    CONSTRAINT fk_projects_status FOREIGN KEY (status_id)
        REFERENCES statuses (status_id) ON DELETE RESTRICT,
    CONSTRAINT fk_projects_created_by FOREIGN KEY (created_by)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE project_assignments (
    project_id      INT          NOT NULL,
    user_id         INT          NOT NULL,
    responsibility  VARCHAR(100) NULL,
    assigned_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_project_assignments PRIMARY KEY (project_id, user_id),
    CONSTRAINT fk_assignments_project FOREIGN KEY (project_id)
        REFERENCES projects (project_id) ON DELETE CASCADE,
    CONSTRAINT fk_assignments_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- Test environments and test cases
-- ---------------------------------------------------------------

CREATE TABLE test_environments (
    environment_id    INT          NOT NULL AUTO_INCREMENT,
    environment_name  VARCHAR(100) NOT NULL,
    operating_system  VARCHAR(50)  NOT NULL,
    browser           VARCHAR(50)  NULL,
    software_version  VARCHAR(50)  NULL,
    configuration     TEXT         NULL,
    is_active         BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT pk_test_environments PRIMARY KEY (environment_id),
    CONSTRAINT uq_test_environments_name UNIQUE (environment_name)
) ENGINE = InnoDB;

CREATE TABLE test_cases (
    test_case_id     INT          NOT NULL AUTO_INCREMENT,
    project_id       INT          NOT NULL,
    case_code        VARCHAR(20)  NOT NULL,
    title            VARCHAR(150) NOT NULL,
    description      TEXT         NOT NULL,
    expected_result  TEXT         NOT NULL,
    priority_id      INT          NOT NULL,
    status_id        INT          NOT NULL,
    created_by       INT          NOT NULL,
    created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_test_cases PRIMARY KEY (test_case_id),
    CONSTRAINT uq_test_cases_project_code UNIQUE (project_id, case_code),
    CONSTRAINT fk_test_cases_project FOREIGN KEY (project_id)
        REFERENCES projects (project_id) ON DELETE RESTRICT,
    CONSTRAINT fk_test_cases_priority FOREIGN KEY (priority_id)
        REFERENCES priorities (priority_id) ON DELETE RESTRICT,
    CONSTRAINT fk_test_cases_status FOREIGN KEY (status_id)
        REFERENCES statuses (status_id) ON DELETE RESTRICT,
    CONSTRAINT fk_test_cases_created_by FOREIGN KEY (created_by)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- Executions, results and defects
-- ---------------------------------------------------------------

CREATE TABLE test_executions (
    execution_id         INT      NOT NULL AUTO_INCREMENT,
    test_case_id         INT      NOT NULL,
    environment_id       INT      NOT NULL,
    executed_by          INT      NOT NULL,
    execution_date       DATETIME NOT NULL,
    configuration_notes  TEXT     NULL,
    created_at           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_test_executions PRIMARY KEY (execution_id),
    CONSTRAINT fk_executions_test_case FOREIGN KEY (test_case_id)
        REFERENCES test_cases (test_case_id) ON DELETE RESTRICT,
    CONSTRAINT fk_executions_environment FOREIGN KEY (environment_id)
        REFERENCES test_environments (environment_id) ON DELETE RESTRICT,
    CONSTRAINT fk_executions_executed_by FOREIGN KEY (executed_by)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE test_results (
    result_id      INT      NOT NULL AUTO_INCREMENT,
    execution_id   INT      NOT NULL,
    status_id      INT      NOT NULL,
    actual_result  TEXT     NOT NULL,
    notes          TEXT     NULL,
    recorded_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_test_results PRIMARY KEY (result_id),
    CONSTRAINT uq_test_results_execution UNIQUE (execution_id),
    CONSTRAINT fk_results_execution FOREIGN KEY (execution_id)
        REFERENCES test_executions (execution_id) ON DELETE RESTRICT,
    CONSTRAINT fk_results_status FOREIGN KEY (status_id)
        REFERENCES statuses (status_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE defects (
    defect_id          INT          NOT NULL AUTO_INCREMENT,
    execution_id       INT          NOT NULL,
    title              VARCHAR(150) NOT NULL,
    description        TEXT         NOT NULL,
    severity           VARCHAR(20)  NOT NULL,
    priority_id        INT          NOT NULL,
    status_id          INT          NOT NULL,
    reported_by        INT          NOT NULL,
    assigned_to        INT          NULL,
    corrective_action  TEXT         NULL,
    resolution_notes   TEXT         NULL,
    reported_date      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    assigned_date      DATETIME     NULL,
    resolved_date      DATETIME     NULL,
    closed_date        DATETIME     NULL,
    CONSTRAINT pk_defects PRIMARY KEY (defect_id),
    CONSTRAINT ck_defects_severity
        CHECK (severity IN ('Critical', 'Major', 'Minor', 'Trivial')),
    CONSTRAINT fk_defects_execution FOREIGN KEY (execution_id)
        REFERENCES test_executions (execution_id) ON DELETE RESTRICT,
    CONSTRAINT fk_defects_priority FOREIGN KEY (priority_id)
        REFERENCES priorities (priority_id) ON DELETE RESTRICT,
    CONSTRAINT fk_defects_status FOREIGN KEY (status_id)
        REFERENCES statuses (status_id) ON DELETE RESTRICT,
    CONSTRAINT fk_defects_reported_by FOREIGN KEY (reported_by)
        REFERENCES users (user_id) ON DELETE RESTRICT,
    CONSTRAINT fk_defects_assigned_to FOREIGN KEY (assigned_to)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- Lookup values
-- ---------------------------------------------------------------

INSERT INTO roles (role_name, description) VALUES
    ('Administrator', 'Maintains users, roles, access, and test environments'),
    ('Test Manager', 'Creates projects, assigns responsibilities, monitors progress, and generates reports'),
    ('Tester', 'Maintains test cases, records executions and results, and reports defects'),
    ('Developer', 'Investigates assigned defects and records resolution progress');

INSERT INTO priorities (priority_name, sort_order) VALUES
    ('Low', 1),
    ('Medium', 2),
    ('High', 3),
    ('Critical', 4);

INSERT INTO statuses (category, status_name) VALUES
    ('PROJECT', 'Planned'),
    ('PROJECT', 'Active'),
    ('PROJECT', 'On Hold'),
    ('PROJECT', 'Completed'),
    ('TEST_CASE', 'Draft'),
    ('TEST_CASE', 'Active'),
    ('TEST_CASE', 'Inactive'),
    ('RESULT', 'Passed'),
    ('RESULT', 'Failed'),
    ('RESULT', 'Blocked'),
    ('RESULT', 'Skipped'),
    ('DEFECT', 'Open'),
    ('DEFECT', 'Assigned'),
    ('DEFECT', 'In Progress'),
    ('DEFECT', 'Resolved'),
    ('DEFECT', 'Closed'),
    ('DEFECT', 'Reopened');

-- ---------------------------------------------------------------
-- Sprint 3 and Sprint 5 indexes and database operations
-- ---------------------------------------------------------------

CREATE INDEX idx_projects_status ON projects (status_id);
CREATE INDEX idx_projects_created_by ON projects (created_by);
CREATE INDEX idx_project_assignments_user ON project_assignments (user_id);
CREATE INDEX idx_test_cases_project ON test_cases (project_id);
CREATE INDEX idx_test_cases_priority ON test_cases (priority_id);
CREATE INDEX idx_test_cases_status ON test_cases (status_id);
CREATE INDEX idx_test_cases_created_by ON test_cases (created_by);
CREATE INDEX idx_test_executions_test_case ON test_executions (test_case_id);
CREATE INDEX idx_test_executions_environment ON test_executions (environment_id);
CREATE INDEX idx_test_executions_executed_by ON test_executions (executed_by);
CREATE INDEX idx_test_executions_date ON test_executions (execution_date);
CREATE INDEX idx_test_results_status ON test_results (status_id);
CREATE INDEX idx_defects_execution ON defects (execution_id);
CREATE INDEX idx_defects_priority ON defects (priority_id);
CREATE INDEX idx_defects_status ON defects (status_id);
CREATE INDEX idx_defects_reported_by ON defects (reported_by);
CREATE INDEX idx_defects_assigned_to ON defects (assigned_to);

CREATE PROCEDURE sp_get_project_summary(IN p_project_id INT)
READS SQL DATA
SQL SECURITY INVOKER
SELECT
    p.project_id,
    p.project_name,
    s.status_name AS project_status,
    COUNT(DISTINCT tc.test_case_id) AS test_case_count,
    COUNT(DISTINCT te.execution_id) AS execution_count,
    SUM(CASE WHEN rs.status_name = 'Passed' THEN 1 ELSE 0 END) AS passed_count,
    SUM(CASE WHEN rs.status_name = 'Failed' THEN 1 ELSE 0 END) AS failed_count,
    SUM(CASE WHEN rs.status_name = 'Blocked' THEN 1 ELSE 0 END) AS blocked_count,
    SUM(CASE WHEN rs.status_name = 'Skipped' THEN 1 ELSE 0 END) AS skipped_count
FROM projects p
JOIN statuses s ON s.status_id = p.status_id
LEFT JOIN test_cases tc ON tc.project_id = p.project_id
LEFT JOIN test_executions te ON te.test_case_id = tc.test_case_id
LEFT JOIN test_results tr ON tr.execution_id = te.execution_id
LEFT JOIN statuses rs ON rs.status_id = tr.status_id
WHERE p.project_id = p_project_id
GROUP BY p.project_id, p.project_name, s.status_name;

CREATE PROCEDURE sp_get_failed_executions(IN p_project_id INT)
READS SQL DATA
SQL SECURITY INVOKER
SELECT
    te.execution_id,
    tc.case_code,
    tc.title AS test_case,
    env.environment_name,
    te.execution_date,
    tr.actual_result,
    CONCAT(u.first_name, ' ', u.last_name) AS executed_by
FROM projects p
JOIN test_cases tc ON tc.project_id = p.project_id
JOIN test_executions te ON te.test_case_id = tc.test_case_id
JOIN test_results tr ON tr.execution_id = te.execution_id
JOIN statuses rs ON rs.status_id = tr.status_id
JOIN test_environments env ON env.environment_id = te.environment_id
JOIN users u ON u.user_id = te.executed_by
WHERE p.project_id = p_project_id
  AND rs.status_name = 'Failed'
ORDER BY te.execution_date DESC, te.execution_id DESC;

CREATE PROCEDURE sp_deactivate_environment(IN p_environment_id INT)
MODIFIES SQL DATA
SQL SECURITY INVOKER
UPDATE test_environments
SET is_active = FALSE
WHERE environment_id = p_environment_id;

-- ---------------------------------------------------------------
-- Views (read-only summaries that the reports and the demo can query directly)
-- ---------------------------------------------------------------

CREATE VIEW vw_execution_history AS
SELECT
    te.execution_id,
    p.project_name,
    tc.case_code,
    tc.title AS test_case,
    env.environment_name,
    te.execution_date,
    rs.status_name AS result,
    CONCAT(u.first_name, ' ', u.last_name) AS executed_by
FROM test_executions te
JOIN test_cases tc ON tc.test_case_id = te.test_case_id
JOIN projects p ON p.project_id = tc.project_id
JOIN test_environments env ON env.environment_id = te.environment_id
JOIN users u ON u.user_id = te.executed_by
LEFT JOIN test_results tr ON tr.execution_id = te.execution_id
LEFT JOIN statuses rs ON rs.status_id = tr.status_id;

CREATE VIEW vw_failed_tests AS
SELECT
    te.execution_id,
    p.project_name,
    tc.case_code,
    tc.title AS test_case,
    env.environment_name,
    te.execution_date,
    tr.actual_result
FROM test_executions te
JOIN test_cases tc ON tc.test_case_id = te.test_case_id
JOIN projects p ON p.project_id = tc.project_id
JOIN test_environments env ON env.environment_id = te.environment_id
JOIN test_results tr ON tr.execution_id = te.execution_id
JOIN statuses rs ON rs.status_id = tr.status_id
WHERE rs.status_name = 'Failed';

CREATE VIEW vw_unresolved_defects AS
SELECT
    d.defect_id,
    d.title,
    d.severity,
    pr.priority_name,
    ds.status_name AS defect_status,
    CONCAT(a.first_name, ' ', a.last_name) AS assigned_to,
    d.reported_date
FROM defects d
JOIN priorities pr ON pr.priority_id = d.priority_id
JOIN statuses ds ON ds.status_id = d.status_id
LEFT JOIN users a ON a.user_id = d.assigned_to
WHERE ds.status_name NOT IN ('Resolved', 'Closed');

CREATE VIEW vw_project_status_summary AS
SELECT
    p.project_id,
    p.project_name,
    s.status_name AS project_status,
    COUNT(DISTINCT tc.test_case_id) AS test_case_count,
    COUNT(DISTINCT te.execution_id) AS execution_count,
    SUM(CASE WHEN rs.status_name = 'Passed' THEN 1 ELSE 0 END) AS passed_count,
    SUM(CASE WHEN rs.status_name = 'Failed' THEN 1 ELSE 0 END) AS failed_count
FROM projects p
JOIN statuses s ON s.status_id = p.status_id
LEFT JOIN test_cases tc ON tc.project_id = p.project_id
LEFT JOIN test_executions te ON te.test_case_id = tc.test_case_id
LEFT JOIN test_results tr ON tr.execution_id = te.execution_id
LEFT JOIN statuses rs ON rs.status_id = tr.status_id
GROUP BY p.project_id, p.project_name, s.status_name;
