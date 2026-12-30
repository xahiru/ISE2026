-- MediFlow MySQL 8 setup. Run ONCE as a MySQL administrator (root):
--   mysql -u root -p
-- then paste the statements below, replacing the two CHANGE_ME passwords.
-- DO NOT save real passwords in this file and do NOT commit it with real passwords.
-- This script only creates NEW objects; it does not touch any other database.

CREATE DATABASE IF NOT EXISTS mediflow
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS mediflow_test
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Application user: access to the development database only.
CREATE USER IF NOT EXISTS 'mediflow_app'@'localhost' IDENTIFIED BY 'CHANGE_ME_APP_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
  ON mediflow.* TO 'mediflow_app'@'localhost';

-- Test user: access to the test database only (tests create and drop tables there).
CREATE USER IF NOT EXISTS 'mediflow_test_user'@'localhost' IDENTIFIED BY 'CHANGE_ME_TEST_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
  ON mediflow_test.* TO 'mediflow_test_user'@'localhost';

FLUSH PRIVILEGES;

-- Verify:
--  SHOW DATABASES LIKE 'mediflow%';
--  SHOW GRANTS FOR 'mediflow_app'@'localhost';
