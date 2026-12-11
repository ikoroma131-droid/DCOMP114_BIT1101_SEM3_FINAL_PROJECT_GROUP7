-- views.sql - Patient Records Management System
-- views
--
-- A VIEW is a saved SELECT query that you can use like a table.
-- It stores no data of its own, so it always shows the latest records.
-- Run functions.sql first: these views use fn_age() and fn_age_group().
-- The app runs this file automatically when it starts.


-- v_patient_records: every medical record with the patient, doctor,
-- service and department names joined in (the Patient Report page). Example:
--   SELECT * FROM v_patient_records WHERE patient_id = 'PAT001';
CREATE OR REPLACE VIEW v_patient_records AS
SELECT m.record_id,
       p.person_id                          AS patient_id,
       p.first_name || ' ' || p.last_name   AS patient_name,
       fn_age(p.date_of_birth, m.visit_date) AS age_at_visit,
       m.visit_date,
       s.service_id,
       s.name                               AS service_name,
       dp.name                              AS department,
       d.person_id                          AS doctor_id,
       'Dr. ' || d.first_name || ' ' || d.last_name AS doctor_name,
       m.diagnosis,
       m.notes,
       s.fee
FROM medical_records m
JOIN patients    p  ON p.person_id     = m.patient_id
JOIN services    s  ON s.service_id    = m.service_id
JOIN departments dp ON dp.department_id = s.department_id
JOIN doctors     d  ON d.person_id     = m.doctor_id;


-- v_patient_summary: one row per patient with their age, number of visits,
-- last visit and total fees (patients with no visits are kept). Example:
--   SELECT * FROM v_patient_summary ORDER BY total_fees DESC;
CREATE OR REPLACE VIEW v_patient_summary AS
SELECT p.person_id                          AS patient_id,
       p.first_name || ' ' || p.last_name   AS patient_name,
       p.gender,
       fn_age(p.date_of_birth)              AS age,
       fn_age_group(fn_age(p.date_of_birth)) AS age_group,
       p.blood_group,
       COUNT(m.record_id)                   AS visits,
       MAX(m.visit_date)                    AS last_visit,
       COALESCE(SUM(s.fee), 0)              AS total_fees
FROM patients p
LEFT JOIN medical_records m ON m.patient_id = p.person_id
LEFT JOIN services        s ON s.service_id = m.service_id
GROUP BY p.person_id, p.first_name, p.last_name, p.gender,
         p.date_of_birth, p.blood_group;


-- v_department_summary: one row per department with its doctors, services,
-- visits, patients and income. Example:
--   SELECT * FROM v_department_summary ORDER BY visits DESC;
CREATE OR REPLACE VIEW v_department_summary AS
SELECT dp.department_id,
       dp.name,
       dp.location,
       (SELECT COUNT(*) FROM doctors  d WHERE d.department_id = dp.department_id) AS doctors,
       (SELECT COUNT(*) FROM services s WHERE s.department_id = dp.department_id) AS services,
       COUNT(m.record_id)                   AS visits,
       COUNT(DISTINCT m.patient_id)         AS patients,
       COALESCE(SUM(s.fee), 0)              AS income
FROM departments dp
LEFT JOIN services        s ON s.department_id = dp.department_id
LEFT JOIN medical_records m ON m.service_id    = s.service_id
GROUP BY dp.department_id, dp.name, dp.location;


-- v_doctor_patients: which doctor has seen which patient, how often
-- and when last (used for Doctor logins). Example:
--   SELECT * FROM v_doctor_patients WHERE doctor_id = 'DOC001';
CREATE OR REPLACE VIEW v_doctor_patients AS
SELECT d.person_id                          AS doctor_id,
       'Dr. ' || d.first_name || ' ' || d.last_name AS doctor_name,
       dp.name                              AS department,
       p.person_id                          AS patient_id,
       p.first_name || ' ' || p.last_name   AS patient_name,
       COUNT(*)                             AS visits,
       MAX(m.visit_date)                    AS last_visit
FROM medical_records m
JOIN doctors     d  ON d.person_id      = m.doctor_id
JOIN departments dp ON dp.department_id = d.department_id
JOIN patients    p  ON p.person_id      = m.patient_id
GROUP BY d.person_id, d.first_name, d.last_name, dp.name,
         p.person_id, p.first_name, p.last_name;
