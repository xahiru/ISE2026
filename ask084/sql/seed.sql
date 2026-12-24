-- Starting data that does not need password hashes.
-- Demo users are created by seed_users.py (hashes must be made by Python).

USE yunride;

-- Default fare settings (BR-01)
INSERT INTO fare_settings (base_fee, rate_per_km) VALUES (8.00, 2.30);

-- 8 preset places in Kunming (coordinates are approximate - verify on a map)
INSERT INTO places (name, lat, lng) VALUES
('Yunnan University, Chenggong Campus', 24.8248, 102.8500),
('Yunnan University, Main Campus',      25.0586, 102.7000),
('Kunming South Railway Station',       24.8886, 102.8606),
('Kunming Railway Station',             25.0147, 102.7195),
('Changshui Airport',                   25.1019, 102.9292),
('Green Lake Park',                     25.0467, 102.7022),
('Dounan Flower Market',                24.9150, 102.7580),
('Dianchi Haigeng Park',                24.9806, 102.6564);
