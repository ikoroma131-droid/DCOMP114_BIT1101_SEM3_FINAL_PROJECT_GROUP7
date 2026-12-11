-- schema.sql - Patient Records Management System
-- PostgreSQL tables
--
-- One table for each class in models.py. Column names match the
-- attribute names in the classes.
--
-- How to use: create a database called patient_records_db in pgAdmin,
-- then run this file in its Query Tool. The app also runs it
-- automatically when it starts. "IF NOT EXISTS" means running it
-- again is safe: existing tables and data are kept.
--
-- The functions, views, indexes and triggers are in the database folder
-- (the app runs those files too).


-- ---------- Departments (class Department) ----------
CREATE TABLE IF NOT EXISTS departments (
    department_id  VARCHAR(10)  PRIMARY KEY
                   CHECK (department_id ~ '^DEP[0-9]{3}$'),
    name           VARCHAR(100) NOT NULL UNIQUE,
    location       VARCHAR(100) NOT NULL,
    phone          VARCHAR(20)  NOT NULL
);

-- ---------- Doctors (class Doctor) ----------
-- Every doctor works in one department.
CREATE TABLE IF NOT EXISTS doctors (
    person_id       VARCHAR(20)  PRIMARY KEY,
    first_name      VARCHAR(50)  NOT NULL,
    last_name       VARCHAR(50)  NOT NULL,
    email           VARCHAR(100) NOT NULL,
    phone           VARCHAR(20)  NOT NULL,
    specialisation  VARCHAR(100) NOT NULL,
    department_id   VARCHAR(10)  NOT NULL REFERENCES departments (department_id) ON DELETE RESTRICT
);

-- ---------- Patients (class Patient) ----------
CREATE TABLE IF NOT EXISTS patients (
    person_id      VARCHAR(20)  PRIMARY KEY,
    first_name     VARCHAR(50)  NOT NULL,
    last_name      VARCHAR(50)  NOT NULL,
    email          VARCHAR(100) NOT NULL,
    phone          VARCHAR(20)  NOT NULL,
    gender         VARCHAR(10)  NOT NULL CHECK (gender IN ('Male', 'Female')),
    date_of_birth  DATE         NOT NULL CHECK (date_of_birth <= CURRENT_DATE),
    blood_group    VARCHAR(3)   NOT NULL
                   CHECK (blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')),
    address        VARCHAR(200) NOT NULL
);

-- ---------- Services (class Service) ----------
-- A service the hospital offers (a consultation, a test, a scan...),
-- the department that provides it and its fee in Leones.
CREATE TABLE IF NOT EXISTS services (
    service_id     VARCHAR(20)   PRIMARY KEY,
    name           VARCHAR(100)  NOT NULL,
    department_id  VARCHAR(10)   NOT NULL REFERENCES departments (department_id) ON DELETE RESTRICT,
    fee            NUMERIC(10, 2) NOT NULL CHECK (fee >= 0)
);

-- ---------- Medical records (class MedicalRecord) ----------
-- Links one patient to one service on one day, written by one doctor.
-- A patient can only have each service once on the same day (the UNIQUE rule).
CREATE TABLE IF NOT EXISTS medical_records (
    record_id   VARCHAR(20)  PRIMARY KEY,
    patient_id  VARCHAR(20)  NOT NULL REFERENCES patients (person_id) ON DELETE RESTRICT,
    service_id  VARCHAR(20)  NOT NULL REFERENCES services (service_id) ON DELETE RESTRICT,
    doctor_id   VARCHAR(20)  NOT NULL REFERENCES doctors (person_id) ON DELETE RESTRICT,
    visit_date  DATE         NOT NULL,
    diagnosis   VARCHAR(200) NOT NULL CHECK (diagnosis <> ''),
    notes       VARCHAR(500) NOT NULL DEFAULT '',
    CONSTRAINT one_service_per_patient_per_day UNIQUE (patient_id, service_id, visit_date)
);

-- ---------- Users (class User in auth.py) ----------
-- Accounts that can log in. The password itself is never stored: only a
-- PBKDF2-SHA256 hash and the random salt used to make it.
-- role:      Admin and Staff manage records; Doctors write their own
--            patients' records; Patients only see their own records.
-- linked_id: for a Patient account, their patient ID; for a Doctor, their staff ID.
-- avatar:    the profile picture (a PNG image), or empty.
CREATE TABLE IF NOT EXISTS users (
    username       VARCHAR(30)  PRIMARY KEY CHECK (username ~ '^[a-z0-9_.]{3,30}$'),
    full_name      VARCHAR(100) NOT NULL,
    email          VARCHAR(100) NOT NULL UNIQUE,
    password_hash  CHAR(64)     NOT NULL,
    salt           CHAR(32)     NOT NULL,
    role           VARCHAR(10)  NOT NULL DEFAULT 'Staff'
                   CHECK (role IN ('Admin', 'Staff', 'Doctor', 'Patient')),
    linked_id      VARCHAR(20),
    avatar         BYTEA,
    created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- One account per patient or doctor record
CREATE UNIQUE INDEX IF NOT EXISTS users_linked_id_key ON users (linked_id)
    WHERE linked_id IS NOT NULL;

-- ---------- App settings (class AppSettings in settings.py) ----------
-- Hospital name, theme and the logo, set by the Admin on the Settings page.
CREATE TABLE IF NOT EXISTS app_settings (
    setting_key   VARCHAR(50) PRIMARY KEY,
    text_value    TEXT,
    binary_value  BYTEA
);
