-- Allow registration with either email or ID.
ALTER TABLE labreserve_academic.users
    MODIFY COLUMN university_id VARCHAR(40) NULL,
    MODIFY COLUMN email VARCHAR(160) NULL,
    ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT FALSE,
    ADD CONSTRAINT chk_users_identity
        CHECK (email IS NOT NULL OR university_id IS NOT NULL);