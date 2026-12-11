-- functions.sql - Patient Records Management System
-- functions and stored procedures
--
-- A FUNCTION calculates something and returns a value, so it can be used
-- inside a SELECT. A PROCEDURE carries out a job (for example saving a
-- medical record) and is started with CALL.
-- "CREATE OR REPLACE" means this file is safe to run again.
-- The app runs this file automatically when it starts.


-- fn_age: a person's age in whole years on a given day (today if left out)
-- Example: SELECT fn_age('1990-05-14', '2026-12-10');   -->  36
CREATE OR REPLACE FUNCTION fn_age(p_date_of_birth DATE, p_on DATE DEFAULT CURRENT_DATE)
RETURNS INTEGER
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT EXTRACT(YEAR FROM AGE(p_on, p_date_of_birth))::INTEGER;
$$;


-- fn_age_group: the age group used in the reports
-- Example: SELECT fn_age_group(8);   -->  'Child (0-12)'
CREATE OR REPLACE FUNCTION fn_age_group(p_age INTEGER)
RETURNS VARCHAR
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT CASE
               WHEN p_age < 13 THEN 'Child (0-12)'
               WHEN p_age < 18 THEN 'Teen (13-17)'
               WHEN p_age < 60 THEN 'Adult (18-59)'
               ELSE 'Senior (60+)'
           END;
$$;


-- fn_patient_total_fees: what one patient has been charged for all their visits (Le)
-- Example: SELECT fn_patient_total_fees('PAT001');
CREATE OR REPLACE FUNCTION fn_patient_total_fees(p_patient_id VARCHAR)
RETURNS NUMERIC
LANGUAGE sql
STABLE
AS $$
    SELECT COALESCE(SUM(s.fee), 0)
    FROM medical_records m
    JOIN services s ON s.service_id = m.service_id
    WHERE m.patient_id = p_patient_id;
$$;


-- fn_doctor_patient_count: how many different patients a doctor has seen
-- Example: SELECT fn_doctor_patient_count('DOC001');
CREATE OR REPLACE FUNCTION fn_doctor_patient_count(p_doctor_id VARCHAR)
RETURNS INTEGER
LANGUAGE sql
STABLE
AS $$
    SELECT COUNT(DISTINCT patient_id)::INTEGER
    FROM medical_records
    WHERE doctor_id = p_doctor_id;
$$;


-- sp_record_visit: save a medical record. Adds a new record, or updates the
-- diagnosis and notes if the patient already had that service that day.
-- It checks the patient, service and doctor exist before saving.
-- Example: CALL sp_record_visit('REC900', 'PAT001', 'SRV001', 'DOC001',
--                               '2026-12-01', 'Malaria', 'Prescribed ACT');
CREATE OR REPLACE PROCEDURE sp_record_visit(p_record_id VARCHAR, p_patient_id VARCHAR,
                                            p_service_id VARCHAR, p_doctor_id VARCHAR,
                                            p_visit_date DATE, p_diagnosis VARCHAR,
                                            p_notes VARCHAR DEFAULT '')
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM patients WHERE person_id = p_patient_id) THEN
        RAISE EXCEPTION 'No patient with ID %.', p_patient_id;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM services WHERE service_id = p_service_id) THEN
        RAISE EXCEPTION 'No service with ID %.', p_service_id;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM doctors WHERE person_id = p_doctor_id) THEN
        RAISE EXCEPTION 'No doctor with ID %.', p_doctor_id;
    END IF;

    INSERT INTO medical_records (record_id, patient_id, service_id, doctor_id,
                                 visit_date, diagnosis, notes)
    VALUES (p_record_id, p_patient_id, p_service_id, p_doctor_id,
            p_visit_date, p_diagnosis, COALESCE(p_notes, ''))
    ON CONFLICT (patient_id, service_id, visit_date)
        DO UPDATE SET diagnosis = EXCLUDED.diagnosis,
                      notes     = EXCLUDED.notes,
                      doctor_id = EXCLUDED.doctor_id;
END;
$$;


-- sp_delete_patient: remove a patient together with their medical records
-- and their login account. Everything happens in one transaction, so either
-- all of it is deleted or (if anything fails) none of it is.
-- Example: CALL sp_delete_patient('PAT999');
CREATE OR REPLACE PROCEDURE sp_delete_patient(p_patient_id VARCHAR)
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM patients WHERE person_id = p_patient_id) THEN
        RAISE EXCEPTION 'No patient with ID %.', p_patient_id;
    END IF;
    DELETE FROM medical_records WHERE patient_id = p_patient_id;
    DELETE FROM users    WHERE linked_id = p_patient_id AND role = 'Patient';
    DELETE FROM patients WHERE person_id = p_patient_id;
END;
$$;
