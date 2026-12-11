# database.py - Patient Records Management System
# PostgreSQL connection

# The Database class is the ONLY place in the project that talks to
# PostgreSQL. PatientManager calls it to save and load objects, so the
# GUI and the model classes never contain any SQL.

import configparser
import os
import re
import time

import psycopg2

PROJECT_FOLDER = os.path.dirname(os.path.abspath(__file__))


class DatabaseError(Exception):
    """Raised when something goes wrong with PostgreSQL, with a readable message."""


def to_bytes(value):
    """PostgreSQL gives pictures back as a 'memoryview'. Turn it into normal bytes."""
    if value is None:
        return None
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value)
    if isinstance(value, str) and value.startswith("\\x"):     # hex text form
        return bytes.fromhex(value[2:])
    return bytes(value)


class Database:
    """Connects to PostgreSQL and saves, deletes and loads every kind of record."""

    def __init__(self, config_file="db_config.ini"):
        self.__settings = Database.read_settings(config_file)
        self.__connection = None


    # Settings: the password lives in db_config.ini, NOT in the code

    @staticmethod
    def read_settings(config_file):
        path = os.path.join(PROJECT_FOLDER, config_file)
        if not os.path.exists(path):
            raise DatabaseError(
                f"The settings file '{config_file}' was not found.\n"
                "Copy db_config.example.ini, rename the copy to db_config.ini "
                "and type your PostgreSQL password in it.")
        parser = configparser.ConfigParser()
        parser.read(path, encoding="utf-8")
        if "postgresql" not in parser:
            raise DatabaseError(f"'{config_file}' must have a [postgresql] section.")
        section = parser["postgresql"]
        return {
            "host": section.get("host", "localhost"),
            "port": section.getint("port", 5432),
            "dbname": section.get("database", "patient_records_db"),
            "user": section.get("user", "postgres"),
            "password": section.get("password", ""),
        }


    # Connecting and running SQL

    def connect(self):
        try:
            self.__connection = psycopg2.connect(**self.__settings)
            return
        except psycopg2.Error as error:
            if "does not exist" not in str(error):
                raise DatabaseError(f"Could not connect to PostgreSQL.\n{error}") from error
        # The database doesn't exist yet: create it, then connect again
        self.__create_database()
        try:
            self.__connection = psycopg2.connect(**self.__settings)
        except psycopg2.Error as error:
            raise DatabaseError(f"Could not connect to PostgreSQL.\n{error}") from error

    def __create_database(self):
        """Create the project database (patient_records_db) so pgAdmin isn't needed."""
        name = self.__settings["dbname"]
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise DatabaseError("The database name may only use letters, digits and _.")
        try:
            # Connect to the built-in "postgres" database to create ours
            admin = psycopg2.connect(**{**self.__settings, "dbname": "postgres"})
        except psycopg2.Error as error:
            raise DatabaseError(f"Could not connect to PostgreSQL.\n{error}") from error
        try:
            admin.autocommit = True        # CREATE DATABASE can't run inside a transaction
            with admin.cursor() as cursor:
                cursor.execute(f'CREATE DATABASE "{name}"')
        except psycopg2.Error as error:
            raise DatabaseError(f"Could not create the database {name}.\n{error}") from error
        finally:
            admin.close()

    def close(self):
        if self.__connection is not None:
            self.__connection.close()
            self.__connection = None

    @property
    def is_connected(self):
        return self.__connection is not None and not self.__connection.closed

    @property
    def name(self):
        return self.__settings["dbname"]

    def execute(self, query, params=()):
        """Run one INSERT, UPDATE, DELETE or CREATE. Saved at once, or undone on error."""
        self.__check_connection()
        try:
            with self.__connection:                    # commit, or rollback on error
                with self.__connection.cursor() as cursor:
                    # params=None tells psycopg2 not to look for %s in the SQL
                    cursor.execute(query, params or None)
        except psycopg2.Error as error:
            raise DatabaseError(Database.__readable(error)) from error

    def fetch_all(self, query, params=()):
        """Run a SELECT and return every row as a tuple."""
        self.__check_connection()
        try:
            with self.__connection:
                with self.__connection.cursor() as cursor:
                    cursor.execute(query, params or None)
                    return cursor.fetchall()
        except psycopg2.Error as error:
            raise DatabaseError(Database.__readable(error)) from error

    # The SQL files the app runs when it starts, in this order.
    # A tuple, because the list of files never changes while the app runs.
    SQL_FILES = ("schema.sql",                    # the tables
                 "database/functions.sql",        # functions and stored procedures
                 "database/views.sql",            # views (they use the functions)
                 "database/indexes.sql",          # indexes
                 "database/triggers.sql")         # triggers and the audit table

    # Any fixed number: it names the lock that stops two copies of the app
    # setting up the database at the same moment
    SETUP_LOCK = 3112026

    def create_tables(self):
        """Run every SQL file. Safe to repeat: each file uses IF NOT EXISTS,
        CREATE OR REPLACE or DROP ... IF EXISTS, so no data is lost.

        All the files run as ONE transaction, after taking a lock. If two copies
        of the app start at the same moment, the second waits for the first
        instead of both creating the same functions at once (which PostgreSQL
        refuses with a "duplicate key ... pg_proc" error)."""
        parts = [f"SELECT pg_advisory_xact_lock({Database.SETUP_LOCK});"]
        for sql_file in Database.SQL_FILES:
            path = os.path.join(PROJECT_FOLDER, sql_file)
            if not os.path.exists(path):
                raise DatabaseError(f"'{sql_file}' was not found in the project folder.")
            with open(path, encoding="utf-8") as file:
                parts.append(file.read())
        script = "\n".join(parts)
        try:
            self.execute(script)
        except DatabaseError as error:
            if "pg_proc" not in str(error) and "already exists" not in str(error):
                raise
            time.sleep(1)                  # another copy was setting up: try once more
            self.execute(script)

    def __check_connection(self):
        if not self.is_connected:
            raise DatabaseError("Not connected to the database.")

    @staticmethod
    def __readable(error):
        # message_primary is just the message, e.g. one RAISE'd by a trigger
        diag = getattr(error, "diag", None)
        message = (getattr(diag, "message_primary", None) or getattr(error, "pgerror", None)
                   or str(error)).strip()
        return f"The database refused this change:\n{message}"


    # SAVE (insert a new row, or update it if the ID already exists)

    def save_department(self, department):
        self.execute(
            """INSERT INTO departments (department_id, name, location, phone)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (department_id) DO UPDATE SET
                   name = EXCLUDED.name, location = EXCLUDED.location,
                   phone = EXCLUDED.phone""",
            (department.department_id, department.name, department.location, department.phone))

    def save_doctor(self, doctor):
        self.execute(
            """INSERT INTO doctors (person_id, first_name, last_name, email, phone,
                                    specialisation, department_id)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (person_id) DO UPDATE SET
                   first_name = EXCLUDED.first_name, last_name = EXCLUDED.last_name,
                   email = EXCLUDED.email, phone = EXCLUDED.phone,
                   specialisation = EXCLUDED.specialisation,
                   department_id = EXCLUDED.department_id""",
            (doctor.person_id, doctor.first_name, doctor.last_name, doctor.email, doctor.phone,
             doctor.specialisation, doctor.department.department_id))

    def save_patient(self, patient):
        self.execute(
            """INSERT INTO patients (person_id, first_name, last_name, email, phone, gender,
                                     date_of_birth, blood_group, address)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (person_id) DO UPDATE SET
                   first_name = EXCLUDED.first_name, last_name = EXCLUDED.last_name,
                   email = EXCLUDED.email, phone = EXCLUDED.phone, gender = EXCLUDED.gender,
                   date_of_birth = EXCLUDED.date_of_birth,
                   blood_group = EXCLUDED.blood_group, address = EXCLUDED.address""",
            (patient.person_id, patient.first_name, patient.last_name, patient.email,
             patient.phone, patient.gender, patient.date_of_birth, patient.blood_group,
             patient.address))

    def save_service(self, service):
        self.execute(
            """INSERT INTO services (service_id, name, department_id, fee)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (service_id) DO UPDATE SET
                   name = EXCLUDED.name, fee = EXCLUDED.fee""",
            (service.service_id, service.name, service.department.department_id, service.fee))

    def save_record(self, record):
        # to_tuple() gives (record_id, patient_id, service_id, doctor_id,
        #                   visit_date, diagnosis, notes)
        self.execute(
            """INSERT INTO medical_records (record_id, patient_id, service_id, doctor_id,
                                            visit_date, diagnosis, notes)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (record_id) DO UPDATE SET
                   doctor_id = EXCLUDED.doctor_id, visit_date = EXCLUDED.visit_date,
                   diagnosis = EXCLUDED.diagnosis, notes = EXCLUDED.notes""",
            record.to_tuple())

    def save_user(self, user):
        # to_tuple() gives (username, full_name, email, password_hash, salt, role,
        #                   linked_id, avatar)
        values = list(user.to_tuple())
        if values[7] is not None:
            values[7] = psycopg2.Binary(values[7])       # the picture is saved as bytes
        self.execute(
            """INSERT INTO users (username, full_name, email, password_hash, salt, role,
                                  linked_id, avatar)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (username) DO UPDATE SET
                   full_name = EXCLUDED.full_name, email = EXCLUDED.email,
                   password_hash = EXCLUDED.password_hash, salt = EXCLUDED.salt,
                   role = EXCLUDED.role, linked_id = EXCLUDED.linked_id,
                   avatar = EXCLUDED.avatar""",
            tuple(values))


    # DELETE

    def delete_department(self, department_id):
        self.execute("DELETE FROM departments WHERE department_id = %s", (department_id,))

    def delete_doctor(self, person_id):
        self.execute("DELETE FROM doctors WHERE person_id = %s", (person_id,))

    def delete_patient(self, person_id):
        self.execute("DELETE FROM patients WHERE person_id = %s", (person_id,))

    def delete_service(self, service_id):
        self.execute("DELETE FROM services WHERE service_id = %s", (service_id,))

    def delete_record(self, record_id):
        self.execute("DELETE FROM medical_records WHERE record_id = %s", (record_id,))


    # LOAD (each returns a list of tuples, one tuple per row)

    def load_departments(self):
        return self.fetch_all(
            """SELECT department_id, name, location, phone
               FROM departments ORDER BY department_id""")

    def load_doctors(self):
        return self.fetch_all(
            """SELECT person_id, first_name, last_name, email, phone, specialisation,
                      department_id
               FROM doctors ORDER BY person_id""")

    def load_patients(self):
        return self.fetch_all(
            """SELECT person_id, first_name, last_name, email, phone, gender, date_of_birth,
                      blood_group, address
               FROM patients ORDER BY person_id""")

    def load_services(self):
        return self.fetch_all(
            """SELECT service_id, name, department_id, fee
               FROM services ORDER BY service_id""")

    def load_records(self):
        return self.fetch_all(
            """SELECT record_id, patient_id, service_id, doctor_id, visit_date, diagnosis, notes
               FROM medical_records ORDER BY record_id""")


    # USERS (log in and sign up)

    USER_COLUMNS = "username, full_name, email, password_hash, salt, role, linked_id, avatar"

    @staticmethod
    def __user_row(row):
        return tuple(row[:7]) + (to_bytes(row[7]),)

    def find_user(self, username_or_email):
        """Return one user's row, found by username or email, or None."""
        rows = self.fetch_all(
            f"""SELECT {Database.USER_COLUMNS} FROM users
                WHERE username = %s OR LOWER(email) = %s""",
            (username_or_email, username_or_email))
        return Database.__user_row(rows[0]) if rows else None

    def find_user_by_link(self, linked_id):
        """The account linked to a patient ID or a doctor's staff ID, or None."""
        rows = self.fetch_all(
            f"SELECT {Database.USER_COLUMNS} FROM users WHERE linked_id = %s", (linked_id,))
        return Database.__user_row(rows[0]) if rows else None

    def load_users(self):
        rows = self.fetch_all(f"SELECT {Database.USER_COLUMNS} FROM users ORDER BY role, username")
        return [Database.__user_row(row) for row in rows]

    def count_users(self):
        return int(self.fetch_all("SELECT COUNT(*) FROM users")[0][0])

    def delete_user(self, username):
        self.execute("DELETE FROM users WHERE username = %s", (username,))


    # APP SETTINGS (hospital name, logo, ...)

    def load_settings(self):
        """All settings as {key: text or bytes}."""
        rows = self.fetch_all("SELECT setting_key, text_value, binary_value FROM app_settings")
        return {key: (to_bytes(binary) if binary is not None else text)
                for key, text, binary in rows}

    def save_setting(self, key, value):
        """Save one setting. Bytes (a picture) go in binary_value, text in text_value."""
        if isinstance(value, (bytes, bytearray)):
            text, binary = None, psycopg2.Binary(bytes(value))
        else:
            text, binary = (None if value is None else str(value)), None
        self.execute(
            """INSERT INTO app_settings (setting_key, text_value, binary_value)
               VALUES (%s, %s, %s)
               ON CONFLICT (setting_key) DO UPDATE SET
                   text_value = EXCLUDED.text_value, binary_value = EXCLUDED.binary_value""",
            (key, text, binary))


    # DATABASE FEATURES SHOWN IN THE APP (views, functions and the audit trigger)

    def load_department_summary(self):
        """One row per department from the view v_department_summary."""
        return self.fetch_all(
            """SELECT department_id, name, doctors, services, visits, patients, income
               FROM v_department_summary ORDER BY department_id""")

    def load_patient_fees(self, limit=10):
        """The patients with the highest total fees, worked out by fn_patient_total_fees()."""
        return self.fetch_all(
            """SELECT person_id, first_name || ' ' || last_name,
                      fn_age(date_of_birth) AS age,
                      fn_patient_total_fees(person_id) AS total
               FROM patients
               WHERE fn_patient_total_fees(person_id) > 0
               ORDER BY total DESC, person_id
               LIMIT %s""", (limit,))

    def load_audit_log(self, limit=200):
        """The latest changes to medical records, written by the trigger records_audit_log."""
        return self.fetch_all(
            """SELECT changed_at, action, record_id, patient_id, doctor_id,
                      old_diagnosis, new_diagnosis, changed_by
               FROM medical_records_audit ORDER BY audit_id DESC LIMIT %s""", (limit,))


# TEST: run "py database.py" to check the connection on its own

if __name__ == "__main__":
    try:
        db = Database()
        db.connect()
        db.create_tables()
        print("Connected to PostgreSQL and the tables are ready.")
        print("Patients in the database:", len(db.load_patients()))
        print("Medical records in the database:", len(db.load_records()))
        print("User accounts:", db.count_users())
        db.close()
    except DatabaseError as error:
        print("Database problem:")
        print(error)
