-- SathiPay local MySQL setup (MySQL 8.0+)
--
-- Run this as a MySQL administrator, for example:
--   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p
--
-- 1. Replace CHANGE_ME_SATHIPAY with a strong password of your own.
-- 2. Put the same value in DB_PASSWORD in .env.
-- 3. Run the statements below.
--
-- The native password plugin is used only for this local academic prototype
-- because Windows Application Control can block mysqlclient's compiled DLL and
-- PyMySQL's caching_sha2_password support needs an extra native dependency.
-- The app user is restricted to the two local databases.

CREATE DATABASE IF NOT EXISTS sathipay
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'sathipay_app'@'localhost'
    IDENTIFIED WITH mysql_native_password
    BY 'CHANGE_ME_SATHIPAY';

ALTER USER 'sathipay_app'@'localhost'
    IDENTIFIED WITH mysql_native_password
    BY 'CHANGE_ME_SATHIPAY';

GRANT ALL PRIVILEGES ON sathipay.*
    TO 'sathipay_app'@'localhost';

-- Django creates and removes test_sathipay automatically when tests run.
-- A database-level grant is enough; the test database does not need creating.
GRANT ALL PRIVILEGES ON test_sathipay.*
    TO 'sathipay_app'@'localhost';

FLUSH PRIVILEGES;
