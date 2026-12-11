-- transactions.sql - Patient Records Management System
-- transactions (BEGIN, COMMIT, ROLLBACK)
--
-- A TRANSACTION groups several changes so they succeed or fail together.
--   BEGIN     starts the group
--   COMMIT    saves every change in the group
--   ROLLBACK  cancels every change in the group
--   SAVEPOINT marks a point you can roll back to without losing everything
--
-- Run each demo on its own in pgAdmin's Query Tool (highlight it, press F5)
-- and look at the SELECT results. The last demo removes the test patient,
-- so the database ends the way it started.
--
-- The app uses transactions too: in database.py, "with self.__connection:"
-- runs BEGIN before a change, COMMIT if it works and ROLLBACK if it fails.


-- Demo 1: COMMIT - register a new patient and their first visit together
BEGIN;
INSERT INTO patients (person_id, first_name, last_name, email, phone,
                      gender, date_of_birth, blood_group, address)
VALUES ('PAT999', 'Test', 'Patient', 'test.patient@example.com', '+232 76 999 999',
        'Female', '1995-03-15', 'O+', '1 Test Street, Lumley, Freetown');
INSERT INTO medical_records (record_id, patient_id, service_id, doctor_id,
                             visit_date, diagnosis, notes)
VALUES ('REC900', 'PAT999', 'SRV001', 'DOC001', '2026-11-30', 'Malaria', 'Prescribed ACT');
COMMIT;

SELECT patient_name, service_name, diagnosis
FROM v_patient_records WHERE patient_id = 'PAT999';           -- 1 row: it was saved


-- Demo 2: ROLLBACK - change a diagnosis, then change our mind
BEGIN;
UPDATE medical_records SET diagnosis = 'Typhoid fever' WHERE record_id = 'REC900';
SELECT diagnosis FROM medical_records WHERE record_id = 'REC900';  -- Typhoid fever inside the transaction
ROLLBACK;

SELECT diagnosis FROM medical_records WHERE record_id = 'REC900';  -- back to Malaria: nothing was saved


-- Demo 3: an error cancels the whole transaction
-- The trigger records_check_visit_date refuses a date in the future.
-- Run the BEGIN and the two UPDATEs: the second one gives an ERROR.
-- After an error PostgreSQL refuses everything until the transaction ends,
-- so then run ROLLBACK. The first UPDATE is undone as well.
BEGIN;
UPDATE medical_records SET notes = 'Changed notes' WHERE record_id = 'REC900';
UPDATE medical_records SET visit_date = CURRENT_DATE + 30 WHERE record_id = 'REC900';  -- ERROR from the trigger
ROLLBACK;

SELECT notes, visit_date FROM medical_records WHERE record_id = 'REC900';  -- unchanged


-- Demo 4: SAVEPOINT - keep the first change, undo only the second
BEGIN;
UPDATE medical_records SET notes = 'Prescribed ACT, review in 1 week'
WHERE record_id = 'REC900';                                          -- keep this
SAVEPOINT before_second_change;
UPDATE medical_records SET diagnosis = 'Wrong diagnosis' WHERE record_id = 'REC900';  -- a mistake
ROLLBACK TO SAVEPOINT before_second_change;
COMMIT;

SELECT diagnosis, notes FROM medical_records WHERE record_id = 'REC900';
                                         -- Malaria, Prescribed ACT, review in 1 week


-- Every change above was written to the audit log by a trigger
SELECT action, record_id, old_diagnosis, new_diagnosis, changed_at
FROM medical_records_audit WHERE record_id = 'REC900' ORDER BY audit_id;


-- Demo 5: a stored procedure runs as one transaction
-- sp_delete_patient removes the records and the patient together
CALL sp_delete_patient('PAT999');

SELECT COUNT(*) AS test_patient_left
FROM patients WHERE person_id = 'PAT999';                      -- 0
