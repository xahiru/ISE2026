SET @ddl = IF(
    EXISTS(
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'labreserve_academic'
        AND table_name = 'reservations'
        AND column_name = 'completed_at'
    ),
    'SELECT 1',
    'ALTER TABLE reservations ADD COLUMN completed_at DATETIME NULL'
);

PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SHOW COLUMNS FROM reservations LIKE 'completed_at';
