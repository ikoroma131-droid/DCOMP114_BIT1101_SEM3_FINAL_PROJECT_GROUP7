-- triggers.sql - Patient Records Management System
-- triggers
--
-- A TRIGGER runs a function automatically when a row is inserted,
-- updated or deleted. These triggers protect the data even if someone
-- changes it in pgAdmin instead of the app.
-- This file is safe to run again (DROP TRIGGER IF EXISTS first).
-- The app runs this file automatically when it starts.


-- 1. A visit date can't be in the future, or before the patient was born
--    (the same rule as MedicalRecord.is_valid_visit_date() in models.py)
CREATE OR REPLACE FUNCTION trg_check_visit_date()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_born DATE;
BEGIN
    IF NEW.visit_date > CURRENT_DATE THEN
        RAISE EXCEPTION 'The visit date % is in the future.', NEW.visit_date;
    END IF;
    SELECT date_of_birth INTO v_born FROM patients WHERE person_id = NEW.patient_id;
    IF NEW.visit_date < v_born THEN
        RAISE EXCEPTION 'The visit date % is before patient % was born (%).',
            NEW.visit_date, NEW.patient_id, v_born;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS records_check_visit_date ON medical_records;
CREATE TRIGGER records_check_visit_date
    BEFORE INSERT OR UPDATE ON medical_records
    FOR EACH ROW EXECUTE FUNCTION trg_check_visit_date();


-- 2. A doctor can only record a service from their own department
--    (a dentist can't write up an X-ray, for example)
CREATE OR REPLACE FUNCTION trg_check_doctor_department()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_doctor_department  VARCHAR;
    v_service_department VARCHAR;
BEGIN
    SELECT department_id INTO v_doctor_department
    FROM doctors WHERE person_id = NEW.doctor_id;
    SELECT department_id INTO v_service_department
    FROM services WHERE service_id = NEW.service_id;
    IF v_doctor_department <> v_service_department THEN
        RAISE EXCEPTION 'Doctor % works in %, but service % belongs to %.',
            NEW.doctor_id, v_doctor_department, NEW.service_id, v_service_department;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS records_check_doctor_department ON medical_records;
CREATE TRIGGER records_check_doctor_department
    BEFORE INSERT OR UPDATE ON medical_records
    FOR EACH ROW EXECUTE FUNCTION trg_check_doctor_department();


-- 3. Audit log: every time a medical record is added, changed or deleted,
--    a row is written to medical_records_audit (who, what and when)
CREATE TABLE IF NOT EXISTS medical_records_audit (
    audit_id       SERIAL        PRIMARY KEY,
    action         VARCHAR(10)   NOT NULL,          -- INSERT, UPDATE or DELETE
    record_id      VARCHAR(20)   NOT NULL,
    patient_id     VARCHAR(20)   NOT NULL,
    doctor_id      VARCHAR(20)   NOT NULL,
    old_diagnosis  VARCHAR(200),
    new_diagnosis  VARCHAR(200),
    changed_by     VARCHAR(100)  NOT NULL DEFAULT CURRENT_USER,
    changed_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE OR REPLACE FUNCTION trg_audit_records()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO medical_records_audit (action, record_id, patient_id, doctor_id,
                                           new_diagnosis)
        VALUES ('INSERT', NEW.record_id, NEW.patient_id, NEW.doctor_id, NEW.diagnosis);
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        -- only real changes are logged
        IF (NEW.diagnosis, NEW.notes, NEW.doctor_id, NEW.visit_date, NEW.service_id)
           IS DISTINCT FROM
           (OLD.diagnosis, OLD.notes, OLD.doctor_id, OLD.visit_date, OLD.service_id) THEN
            INSERT INTO medical_records_audit (action, record_id, patient_id, doctor_id,
                                               old_diagnosis, new_diagnosis)
            VALUES ('UPDATE', NEW.record_id, NEW.patient_id, NEW.doctor_id,
                    OLD.diagnosis, NEW.diagnosis);
        END IF;
        RETURN NEW;
    ELSE
        INSERT INTO medical_records_audit (action, record_id, patient_id, doctor_id,
                                           old_diagnosis)
        VALUES ('DELETE', OLD.record_id, OLD.patient_id, OLD.doctor_id, OLD.diagnosis);
        RETURN OLD;
    END IF;
END;
$$;

DROP TRIGGER IF EXISTS records_audit_log ON medical_records;
CREATE TRIGGER records_audit_log
    AFTER INSERT OR UPDATE OR DELETE ON medical_records
    FOR EACH ROW EXECUTE FUNCTION trg_audit_records();
