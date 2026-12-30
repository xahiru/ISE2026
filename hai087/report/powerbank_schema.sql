-- Power Bank Rental System - database schema (MySQL 8)
-- Student: HAIDARI ALI HUSSAIN (20243120087)

DROP DATABASE IF EXISTS powerbank_rental;
CREATE DATABASE powerbank_rental CHARACTER SET utf8mb4;
USE powerbank_rental;

-- FR1-FR3: accounts and roles
CREATE TABLE users (
    user_id         INT AUTO_INCREMENT PRIMARY KEY,
    full_name       VARCHAR(100) NOT NULL,
    email           VARCHAR(120) NOT NULL UNIQUE,
    phone           VARCHAR(20),
    password_hash   VARCHAR(255) NOT NULL,              -- NFR1: never plain text
    role            ENUM('user','admin') NOT NULL DEFAULT 'user',
    unpaid_balance  DECIMAL(8,2) NOT NULL DEFAULT 0.00, -- FR7, FR13
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- FR4, FR19: stations
CREATE TABLE stations (
    station_id   INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    area         VARCHAR(100) NOT NULL,                 -- FR5: search by area
    total_slots  INT NOT NULL CHECK (total_slots > 0),
    status       ENUM('active','inactive') NOT NULL DEFAULT 'active'
);

-- FR6, FR20: power banks (station_id is NULL while the bank is rented out)
CREATE TABLE power_banks (
    bank_id     INT AUTO_INCREMENT PRIMARY KEY,
    qr_code     VARCHAR(50) NOT NULL UNIQUE,
    station_id  INT NULL,
    status      ENUM('available','rented','faulty','maintenance','lost')
                NOT NULL DEFAULT 'available',
    FOREIGN KEY (station_id) REFERENCES stations(station_id)
);

-- FR8-FR18: rentals and fees
CREATE TABLE rentals (
    rental_id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id           INT NOT NULL,
    bank_id           INT NOT NULL,
    start_station_id  INT NOT NULL,
    end_station_id    INT NULL,
    start_time        DATETIME NOT NULL,
    end_time          DATETIME NULL,
    status            ENUM('active','overdue','payment_pending','completed','lost')
                      NOT NULL DEFAULT 'active',
    base_fee          DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    overdue_penalty   DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    compensation_fee  DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    penalty_applied   BOOLEAN NOT NULL DEFAULT FALSE,   -- penalty is charged only once
    FOREIGN KEY (user_id)          REFERENCES users(user_id),
    FOREIGN KEY (bank_id)          REFERENCES power_banks(bank_id),
    FOREIGN KEY (start_station_id) REFERENCES stations(station_id),
    FOREIGN KEY (end_station_id)   REFERENCES stations(station_id),
    INDEX idx_rentals_status (status),
    INDEX idx_rentals_user (user_id)
);

-- FR12-FR14: simulated payments
CREATE TABLE payments (
    payment_id  INT AUTO_INCREMENT PRIMARY KEY,
    rental_id   INT NOT NULL,
    amount      DECIMAL(8,2) NOT NULL,
    status      ENUM('approved','declined') NOT NULL,
    paid_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (rental_id) REFERENCES rentals(rental_id)
);

-- NFR12: every rental status change is recorded
CREATE TABLE rental_audit_log (
    log_id        INT AUTO_INCREMENT PRIMARY KEY,
    rental_id     INT NOT NULL,
    old_status    VARCHAR(20),
    new_status    VARCHAR(20) NOT NULL,
    changed_by    INT NULL,                              -- NULL = system/timer
    changed_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    note          VARCHAR(255),
    FOREIGN KEY (rental_id) REFERENCES rentals(rental_id),
    FOREIGN KEY (changed_by) REFERENCES users(user_id)
);

-- Sample data for testing (create real users through the app so passwords get hashed)
INSERT INTO stations (name, area, total_slots) VALUES
    ('Library Station',   'Campus North', 8),
    ('Canteen Station',   'Campus South', 6),
    ('Metro Exit A',      'Metro',        10);

INSERT INTO power_banks (qr_code, station_id, status) VALUES
    ('PB-0001', 1, 'available'),
    ('PB-0002', 1, 'available'),
    ('PB-0003', 2, 'available'),
    ('PB-0004', 3, 'available'),
    ('PB-0005', 3, 'faulty');
