# Patient Records Management System

A desktop application that records patients, doctors, departments, hospital services and medical records (visits). Doctors write records for their own patients, and patients can view and print their own history. It is built with **Python**, **PyQt6** and **PostgreSQL**.

> **Group project for two modules:**
> - **Object-Oriented Programming**: the application (frontend and OOP logic)
> - **Database Systems**: the PostgreSQL database (backend)

---

## Table of contents

1. [About the project](#1-about-the-project)
2. [Group members](#2-group-members)
3. [Features](#3-features)
4. [Technology stack and why we chose it](#4-technology-stack-and-why-we-chose-it)
5. [Project structure](#5-project-structure)
6. [Installation and setup](#6-installation-and-setup)
7. [How to use the app](#7-how-to-use-the-app)
8. [Sample input and output](#8-sample-input-and-output)
9. [OOP concepts applied](#9-oop-concepts-applied)
10. [Database design](#10-database-design)
11. [Digital Public Goods (DPG) alignment](#11-digital-public-goods-dpg-alignment)
12. [Accessibility](#12-accessibility)
13. [License](#13-license)
14. [Troubleshooting](#14-troubleshooting)

---

## 1. About the project

Many clinics and hospitals still keep patient records on paper cards and in record books. Cards get lost, a patient's history is spread across departments, and fees are added up by hand.

This system keeps every patient's records in one safe place:

- **Patients and doctors** are registered once and reused everywhere.
- **Departments** (General Medicine, Paediatrics, Laboratory and so on) employ doctors and provide **services**, each with a fee.
- A **medical record** is one visit: a patient receives a service from a doctor on a day, with a diagnosis and notes. The app works out the fee and the patient's age at the visit.
- **Four kinds of user** log in: the records office (Admin and Staff) manages everything, doctors see their own patients and write their own records, and patients view and print their own history.
- Everything is **saved in PostgreSQL**. The database also protects the data with keys, rules and triggers.

The project solves a real problem in the **health** domain and supports **UN Sustainable Development Goal 3: Good Health and Well-being**.

---

## 2. Group members

- *(add each member's name here)*

The whole group designed, built and tested the system together, and every member can explain every part of it.

> To show your names in the app too, type them in `GROUP_MEMBERS` near the top of `main.py`, and put them in the `LICENSE` file.

---

## 3. Features

**Logging in**
- Log in with a username **or** email. The first person to open the app creates the **Admin** account.
- Patients and doctors can **sign up** themselves with their patient ID (or staff ID) and the email the hospital has for them. Both must match the records.
- Passwords need 8+ characters with a letter and a number, shown as a live checklist. They are stored only as **salted PBKDF2-SHA256 hashes**.
- After 5 wrong passwords the account is locked for 30 seconds. *Remember me* keeps only the username.

**Pages (they change with the role)**

| Page | Admin | Staff | Doctor | Patient |
| --- | :-: | :-: | :-: | :-: |
| Dashboard | ✓ | ✓ | their patients | |
| Patients | ✓ | ✓ | view their patients | |
| Doctors | ✓ | ✓ | | |
| Departments, Services | ✓ | ✓ | view | |
| Medical Records | ✓ | ✓ | **add, update, delete their own** | |
| Patient Report | ✓ | ✓ | their patients | |
| My Records | | | | ✓ |
| Database | ✓ | ✓ | | |
| Accounts | ✓ | | | |
| Settings | ✓ | ✓ | ✓ | ✓ |

- **Dashboard:** six summary cards (patients, doctors, departments, services, visits, fees), a **bar chart** of visits per month, the **most common diagnoses** and the **latest changes** to medical records.
- **Record pages:** a form on the left and a **searchable table** on the right. Add, Update, Delete and Clear, with **CSV export** and **printing / PDF**. New patient and record IDs are suggested automatically.
- **Medical Records:** only doctors from the service's department can be chosen, and a doctor writing a record is fixed to themself.
- **Patient Report / My Records:** one patient's details, every visit (newest first), visits and fees by department, and a **printable patient summary** (print or save as PDF).
- **Database page:** reads the view `v_department_summary`, the function `fn_patient_total_fees()` and the audit table filled by a trigger, so the database features can be shown working inside the app.
- **Accounts (Admin):** create accounts for any role, reset passwords, delete accounts.
- **Settings:** profile photo, name, email, password, **dark / light theme**, accent colour, **larger text**, and (Admin) the hospital name, contact details and logo.
- **Quick find** (`Ctrl+K`): jump to any patient, doctor, department or service by name or ID.
- A splash screen, pop-up confirmations, and a safety net that shows unexpected errors instead of closing the app.

---

## 4. Technology stack and why we chose it

| Tool | Why |
| --- | --- |
| **Python 3** | Clear syntax for teaching OOP, and the language of the module. |
| **PyQt6** | A full desktop GUI toolkit: forms, tables, printing and PDF export, with no browser or server needed. |
| **PostgreSQL** | A free, reliable database with keys, constraints, views, functions, triggers and transactions. |
| **psycopg2** | The standard way to use PostgreSQL from Python, with safe **parameterised queries**. |
| **pgAdmin** | Comes with PostgreSQL; used to run the SQL files and show the data. |

Everything is free and open source, and runs on Windows, macOS and Linux.

---

## 5. Project structure

```
patient_records_system/
├── main.py                 # the PyQt6 GUI (all pages, log in screen, printing)
├── models.py               # Person, Patient, Doctor, Department, Service, MedicalRecord
├── manager.py              # PatientManager: data structures, CRUD, sample data
├── auth.py                 # User, Scope / DoctorScope / PatientScope, AuthService
├── settings.py             # AppSettings: hospital name, contact details, logo
├── database.py             # Database: the ONLY file that talks to PostgreSQL
├── schema.sql              # the 7 tables
├── db_config.example.ini   # template for your database password
├── db_config.ini           # your own copy (NOT uploaded to GitHub)
├── requirements.txt        # PyQt6 and psycopg2-binary
├── assets/
│   └── lifecare_logo.png   # the default hospital logo
├── database/               # the Database Systems part (see database/README.md)
│   ├── functions.sql  views.sql  indexes.sql  triggers.sql
│   ├── sample_data.sql  queries.sql  transactions.sql
│   ├── physical_model.png  testing_results.md  README.md
├── LICENSE
└── README.md
```

The layers are kept apart: the **GUI** only talks to `PatientManager`, the **manager** uses the model classes, and only `database.py` contains SQL.

---

## 6. Installation and setup

### Step 1: Install the software
- **Python 3.10 or newer** from python.org (tick *Add python.exe to PATH*).
- **PostgreSQL** from postgresql.org. Remember the password you choose for the `postgres` user. pgAdmin is installed with it.

### Step 2: Get the code
Download or clone the whole project folder (including the `database` and `assets` folders), then open it in VS Code.

> **Tip:** use a folder name **without spaces** (for example `patient_records_system`). VS Code's ▶ Run button can fail on folders with spaces in their names.

### Step 3: Install the Python packages
In the VS Code terminal, inside the project folder:

```bash
py -m pip install -r requirements.txt
```

(On macOS or Linux use `python3 -m pip install -r requirements.txt`.)

### Step 4: Add your database settings
Copy `db_config.example.ini`, rename the copy to `db_config.ini`, and type your PostgreSQL password:

```ini
[postgresql]
host = localhost
port = 5432
database = patient_records_db
user = postgres
password = YOUR_PASSWORD_HERE
```

`db_config.ini` is listed in `.gitignore`, so your password is never uploaded.

### Step 5: Check the database connection

```bash
py database.py
```

You should see:

```
Connected to PostgreSQL and the tables are ready.
Patients in the database: 0
Medical records in the database: 0
User accounts: 0
```

The app **creates the `patient_records_db` database by itself** if it doesn't exist, and runs every SQL file in the right order.

### Step 6: Run the app

```bash
py main.py
```

The first time, the app adds the sample data (6 departments, 10 doctors, 40 patients, 12 services and 183 medical records) and asks you to create the **Admin** account.

### Setting up the database by hand (optional, for the Database Systems module)
See [`database/README.md`](database/README.md): create `patient_records_db` in pgAdmin and run the SQL files in the order listed there.

---

## 7. How to use the app

### Logging in
- **First run:** fill in the *Create Account* form. It becomes the Admin.
- **Patients and doctors:** click *Create an account*, choose *Patient* or *Doctor*, and enter your ID and the email the hospital has for you. For example, patient **PAT001** uses `isatu.kamara21@example.com`, and doctor **DOC001** uses `dr.abu.kamara@example.com`.
- The Admin can also create any account on the **Accounts** page.

### Moving around
- Click a page in the sidebar, or press `Ctrl+1` … `Ctrl+9`.
- **Add a record:** fill in the form and click **Add**.
- **Change a record:** click its row, change the fields, click **Update**.
- **Delete:** click the row, click **Delete**, confirm. Records that others depend on can't be deleted. For example, a patient with visits can't be deleted until those visits are removed.
- **Search:** type in the search box above a table (`Ctrl+F`). Press Enter to open the first match.
- **Print a patient summary:** open **Patient Report**, pick a patient, click **Print summary** or **Save as PDF** (`Ctrl+P`).
- **Log out:** the red button next to your name at the bottom of the sidebar.

---

## 8. Sample input and output

### 8.1 Adding a medical record in the GUI
On **Medical Records**: the Record ID is filled in for you (e.g. `REC184`). Choose the patient, the service (e.g. *Antenatal check-up*), then a doctor; only Maternity doctors are offered. Pick the visit date, type the diagnosis (*Normal pregnancy*) and notes, and click **Add**. A message confirms *Medical record added*, the dashboard updates, and the trigger writes an `INSERT` row to the change history.

### 8.2 Invalid input is refused

| Input | Message |
| --- | --- |
| The same service for the same patient on the same day | *Mariama Jalloh already has Antenatal check-up on 2026-11-30 (REC184).* |
| A dentist writing up a general consultation | *Dr. Aminata Koroma works in Dental, but General consultation is a General Medicine service. Choose a doctor from that department.* |
| A visit date in the future | *The visit date can't be in the future.* |
| Blood group `C+` | *Blood group must be one of: A+, A-, B+, B-, AB+, AB-, O+, O-.* |
| Deleting a patient who has visits | *Isatu Kamara still has medical records. Delete those records first.* |
| Moving a doctor who has records to another department | *Dr. Abu Bakarr Kamara already has medical records in General Medicine, so they can't be moved to Eye Clinic.* |

### 8.3 Polymorphism: the same method, a different answer
`py models.py` prints (shortened):

```
----- Polymorphism: the same call, a different answer -----
Patient -> Address: 74 Old Railway Line, Calaba Town, Freetown
Doctor -> Department: General Medicine
```

`display_info()` is written once in `Person` and extended by `Patient` and `Doctor`. Python runs the right version for each object.

### 8.4 Data structures and CRUD in the terminal
`py manager.py` prints (shortened):

```
########## ADD ##########
Added: Patient: Mariama Jalloh (PAT041)
Added: REC184: Mariama Jalloh - Malaria

########## UPDATE ##########
Phone: +232 77 555 123
Address: 3 Hill Road, Freetown
Updated: REC184: Mariama Jalloh - Typhoid fever

########## DELETE ##########
Patients left: 40 | PAT041 still there: False

########## REPORT ##########
Isatu Kamara's total fees: Le 1455.0
Most common diagnoses: [('Normal scan', 17), ('Malaria', 14), ('Tooth decay', 13)]

########## RULES BLOCK BAD ACTIONS ##########
Error: The ID PAT001 is already in use.
Error: Isatu Kamara still has medical records. Delete those records first.
Error: 'not-an-email' is not a valid email address.
PAT002 blood group after the failed update: A+
Error: 'person_id' cannot be changed.
```

The failed update changed **nothing**: the manager undoes every field if one of them is wrong.

### 8.5 Signing up and logging in
`py auth.py` prints (shortened):

```
Signed up: Records Office (admin, Admin)
Signed up: Isatu Kamara (isatu, Patient) | linked to PAT001
Admin created: Abu Bakarr Kamara (drkamara, Doctor) | linked to DOC001
Doctor can see records: 16 | patients: 12
Patient can see records: 7
Error: That patient ID and email don't match our records. ...
Error: Only the first account can sign up as Admin. ...
Error: Incorrect username or password.
```

### 8.6 The same numbers in the app and the database
Isatu Kamara's total fees are **Le 1,455** on the Patient Report page, in `PatientManager.get_patient_total_fees('PAT001')` and in `SELECT fn_patient_total_fees('PAT001');`.

---

## 9. OOP concepts applied

| Concept | Where it is used |
| --- | --- |
| **Classes and objects** | 6 domain classes in `models.py`; `User`, `Scope`, `DoctorScope`, `PatientScope` and `AuthService` in `auth.py`; `AppSettings`; `PatientManager`, `Database` and the GUI classes. A `Doctor` holds a `Department` object; a `Service` holds a `Department`; a `MedicalRecord` holds a `Patient`, a `Service` and a `Doctor`. |
| **Instance methods** | `display_info()`, `assign_department()`, `age_on()`, `to_tuple()` and others. |
| **Class methods** | `get_total_people()`, `get_total_patients()`, `get_total_doctors()`, `get_total_records()` read class-level counters. `User.create()` is a factory class method. |
| **Static methods** | `Person.is_valid_email()`, `Person.is_valid_phone()`, `Department.is_valid_id()`, `Patient.age_group()`, `MedicalRecord.is_valid_visit_date()`, `MedicalRecord.doctor_can_give()`, `User.hash_password()`. `Department` and `User` reuse `Person`'s static methods. |
| **Data structures** | `PatientManager` stores departments, doctors, patients and services in **dictionaries** `{ID: object}` and medical records in a **list**. `common_diagnoses()` uses a `Counter`. |
| **Tuples** | `MedicalRecord.to_tuple()` and `User.to_tuple()` return unchangeable records passed straight to psycopg2; `Patient.BLOOD_GROUPS`, `User.ROLES`, the sample data and the GUI's column headers are tuples. |
| **Encapsulation** | Every attribute is private (`self.__email`), read through `@property` getters and changed only through setters that check the value. IDs have no setter, so they are read-only. A user's password hash and salt have no getter at all. |
| **Single inheritance** | `Patient(Person)`. |
| **Hierarchical inheritance** | `Person` → `Patient` and `Doctor`; `Scope` → `DoctorScope` and `PatientScope`; `RecordPage` → the five record pages and the Accounts page. |
| **`super()`** | Each child's `__init__` calls `super().__init__(...)`; `display_info()` extends `super().display_info()`. |
| **Method overriding** | `get_role()` and `display_info()` in `Patient` and `Doctor`; `scope.record()`, `scope.patient()` and so on in the scope classes; `build_form()`, `get_rows()` and the other page methods in each record page. |
| **Abstract base class** | `Person(ABC)` uses `@abstractmethod`, so it cannot be created directly. |
| **Polymorphism** | Every page calls `scope.record(r)`, `scope.patient(p)` and so on. The same call shows everything to Admin and Staff, only their own visits to a doctor and only their own history to a patient, depending on which `Scope` object the user has. `display_info()` gives different details for a `Patient` and a `Doctor`. |

### Class diagram

```mermaid
classDiagram
    class Person {
        <<abstract>>
        -person_id
        -first_name
        -last_name
        -email
        -phone
        +full_name
        +get_role()*
        +display_info()*
        +is_valid_email()$
        +is_valid_phone()$
    }
    class Patient {
        -gender
        -date_of_birth
        -blood_group
        -address
        +age
        +age_on(day)
        +age_group(age)$
    }
    class Doctor {
        -specialisation
        -department
        +title_name
        +assign_department(department)
    }
    class Department {
        -department_id
        -name
        -location
        -phone
        +is_valid_id()$
    }
    class Service {
        -service_id
        -name
        -department
        -fee
    }
    class MedicalRecord {
        -record_id
        -patient
        -service
        -doctor
        -visit_date
        -diagnosis
        -notes
        +fee
        +to_tuple()
        +is_valid_visit_date()$
        +doctor_can_give()$
    }
    class PatientManager {
        -departments: dict
        -doctors: dict
        -patients: dict
        -services: dict
        -records: list
        +add_ / find_ / update_ / delete_()
    }
    Person <|-- Patient
    Person <|-- Doctor
    Doctor --> Department
    Service --> Department
    MedicalRecord --> Patient
    MedicalRecord --> Service
    MedicalRecord --> Doctor
    PatientManager o-- Department
    PatientManager o-- Doctor
    PatientManager o-- Patient
    PatientManager o-- Service
    PatientManager o-- MedicalRecord
```

---

## 10. Database design

The full details are in [`database/README.md`](database/README.md).

### 10.1 Entities, keys and relationships
- **departments** (PK `department_id`) employ many **doctors** and provide many **services** (1 : many).
- **patients** (PK `person_id`) have many **medical_records**; each record has one **service** and one **doctor** (foreign keys with `ON DELETE RESTRICT`).
- **users** (PK `username`) can be linked to one patient or one doctor through `linked_id` (unique when set).
- **app_settings** (PK `setting_key`) stores the hospital's details and logo.
- **medical_records_audit** is filled by a trigger.

### 10.2 Physical model
![Physical model](database/physical_model.png)

### 10.3 Business rules and constraints
- `CHECK` rules: gender, the 8 blood groups, date of birth not in the future, fee ≥ 0, diagnosis not empty, department code `DEP` + 3 digits, username format, roles.
- `UNIQUE`: one service per patient per day; department names; user emails.
- Triggers: no visit dates in the future or before the patient was born; a doctor can only record services from their own department; every change to a medical record is logged.
- The app checks the same rules in Python first, so the user gets a clear message before anything is sent. The database still protects the data if someone edits it in pgAdmin.

### 10.4 Normalisation (up to 3NF)
- **1NF:** every column holds one value; every table has a primary key.
- **2NF:** every table has a single-column key, so no column depends on part of a key.
- **3NF:** no column depends on another non-key column. A service's fee and department live in `services`, not in `medical_records`; a doctor's department lives in `doctors`; ages are worked out from `date_of_birth` instead of being stored.

### 10.5 Advanced PostgreSQL features
- **Views:** `v_patient_records`, `v_patient_summary`, `v_department_summary`, `v_doctor_patients`.
- **Functions:** `fn_age`, `fn_age_group`, `fn_patient_total_fees`, `fn_doctor_patient_count`.
- **Stored procedures:** `sp_record_visit`, `sp_delete_patient`.
- **Triggers:** `records_check_visit_date`, `records_check_doctor_department`, `records_audit_log`.
- **Indexes:** 5 on the columns searched and joined most.
- **Transactions:** demos in `database/transactions.sql`; the app wraps every change in one (`with self.__connection:` in `database.py`).

### 10.6 How the database supports the application
See the table at the end of [`database/README.md`](database/README.md). Every page reads and writes its own table, and the **Database** page shows the view, the function and the trigger at work.

---

## 11. Digital Public Goods (DPG) alignment

| # | DPG indicator | How this project meets it |
| --- | --- | --- |
| 1 | **Relevance to the SDGs** | Supports **SDG 3: Good Health and Well-being** by keeping patient histories complete, safe and easy to find. |
| 2 | **Open licensing** | Released under the **MIT License**. |
| 3 | **Clear ownership** | The group members are named in this README and the `LICENSE` file. |
| 4 | **Platform independence** | Uses only free, open-source tools that run on Windows, macOS and Linux. |
| 5 | **Documentation** | This README, the `database/README.md`, the test results and comments in the code. |
| 6 | **Mechanism for extracting data** | Every table and report exports to **CSV** or **PDF**; the data is in an open PostgreSQL database with a documented schema. |
| 7 | **Privacy and applicable laws** | Everyone must log in; doctors see only their own patients and patients only their own history. Passwords are stored only as salted hashes, and the database password stays in `db_config.ini`, which is never uploaded. All sample names, phone numbers and emails are made up. |
| 8 | **Standards and best practices** | PEP 8 naming; separate GUI, logic and database layers; parameterised SQL; a normalised (3NF) database with constraints; PBKDF2-SHA256 password hashing with a lockout. |
| 9 | **Do no harm** | Input is checked by the app **and** the database, deletes ask for confirmation, records others depend on can't be deleted by accident, every change to a medical record is logged, and there is no tracking. |

---

## 12. Accessibility

- Every field has a **visible label** and an **accessible name** for screen readers.
- The **Tab key** moves through the fields in a logical order, and the focused control is outlined.
- **Dark and light themes** with strong contrast, five **accent colours** and a **Larger text** option.
- **Keyboard shortcuts:** pages (`Ctrl+1` … `Ctrl+9`), Quick find (`Ctrl+K`), page search (`Ctrl+F`), new record (`Ctrl+N`) and printing (`Ctrl+P`).
- Search boxes say what they search, and an empty result shows a plain message.
- The chart has a **text description** for screen readers.
- Patient summaries can be **printed or saved as PDF**.
- Errors are **plain-language messages** that say how to fix the problem.
- Locked fields are **greyed out**, so it is clear what can't be changed.

---

## 13. License

This project is released under the **MIT License** (see [`LICENSE`](LICENSE)). Anyone may use, copy, change and share it, for free and for any purpose, as long as they keep the copyright notice and the license text. The software comes "as is", without any warranty.

We chose MIT because it is approved by the Open Source Initiative (DPG indicator 2), it is short and easy to explain, it lets other clinics adapt the system freely, and it works with the licenses of the tools we use (psycopg2 is LGPL and PyQt6 is GPL v3, which both allow free use in open-source projects).

---

## 14. Troubleshooting

| Problem | Solution |
| --- | --- |
| `python` or `pip` is not recognized (Windows) | Use `py` instead: `py main.py` and `py -m pip install -r requirements.txt`. |
| *can't open file … [Errno 22] Invalid argument* when clicking ▶ Run | The folder name has a space. Rename it without spaces, or type `py main.py` in the terminal inside the project folder. |
| *can't open file … main* | Check the spelling: `py main.py`, with no space before `.py`. |
| *"The settings file 'db_config.ini' was not found"* | Copy `db_config.example.ini`, rename the copy to `db_config.ini`, and add your password. |
| *"password authentication failed"* | The password in `db_config.ini` does not match your PostgreSQL password. |
| *"Could not connect to PostgreSQL"* | PostgreSQL is not running. In PowerShell run `Get-Service *postgres*`; if it is *Stopped*, start it with `Start-Service <service name>` as administrator. |
| The app opens but says changes will **not** be saved | It could not connect. Run `py database.py` to see the exact problem. |
| *"'database/functions.sql' was not found"* | The `database` folder is missing. Download the whole project, not just the `.py` files. |
| *"Could not open requirements file"* in pip | The terminal is in the wrong folder. `cd` into the folder that contains `requirements.txt`. |
| *"Too many failed attempts"* | Wait 30 seconds, then try again. |
| Forgot a password | Ask the Admin: on **Accounts** they click the account, type a new password and click **Update**. |
| *"That patient ID and email don't match our records"* | Use exactly the email stored on the Patients (or Doctors) page, or ask the Admin to create the account. |

### Resetting the sample data

Sample data is only loaded into an **empty** database. To start again (this deletes all records **and** all accounts, but keeps the hospital settings and logo), run this in the project folder:

```bash
py -c "from database import Database; d = Database(); d.connect(); d.execute('TRUNCATE medical_records_audit, medical_records, services, doctors, patients, departments, users'); print('Database cleared')"
```

Then run `py main.py`. The sample data loads again, and you create a new Admin account.
