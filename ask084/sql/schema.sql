-- YunRide database schema (MySQL 8.0.16+)
-- Run this file once to create all tables.

USE yunride;

-- Drop in reverse order so the script can be re-run during development
DROP TABLE IF EXISTS driver_earnings;
DROP TABLE IF EXISTS ratings;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS ride_offers;
DROP TABLE IF EXISTS ride_status_log;
DROP TABLE IF EXISTS rides;
DROP TABLE IF EXISTS fare_settings;
DROP TABLE IF EXISTS places;
DROP TABLE IF EXISTS drivers;
DROP TABLE IF EXISTS users;

-- 1. All people who can log in (FR-01, FR-02, FR-03)
CREATE TABLE users (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    role            ENUM('PASSENGER','DRIVER','ADMIN') NOT NULL,
    name            VARCHAR(80)  NOT NULL,
    phone           CHAR(11)     NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    account_status  ENUM('ACTIVE','SUSPENDED') NOT NULL DEFAULT 'ACTIVE',
    failed_attempts INT NOT NULL DEFAULT 0,
    locked_until    DATETIME NULL,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (CHAR_LENGTH(phone) = 11)
);

-- 2. Extra data for users whose role is DRIVER (FR-01, FR-13, FR-20)
CREATE TABLE drivers (
    user_id         INT PRIMARY KEY,
    vehicle_plate   VARCHAR(12) NOT NULL,
    vehicle_model   VARCHAR(50) NOT NULL,
    approval_status ENUM('PENDING','APPROVED','REJECTED') NOT NULL DEFAULT 'PENDING',
    driver_status   ENUM('OFFLINE','ONLINE_AVAILABLE','ON_TRIP') NOT NULL DEFAULT 'OFFLINE',
    current_lat     DECIMAL(9,6) NULL,
    current_lng     DECIMAL(9,6) NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- 3. Eight preset Kunming places (FR-04)
CREATE TABLE places (
    id   INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    lat  DECIMAL(9,6) NOT NULL,
    lng  DECIMAL(9,6) NOT NULL
);

-- 4. Fare settings; the newest row is the current one (FR-22, BR-01)
CREATE TABLE fare_settings (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    base_fee    DECIMAL(8,2) NOT NULL,
    rate_per_km DECIMAL(8,2) NOT NULL,
    updated_by  INT NULL,
    updated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (updated_by) REFERENCES users(id),
    CHECK (base_fee >= 0 AND rate_per_km > 0)
);

-- 5. Rides: the main table
CREATE TABLE rides (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    passenger_id      INT NOT NULL,
    driver_id         INT NULL,
    pickup_name       VARCHAR(80) NOT NULL,
    pickup_lat        DECIMAL(9,6) NOT NULL,
    pickup_lng        DECIMAL(9,6) NOT NULL,
    dest_name         VARCHAR(80) NOT NULL,
    dest_lat          DECIMAL(9,6) NOT NULL,
    dest_lng          DECIMAL(9,6) NOT NULL,
    distance_km       DECIMAL(7,2) NOT NULL,
    base_fee_used     DECIMAL(8,2) NOT NULL,
    rate_used         DECIMAL(8,2) NOT NULL,
    estimated_fare    DECIMAL(8,2) NOT NULL,
    final_fare        DECIMAL(8,2) NULL,
    status            ENUM('REQUESTED','MATCHED','DRIVER_ARRIVING','IN_PROGRESS',
                           'COMPLETED','CANCELLED') NOT NULL DEFAULT 'REQUESTED',
    cancel_reason     ENUM('NO_DRIVER_AVAILABLE','PASSENGER_CANCELLED') NULL,
    cancellation_fee  DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    payment_status    ENUM('UNPAID','PAID','PAYMENT_FAILED') NOT NULL DEFAULT 'UNPAID',
    offers_made       INT NOT NULL DEFAULT 0,
    requested_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    matched_at        DATETIME NULL,
    started_at        DATETIME NULL,
    completed_at      DATETIME NULL,
    FOREIGN KEY (passenger_id) REFERENCES users(id),
    FOREIGN KEY (driver_id)    REFERENCES drivers(user_id)
);

-- 6. Every status change with a timestamp (FR-23)
CREATE TABLE ride_status_log (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    ride_id    INT NOT NULL,
    old_status VARCHAR(20) NULL,
    new_status VARCHAR(20) NOT NULL,
    changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ride_id) REFERENCES rides(id)
);

-- 7. One row per offer sent to a driver (BR-03, BR-04, FR-15)
CREATE TABLE ride_offers (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    ride_id    INT NOT NULL,
    driver_id  INT NOT NULL,
    offered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    response   ENUM('PENDING','ACCEPTED','REJECTED','TIMEOUT') NOT NULL DEFAULT 'PENDING',
    UNIQUE (ride_id, driver_id),
    FOREIGN KEY (ride_id)   REFERENCES rides(id),
    FOREIGN KEY (driver_id) REFERENCES drivers(user_id)
);

-- 8. Payment attempts (FR-10, BR-07, NFR-10)
CREATE TABLE payments (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    ride_id    INT NOT NULL,
    attempt_no INT NOT NULL,
    amount     DECIMAL(8,2) NOT NULL,
    result     ENUM('SUCCESS','FAILED') NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (ride_id, attempt_no),
    FOREIGN KEY (ride_id) REFERENCES rides(id),
    CHECK (attempt_no BETWEEN 1 AND 3)
);

-- 9. One rating per ride, 1 to 5 (FR-11, BR-08)
CREATE TABLE ratings (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    ride_id      INT NOT NULL UNIQUE,
    passenger_id INT NOT NULL,
    driver_id    INT NOT NULL,
    stars        INT NOT NULL,
    created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ride_id)      REFERENCES rides(id),
    FOREIGN KEY (passenger_id) REFERENCES users(id),
    FOREIGN KEY (driver_id)    REFERENCES drivers(user_id),
    CHECK (stars BETWEEN 1 AND 5)
);

-- 10. Driver earnings: 80% of the fare (FR-18, BR-06)
CREATE TABLE driver_earnings (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    ride_id    INT NOT NULL UNIQUE,
    driver_id  INT NOT NULL,
    amount     DECIMAL(8,2) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ride_id)   REFERENCES rides(id),
    FOREIGN KEY (driver_id) REFERENCES drivers(user_id)
);
