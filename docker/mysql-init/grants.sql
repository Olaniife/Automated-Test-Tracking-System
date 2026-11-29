-- The tests rebuild the automated_test_tracking_test database, so the app user
-- needs rights on it as well as on the main database.
GRANT ALL PRIVILEGES ON `automated_test_tracking_test`.* TO 'att_app'@'%';
GRANT ALL PRIVILEGES ON `automated_test_tracking`.* TO 'att_app'@'%';
-- Needed so tests can DROP/CREATE the test database.
GRANT CREATE, DROP ON *.* TO 'att_app'@'%';
FLUSH PRIVILEGES;
