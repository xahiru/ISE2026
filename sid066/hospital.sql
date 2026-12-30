-- Hospital E-R exercise: patients, doctors, and a log of tests/examinations

CREATE TABLE patient (
    patient_id  INT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    birth_date  DATE,
    phone       VARCHAR(20),
    address     VARCHAR(200)
);

CREATE TABLE doctor (
    doctor_id   INT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    specialty   VARCHAR(100),
    phone       VARCHAR(20)
);

-- One kind of test or examination (blood test, X-ray, ...)
CREATE TABLE test (
    test_id     INT PRIMARY KEY,
    test_name   VARCHAR(100) NOT NULL,
    description VARCHAR(200)
);

-- Many-to-many: a patient can see many doctors, a doctor has many patients
CREATE TABLE patient_doctor (
    patient_id  INT,
    doctor_id   INT,
    PRIMARY KEY (patient_id, doctor_id),
    FOREIGN KEY (patient_id) REFERENCES patient(patient_id),
    FOREIGN KEY (doctor_id)  REFERENCES doctor(doctor_id)
);

-- The log: every test done for a patient
CREATE TABLE test_log (
    log_id      INT PRIMARY KEY,
    patient_id  INT NOT NULL,
    test_id     INT NOT NULL,
    doctor_id   INT NOT NULL,
    test_date   DATE NOT NULL,
    result      VARCHAR(200),
    FOREIGN KEY (patient_id) REFERENCES patient(patient_id),
    FOREIGN KEY (test_id)    REFERENCES test(test_id),
    FOREIGN KEY (doctor_id)  REFERENCES doctor(doctor_id)
);
