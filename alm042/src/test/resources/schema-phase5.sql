CREATE TABLE IF NOT EXISTS phase5_users (
    id BIGINT NOT NULL AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    role VARCHAR(30) NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_phase5_users_username (username),
    UNIQUE KEY uk_phase5_users_email (email)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS phase5_stations (
    id BIGINT NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    address VARCHAR(255) NOT NULL,
    capacity INT NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_phase5_stations_name (name)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS phase5_pricing_configs (
    id BIGINT NOT NULL AUTO_INCREMENT,
    base_price DECIMAL(10, 2) NOT NULL,
    base_duration_seconds INT NOT NULL,
    minimum_charge DECIMAL(10, 2) NOT NULL,
    minimum_charge_enabled BOOLEAN NOT NULL,
    currency VARCHAR(3) NOT NULL,
    rounding_mode VARCHAR(20) NOT NULL,
    active BOOLEAN NOT NULL,
    active_marker TINYINT GENERATED ALWAYS AS (CASE WHEN active = 1 THEN 1 ELSE NULL END) STORED,
    effective_from DATETIME(6) NOT NULL,
    effective_to DATETIME(6) NULL,
    created_by BIGINT NOT NULL,
    created_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_phase5_pricing_configs_single_active (active_marker),
    KEY idx_phase5_pricing_configs_active (active),
    KEY idx_phase5_pricing_configs_effective_from (effective_from),
    KEY idx_phase5_pricing_configs_created_by (created_by),
    CONSTRAINT fk_phase5_pricing_configs_created_by FOREIGN KEY (created_by)
        REFERENCES phase5_users (id) ON DELETE RESTRICT
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS phase5_bicycles (
    id BIGINT NOT NULL AUTO_INCREMENT,
    code VARCHAR(50) NOT NULL,
    model VARCHAR(100) NOT NULL,
    station_id BIGINT NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_phase5_bicycles_code (code),
    KEY idx_phase5_bicycles_station_status (station_id, status),
    CONSTRAINT fk_phase5_bicycles_station FOREIGN KEY (station_id)
        REFERENCES phase5_stations (id) ON DELETE RESTRICT
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS phase5_rentals (
    id BIGINT NOT NULL AUTO_INCREMENT,
    customer_id BIGINT NOT NULL,
    bicycle_id BIGINT NOT NULL,
    start_station_id BIGINT NOT NULL,
    end_station_id BIGINT NULL,
    start_time DATETIME(6) NOT NULL,
    end_time DATETIME(6) NULL,
    duration_minutes INT NULL,
    status VARCHAR(20) NOT NULL,
    total_fee DECIMAL(10, 2) NULL,
    pricing_config_id BIGINT NOT NULL,
    pricing_base_price DECIMAL(10, 2) NOT NULL,
    pricing_base_duration_seconds INT NOT NULL,
    pricing_minimum_charge DECIMAL(10, 2) NOT NULL,
    pricing_minimum_charge_enabled BOOLEAN NOT NULL,
    pricing_currency VARCHAR(3) NOT NULL,
    pricing_rounding_mode VARCHAR(20) NOT NULL,
    pricing_effective_from DATETIME(6) NOT NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    KEY idx_phase5_rentals_customer_status (customer_id, status),
    KEY idx_phase5_rentals_bicycle_status (bicycle_id, status),
    KEY idx_phase5_rentals_pricing_config (pricing_config_id),
    CONSTRAINT fk_phase5_rentals_customer FOREIGN KEY (customer_id)
        REFERENCES phase5_users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_phase5_rentals_bicycle FOREIGN KEY (bicycle_id)
        REFERENCES phase5_bicycles (id) ON DELETE RESTRICT,
    CONSTRAINT fk_phase5_rentals_start_station FOREIGN KEY (start_station_id)
        REFERENCES phase5_stations (id) ON DELETE RESTRICT,
    CONSTRAINT fk_phase5_rentals_end_station FOREIGN KEY (end_station_id)
        REFERENCES phase5_stations (id) ON DELETE RESTRICT,
    CONSTRAINT fk_phase5_rentals_pricing_config FOREIGN KEY (pricing_config_id)
        REFERENCES phase5_pricing_configs (id) ON DELETE RESTRICT
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS phase5_payments (
    id BIGINT NOT NULL AUTO_INCREMENT,
    rental_id BIGINT NOT NULL,
    customer_id BIGINT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    method VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    paid_at DATETIME(6) NOT NULL,
    created_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_phase5_payments_rental (rental_id),
    KEY idx_phase5_payments_customer (customer_id),
    CONSTRAINT fk_phase5_payments_rental FOREIGN KEY (rental_id)
        REFERENCES phase5_rentals (id) ON DELETE RESTRICT,
    CONSTRAINT fk_phase5_payments_customer FOREIGN KEY (customer_id)
        REFERENCES phase5_users (id) ON DELETE RESTRICT
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS phase5_maintenance_tasks (
    id BIGINT NOT NULL AUTO_INCREMENT,
    bicycle_id BIGINT NOT NULL,
    assigned_staff_id BIGINT NULL,
    reported_by_id BIGINT NOT NULL,
    description TEXT NOT NULL,
    priority VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    resolution_notes TEXT NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    resolved_at DATETIME(6) NULL,
    PRIMARY KEY (id),
    KEY idx_phase5_maintenance_staff_status (assigned_staff_id, status),
    KEY idx_phase5_maintenance_bicycle_status (bicycle_id, status),
    CONSTRAINT fk_phase5_maintenance_bicycle FOREIGN KEY (bicycle_id)
        REFERENCES phase5_bicycles (id) ON DELETE RESTRICT,
    CONSTRAINT fk_phase5_maintenance_assigned_staff FOREIGN KEY (assigned_staff_id)
        REFERENCES phase5_users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_phase5_maintenance_reported_by FOREIGN KEY (reported_by_id)
        REFERENCES phase5_users (id) ON DELETE RESTRICT
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;
