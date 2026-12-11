# Database testing results

These are the results of running every SQL file on a fresh, empty PostgreSQL
database (PostgreSQL 16), then running `queries.sql` and `transactions.sql`.

The SQL files tested are `schema.sql`, `functions.sql`, `views.sql`,
`indexes.sql`, `triggers.sql`, `sample_data.sql`, `queries.sql` and
`transactions.sql`.

Each test below shows the expected result and the actual result. **Every test
passed.** The errors listed in the tables were planned: each test checked that
the database refuses bad data.

## 1. Creating the database

| Test | Expected | Result |
|---|---|---|
| Run `schema.sql`, `functions.sql`, `views.sql`, `indexes.sql`, `triggers.sql`, `sample_data.sql` on an empty database | No errors | Passed |
| Run all six files a **second time** | No errors, no duplicate rows | Passed: still 40 patients and 183 medical records |
| Row counts after loading the sample data | 6 departments, 10 doctors, 40 patients, 12 services, 183 medical records | Passed |
| Sample data follows the rules | Antenatal, postnatal and pregnancy scans only for women aged 18-42; child services only for under-13s | Passed: 0 rows break these rules |

## 2. Constraints (tables, keys and rules)

| Test | Expected | Result |
|---|---|---|
| Patient with blood group `C+` | Refused by the blood group `CHECK` | Passed: `violates check constraint "patients_blood_group_check"` |
| Department code `D1` | Refused by the department code `CHECK` | Passed: `violates check constraint "departments_department_id_check"` |
| The same service for the same patient on the same day | Refused by `UNIQUE (patient_id, service_id, visit_date)` | Passed: `violates unique constraint "one_service_per_patient_per_day"` |
| Delete a patient who still has medical records | Refused by the foreign key (`ON DELETE RESTRICT`) | Passed: `violates foreign key constraint "medical_records_patient_id_fkey"` |
| Add, update and delete the service `SRV099` | All three work | Passed, and the service was gone afterwards |

## 3. Views

| Test | Expected | Result |
|---|---|---|
| `v_patient_records` for Isatu Kamara (PAT001) | Her 7 visits with service, department, doctor and fee | Passed |
| `v_patient_summary` | 40 rows, including the 2 patients with no visits yet (0 visits, 0 fees) | Passed |
| `v_department_summary` | 6 rows with doctors, services, visits, patients and income | Passed: for example, General Medicine has 3 doctors, 42 visits and 24 patients |
| `v_doctor_patients` for DOC001 | One row per patient Dr. Kamara has seen | Passed: 12 rows, the same as `fn_doctor_patient_count('DOC001')` |

## 4. Functions and stored procedures

| Test | Expected | Result |
|---|---|---|
| `fn_age('1990-05-14', '2026-12-10')` | 36 | Passed |
| `fn_age_group(8)` | Child (0-12) | Passed |
| `fn_patient_total_fees('PAT001')` | The sum of her 7 service fees | Passed: 1455.00 |
| `fn_doctor_patient_count('DOC001')` | 12 | Passed |
| Patients by age group | 8 children, 4 teens, 22 adults, 6 seniors | Passed |
| `CALL sp_record_visit('REC901', 'PAT001', 'SRV001', 'DOC001', ...)` | The visit is saved and shows in `v_patient_records` | Passed |
| `sp_record_visit` twice for the same patient, service and day | The second call updates the diagnosis and doctor instead of adding a copy | Passed |
| `CALL sp_delete_patient('PAT999')` | The patient, their records and their account are removed together | Passed: 0 rows left |

## 5. Triggers

| Test | Expected | Result |
|---|---|---|
| Move a visit 30 days into the future | Refused by `records_check_visit_date` | Passed: `The visit date ... is in the future.` |
| A dentist (DOC010, Dental) records a chest X-ray (SRV009, Radiology) | Refused by `records_check_doctor_department` | Passed: `Doctor DOC010 works in DEP006, but service SRV009 belongs to DEP005.` |
| Add, change and delete medical records | Each change is written to `medical_records_audit` | Passed: loading the sample data wrote 183 `INSERT` rows; the demos wrote `INSERT`, `UPDATE` and `DELETE` rows |
| Save a record without changing anything | No audit row (nothing really changed) | Passed |

## 6. Transactions

| Demo | Expected | Result |
|---|---|---|
| 1. `BEGIN`, register a patient and a visit, `COMMIT` | Both rows saved | Passed: Test Patient, General consultation, Malaria |
| 2. `BEGIN`, change the diagnosis to Typhoid fever, `ROLLBACK` | Diagnosis back to Malaria | Passed: Typhoid fever inside the transaction, Malaria after |
| 3. `BEGIN`, change the notes, then a future date (error), `ROLLBACK` | Both changes cancelled | Passed: the trigger refused the date and the notes stayed "Prescribed ACT" |
| 4. `SAVEPOINT`: keep the new notes, undo the wrong diagnosis | Malaria, "Prescribed ACT, review in 1 week" | Passed |
| 5. `CALL sp_delete_patient` | Test patient removed | Passed: 0 left, so the database ended as it started |

## 7. Indexes

`pg_indexes` lists the 5 indexes we made:

- `idx_records_doctor`
- `idx_records_service`
- `idx_records_visit_date`
- `idx_patients_name`
- `idx_patients_email`

PostgreSQL also made indexes for each primary key and `UNIQUE` rule. That
gives 17 indexes in total.

With only 183 records, `EXPLAIN` shows PostgreSQL reading the whole table,
because that is faster for a small table. It switches to the indexes as the
tables grow.

## 8. Frontend and database together

We tested the app against PostgreSQL, starting from an empty server, for each of the
four roles: Admin, Staff, Doctor and Patient.

- **Start-up.** The app created `patient_records_db`, ran the five SQL files and added
  the sample data (40 patients, 183 medical records). After a restart it loaded the same
  data back from the database.
- **Accounts.** Sign-up of the first Admin, Admin-created Doctor and Patient accounts,
  log in by username or email, and a wrong password are all handled; accounts are saved
  in `users`.
- **Records.** Add, Update and Delete on the Patients, Doctors, Departments, Services and
  Medical Records pages change the matching table. Changing a diagnosis on the Medical
  Records page wrote an `UPDATE` row with the old and new diagnosis to
  `medical_records_audit`.
- **Rules.** The same service twice on one day, deleting a patient who has visits, and
  moving a doctor who has records to another department are all refused with a clear
  message.
- **Doctor login.** A doctor sees only their own 6 records, can add and delete their own
  records, is fixed as the doctor on the form, and is offered only their department's
  services. The Patients page is view only.
- **Patient login.** A patient sees only "My Records" and Settings, with their 7 visits
  and total fees of Le 1,455, the same as `fn_patient_total_fees('PAT001')`.
- **Printing.** The patient summary saves as a PDF with the hospital logo, details,
  visit history and visits by department.
- **Offline.** Without `db_config.ini` the app still opens with the sample data in
  memory and warns that changes will not be saved.
