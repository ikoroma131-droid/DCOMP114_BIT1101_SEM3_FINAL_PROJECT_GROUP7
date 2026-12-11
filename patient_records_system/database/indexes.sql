-- indexes.sql - Patient Records Management System
-- indexes
--
-- An INDEX works like the index at the back of a book: PostgreSQL can
-- jump straight to the matching rows instead of reading the whole table.
-- Primary keys and UNIQUE rules get an index automatically, so these
-- cover the other columns the app searches and joins on most.
-- "IF NOT EXISTS" makes this file safe to run again.
-- The app runs this file automatically when it starts.


-- Finding all the records a doctor wrote (used for Doctor logins)
-- (medical_records(patient_id) is already covered by the UNIQUE rule
--  one_service_per_patient_per_day, which starts with patient_id)
CREATE INDEX IF NOT EXISTS idx_records_doctor ON medical_records (doctor_id);

-- Finding all the visits for one service
CREATE INDEX IF NOT EXISTS idx_records_service ON medical_records (service_id);

-- Listing visits by date (newest first on the Medical Records page and the
-- dashboard chart)
CREATE INDEX IF NOT EXISTS idx_records_visit_date ON medical_records (visit_date);

-- Searching patients by name, whatever the capital letters
CREATE INDEX IF NOT EXISTS idx_patients_name ON patients (LOWER(last_name), LOWER(first_name));

-- Matching a patient's email when they sign up
CREATE INDEX IF NOT EXISTS idx_patients_email ON patients (LOWER(email));
