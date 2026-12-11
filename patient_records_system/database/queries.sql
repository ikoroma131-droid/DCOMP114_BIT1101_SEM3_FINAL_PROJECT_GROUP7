-- queries.sql - Patient Records Management System
-- The SQL queries we run during the presentation
--
-- Run one query at a time in pgAdmin's Query Tool: highlight it, press F5.
-- Text goes in 'single quotes'. % in LIKE / ILIKE means "anything here".
-- Section 2 changes data, then puts it back, so the database is left as it was.


-- 1. READ (SELECT): look at the data

-- Every row in each table
SELECT * FROM departments     ORDER BY department_id;
SELECT * FROM doctors         ORDER BY person_id;
SELECT * FROM patients        ORDER BY person_id;
SELECT * FROM services        ORDER BY service_id;
SELECT * FROM medical_records ORDER BY record_id;
SELECT username, full_name, email, role, linked_id FROM users ORDER BY username;

-- How many rows each table has (the dashboard summary cards)
SELECT (SELECT COUNT(*) FROM patients)        AS patients,
       (SELECT COUNT(*) FROM doctors)         AS doctors,
       (SELECT COUNT(*) FROM departments)     AS departments,
       (SELECT COUNT(*) FROM services)        AS services,
       (SELECT COUNT(*) FROM medical_records) AS medical_records;

-- Search a patient by ID, or by part of the name (the same search as the app)
SELECT * FROM patients WHERE person_id = 'PAT001';
SELECT * FROM patients
WHERE first_name ILIKE '%isatu%' OR last_name ILIKE '%isatu%';

-- Female patients with blood group O+, A to Z by surname
SELECT person_id, first_name, last_name, phone
FROM patients WHERE gender = 'Female' AND blood_group = 'O+'
ORDER BY last_name, first_name;

-- Doctors with the name of their department (INNER JOIN)
SELECT d.person_id, 'Dr. ' || d.first_name || ' ' || d.last_name AS doctor,
       d.specialisation, dp.name AS department
FROM doctors d
JOIN departments dp ON dp.department_id = d.department_id
ORDER BY dp.name, d.last_name;

-- Patients who have never visited (LEFT JOIN keeps them)
SELECT p.person_id, p.first_name, p.last_name
FROM patients p
LEFT JOIN medical_records m ON m.patient_id = p.person_id
WHERE m.record_id IS NULL;

-- One patient's medical history (the data behind the Patient Report)
SELECT m.visit_date, s.name AS service, 'Dr. ' || d.last_name AS doctor,
       m.diagnosis, m.notes, s.fee
FROM medical_records m
JOIN services s ON s.service_id = m.service_id
JOIN doctors  d ON d.person_id  = m.doctor_id
WHERE m.patient_id = 'PAT001'
ORDER BY m.visit_date;

-- The most common diagnoses (the dashboard list; GROUP BY + aggregate)
SELECT diagnosis, COUNT(*) AS cases
FROM medical_records
GROUP BY diagnosis
ORDER BY cases DESC, diagnosis
LIMIT 10;

-- Visits per month (the data behind the dashboard bar chart)
SELECT TO_CHAR(visit_date, 'YYYY-MM') AS month, COUNT(*) AS visits
FROM medical_records
GROUP BY month
ORDER BY month;

-- Departments that saw more than 20 different patients (HAVING filters groups)
SELECT dp.name, COUNT(DISTINCT m.patient_id) AS patients
FROM medical_records m
JOIN services    s  ON s.service_id     = m.service_id
JOIN departments dp ON dp.department_id = s.department_id
GROUP BY dp.name
HAVING COUNT(DISTINCT m.patient_id) > 20
ORDER BY patients DESC;

-- Patients whose total fees are above the average patient's (subquery)
SELECT patient_id, patient_name, total_fees
FROM v_patient_summary
WHERE total_fees > (SELECT AVG(total_fees) FROM v_patient_summary)
ORDER BY total_fees DESC;

-- Patients who have tested positive for malaria at least once (EXISTS)
SELECT p.person_id, p.first_name, p.last_name
FROM patients p
WHERE EXISTS (SELECT 1 FROM medical_records m
              WHERE m.patient_id = p.person_id AND m.diagnosis = 'Malaria positive')
ORDER BY p.last_name;


-- 2. CREATE, UPDATE, DELETE: change data (the app's Add, Update and Delete)

-- Add (INSERT)
INSERT INTO services (service_id, name, department_id, fee)
VALUES ('SRV099', 'Blood sugar test', 'DEP004', 60);

-- Change (UPDATE)
UPDATE services SET fee = 70 WHERE service_id = 'SRV099';
SELECT * FROM services WHERE service_id = 'SRV099';

-- Remove (DELETE)
DELETE FROM services WHERE service_id = 'SRV099';

-- The constraints refuse bad data (each of these gives an ERROR on purpose)
INSERT INTO patients VALUES ('PAT998', 'Bad', 'Blood', 'bad@example.com', '+232 76 000 000',
                             'Male', '1990-01-01', 'C+', 'Freetown');
                                                          -- blood group must be a real one (CHECK)
INSERT INTO departments VALUES ('D1', 'Bad code', 'Nowhere', '000');
                                                          -- code must be DEP + 3 digits (CHECK)
INSERT INTO medical_records VALUES ('REC998', 'PAT001', 'SRV012', 'DOC010',
                                    '2026-01-10', 'Copy', '');
                                                          -- same service, same patient, same day (UNIQUE)
DELETE FROM patients WHERE person_id = 'PAT001';
                                                          -- still has records (FOREIGN KEY)


-- 3. VIEWS (database/views.sql)

SELECT * FROM v_patient_records    WHERE patient_id = 'PAT001' ORDER BY visit_date;
SELECT * FROM v_patient_summary    ORDER BY visits DESC, total_fees DESC;
SELECT * FROM v_department_summary ORDER BY visits DESC;
SELECT * FROM v_doctor_patients    WHERE doctor_id = 'DOC001' ORDER BY last_visit DESC;


-- 4. FUNCTIONS AND STORED PROCEDURES (database/functions.sql)

SELECT fn_age('1990-05-14', '2026-12-10');            -- 36
SELECT fn_age_group(8);                               -- Child (0-12)
SELECT fn_patient_total_fees('PAT001');               -- 1455.00
SELECT fn_doctor_patient_count('DOC001');

-- Patients by age group (a function inside GROUP BY)
SELECT fn_age_group(fn_age(date_of_birth)) AS age_group, COUNT(*) AS patients
FROM patients
GROUP BY age_group
ORDER BY age_group;

-- Save a visit with the procedure, look at it, then remove it again
CALL sp_record_visit('REC901', 'PAT001', 'SRV001', 'DOC001',
                     '2026-12-01', 'Malaria', 'Prescribed ACT');
SELECT * FROM v_patient_records WHERE record_id = 'REC901';
DELETE FROM medical_records WHERE record_id = 'REC901';


-- 5. TRIGGERS (database/triggers.sql)

-- A visit date in the future is refused (ERROR on purpose)
UPDATE medical_records SET visit_date = CURRENT_DATE + 30 WHERE record_id = 'REC002';

-- A dentist can't record a chest X-ray (ERROR on purpose: DOC010 is in Dental,
-- SRV009 belongs to Radiology)
INSERT INTO medical_records (record_id, patient_id, service_id, doctor_id,
                             visit_date, diagnosis)
VALUES ('REC999', 'PAT001', 'SRV009', 'DOC010', '2026-11-02', 'Clear chest');

-- Every added, changed or deleted record is written to the audit log
SELECT * FROM medical_records_audit ORDER BY audit_id DESC LIMIT 10;


-- 6. INDEXES (database/indexes.sql)

-- List the indexes
SELECT tablename, indexname FROM pg_indexes
WHERE schemaname = 'public' ORDER BY tablename, indexname;

-- EXPLAIN shows how PostgreSQL will run a query. With bigger tables it uses
-- idx_records_doctor instead of reading every row.
EXPLAIN SELECT * FROM medical_records WHERE doctor_id = 'DOC001';
