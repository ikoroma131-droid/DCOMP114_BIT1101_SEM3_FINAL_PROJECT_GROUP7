# Patient Records Database (Database Systems)

This is the PostgreSQL backend for the **Patient Records Management System**. The application stores all its data here: patients, doctors, departments, services, medical records, user accounts and settings.

## What is in this folder

| File | Contents |
| --- | --- |
| `../schema.sql` | Creates the 7 tables: keys, data types and constraints |
| `sample_data.sql` | Realistic sample data: 6 departments, 10 doctors, 40 patients, 12 services, 183 medical records |
| `views.sql` | 4 views |
| `functions.sql` | 4 functions and 2 stored procedures |
| `triggers.sql` | 3 triggers and the `medical_records_audit` table |
| `indexes.sql` | 5 indexes |
| `transactions.sql` | `BEGIN` / `COMMIT` / `ROLLBACK` / `SAVEPOINT` demos |
| `queries.sql` | The SQL queries we run in the presentation |
| `physical_model.png` | The physical model diagram |
| `testing_results.md` | What we tested and the results |

## Setup

1. Install PostgreSQL (pgAdmin is included).
2. In pgAdmin, create a database called **`patient_records_db`**.
3. Open the **Query Tool** on it and run these files **in this order**:
   1. `schema.sql` (in the main project folder)
   2. `database/functions.sql`
   3. `database/views.sql` (the views use the functions)
   4. `database/indexes.sql`
   5. `database/triggers.sql`
   6. `database/sample_data.sql`
4. Run the queries in `queries.sql` and the demos in `transactions.sql` one at a time.

Every file can be run again safely, because each one uses `IF NOT EXISTS`, `CREATE OR REPLACE`, `DROP ... IF EXISTS` or `ON CONFLICT DO NOTHING`.

**With the app:** you don't need to do any of this by hand. When `main.py` starts, `database.py` creates the database if it is missing and runs the first five files. The app adds the same sample data itself if the tables are empty.

## Main features

- **7 tables** (`departments`, `doctors`, `patients`, `services`, `medical_records`, `users`, `app_settings`), plus the `medical_records_audit` log. All are normalised to **3NF**.
- **Keys and constraints:**
  - primary keys;
  - foreign keys with `ON DELETE RESTRICT`;
  - `CHECK` rules for gender, blood group, date of birth, fee, diagnosis and the department code format;
  - `UNIQUE` for one service per patient per day, and for department names.
- **Views:** `v_patient_records`, `v_patient_summary`, `v_department_summary` and `v_doctor_patients`.
- **Functions:** `fn_age`, `fn_age_group`, `fn_patient_total_fees` and `fn_doctor_patient_count`.
- **Stored procedures:** `sp_record_visit` and `sp_delete_patient`.
- **Triggers:**
  - stop visit dates in the future or before the patient was born;
  - stop a doctor recording a service from another department;
  - log every change to a medical record in `medical_records_audit`.
- **Indexes** on the columns the app searches and joins most.
- **Transactions:** demos in SQL. The app also wraps every change in a transaction (`with self.__connection:` in `database.py`).

## How it supports the application

| In the application | In the database |
| --- | --- |
| The classes `Patient`, `Doctor`, `Department`, `Service`, `MedicalRecord`, `User`, `AppSettings` | One table each, with column names that match the attribute names |
| Add / Update / Delete buttons on every page | `INSERT`, `UPDATE` and `DELETE` through psycopg2 with parameterised queries |
| `MedicalRecord.is_valid_visit_date()` and `MedicalRecord.doctor_can_give()` | The triggers `records_check_visit_date` and `records_check_doctor_department` enforce the same rules |
| Dashboard summary cards | The row counts in `queries.sql` |
| Dashboard bar chart and common diagnoses | The "visits per month" and "most common diagnoses" queries |
| Patient Report page (printable summary) | `v_patient_records` and `fn_patient_total_fees()` |
| Doctors see their own patients | `v_doctor_patients` and the index `idx_records_doctor` |
| Patients see "My Records" | `users.linked_id` points to their row in `patients` |
| Admin Accounts page and logins (Admin, Staff, Doctor, Patient) | The `users` table: PBKDF2-SHA256 hash and salt, never the password itself |
| Settings page (hospital name, contact details, logo) | The `app_settings` table (`bytea` for the logo) |
| The **Database** page (Admin and Staff) | Reads `v_department_summary`, calls `fn_patient_total_fees()` and lists `medical_records_audit`, so the view, function and trigger can be shown working in the app |
| Change history | `medical_records_audit`, filled by the trigger `records_audit_log` |

The physical model is in `physical_model.png`, and the test results are in `testing_results.md`. The full project README in the main folder covers the whole system.
