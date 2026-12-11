# auth.py - Patient Records Management System
# user accounts, roles and permissions

# Roles:
#   Admin   - everything, including user accounts and hospital settings
#   Staff   - manages all records (patients, doctors, departments, services, visits)
#   Doctor  - VIEWS the departments and services, and writes medical records for
#             their own patients (only their own records)
#   Patient - can only VIEW and print their own medical records

# Passwords are NEVER stored as plain text. Each password is turned into
# a "hash" with PBKDF2-SHA256 and a random salt, using only Python's
# built-in libraries. To check a password at log in, it is hashed again
# with the same salt and the two hashes are compared.

import hashlib
import hmac
import math
import os
import re
import time

from models import Person


class User:
    """An account that can log in to the app."""

    ROLES = ("Admin", "Staff", "Doctor", "Patient")     # tuple: the roles never change
    LINKED_ROLES = ("Doctor", "Patient")                # roles tied to a record
    USERNAME_PATTERN = re.compile(r"[a-z0-9_.]{3,30}")
    HASH_ITERATIONS = 200_000                             # makes guessing passwords slow
    MAX_AVATAR_BYTES = 2_000_000                          # profile pictures up to about 2 MB

    total_users = 0

    def __init__(self, username, full_name, email, password_hash, salt, role="Staff",
                 linked_id=None, avatar=None):
        username = str(username).strip().lower()
        if not User.is_valid_username(username):
            raise ValueError("Username must be 3 to 30 characters, using only letters, "
                             "numbers, _ or .")
        if role not in User.ROLES:
            raise ValueError(f"Role must be one of: {', '.join(User.ROLES)}.")
        linked_id = str(linked_id).strip().upper() if linked_id else None
        if role in User.LINKED_ROLES and not linked_id:
            raise ValueError(f"A {role} account must be linked to a {role.lower()} record.")
        self.__username = username
        self.__password_hash = str(password_hash)
        self.__salt = str(salt)
        self.__role = role
        self.__linked_id = linked_id if role in User.LINKED_ROLES else None
        self.full_name = full_name
        self.email = email
        self.avatar = avatar
        User.total_users += 1

    # ---------- Getters and setters (encapsulation) ----------
    @property
    def username(self):
        return self.__username

    @property
    def role(self):
        return self.__role

    @property
    def linked_id(self):
        """The patient ID or the doctor's staff ID (None for Admin/Staff)."""
        return self.__linked_id

    @property
    def full_name(self):
        return self.__full_name

    @full_name.setter
    def full_name(self, value):
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("Full name cannot be empty.")
        self.__full_name = value

    @property
    def email(self):
        return self.__email

    @email.setter
    def email(self, value):
        value = str(value).strip().lower()
        if not Person.is_valid_email(value):         # reuses Person's static method
            raise ValueError(f"'{value}' is not a valid email address.")
        self.__email = value

    @property
    def avatar(self):
        """The profile picture as PNG bytes, or None."""
        return self.__avatar

    @avatar.setter
    def avatar(self, value):
        if value is not None:
            value = bytes(value)
            if len(value) > User.MAX_AVATAR_BYTES:
                raise ValueError("That picture is too large. Please choose one under 2 MB.")
        self.__avatar = value or None

    @property
    def first_name(self):
        return self.__full_name.split()[0]

    @property
    def initials(self):
        parts = self.__full_name.split()
        return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()

    @property
    def is_admin(self):
        return self.__role == "Admin"

    @property
    def can_edit_records(self):
        """Admin and Staff may add, update and delete every kind of record."""
        return self.__role in ("Admin", "Staff")

    @property
    def can_write_medical_records(self):
        """Admin, Staff and Doctors may write medical records (doctors only their own)."""
        return self.__role in ("Admin", "Staff", "Doctor")

    # ---------- Passwords ----------
    def check_password(self, password):
        """True if the password matches. compare_digest avoids timing attacks."""
        attempt = User.hash_password(password, self.__salt)
        return hmac.compare_digest(attempt, self.__password_hash)

    def set_password(self, new_password):
        """Replace the password (it is checked against the rules, then hashed)."""
        User.check_password_rules(new_password)
        self.__salt = os.urandom(16).hex()
        self.__password_hash = User.hash_password(new_password, self.__salt)

    @staticmethod
    def hash_password(password, salt_hex):
        return hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"),
                                   bytes.fromhex(salt_hex), User.HASH_ITERATIONS).hex()

    @staticmethod
    def password_rules(password):
        """Each rule as (description, passed). Used by sign up and the live checklist."""
        password = str(password)
        return (
            ("At least 8 characters", len(password) >= 8),
            ("Contains a letter", any(ch.isalpha() for ch in password)),
            ("Contains a number", any(ch.isdigit() for ch in password)),
        )

    @staticmethod
    def check_password_rules(password):
        missing = [rule.lower() for rule, passed in User.password_rules(password) if not passed]
        if missing:
            raise ValueError("Your password needs: " + ", ".join(missing) + ".")

    @staticmethod
    def is_valid_username(username):
        return bool(User.USERNAME_PATTERN.fullmatch(username))

    @classmethod
    def create(cls, username, full_name, email, password, role="Staff", linked_id=None):
        """Make a brand-new user from a plain password (hashes it with a new salt)."""
        cls.check_password_rules(password)
        salt = os.urandom(16).hex()
        return cls(username, full_name, email, cls.hash_password(password, salt), salt,
                   role, linked_id)

    @classmethod
    def get_total_users(cls):
        return cls.total_users

    def to_tuple(self):
        """What is saved in the users table (the plain password is never included)."""
        return (self.username, self.full_name, self.email, self.__password_hash,
                self.__salt, self.role, self.linked_id, self.avatar)

    def __str__(self):
        return f"{self.full_name} ({self.username}, {self.role})"



# Scope: which records a logged-in user is allowed to see.
# The base class allows everything; the child classes narrow it down.
# (Inheritance + polymorphism: pages just call scope.record(r) and the
#  right version runs for Admin/Staff, Doctor or Patient.)

class Scope:
    """Admin and Staff: every record is visible."""

    description = "all records"

    def department(self, department):
        return True

    def doctor(self, doctor):
        return True

    def patient(self, patient):
        return True

    def service(self, service):
        return True

    def record(self, record):
        return True


class DoctorScope(Scope):
    """A doctor sees every department and service, but only their own medical
    records and the patients they have treated."""

    def __init__(self, manager, doctor_id):
        self.__manager = manager
        self.__doctor_id = doctor_id
        self.description = "your patients"

    @property
    def doctor_id(self):
        return self.__doctor_id

    def doctor(self, doctor):
        return doctor.person_id == self.__doctor_id

    def patient(self, patient):
        return any(r.doctor.person_id == self.__doctor_id
                   for r in self.__manager.get_records_for_patient(patient.person_id))

    def record(self, record):
        return record.doctor.person_id == self.__doctor_id


class PatientScope(Scope):
    """A patient sees only themself, their own records and their doctors."""

    def __init__(self, manager, patient_id):
        self.__manager = manager
        self.__patient_id = patient_id
        self.description = "your records"

    def department(self, department):
        return False

    def service(self, service):
        return False

    def doctor(self, doctor):
        return any(r.doctor is doctor
                   for r in self.__manager.get_records_for_patient(self.__patient_id))

    def patient(self, patient):
        return patient.person_id == self.__patient_id

    def record(self, record):
        return record.patient.person_id == self.__patient_id


def scope_for(user, manager):
    """The right Scope object for a user's role."""
    if user.role == "Doctor":
        return DoctorScope(manager, user.linked_id)
    if user.role == "Patient":
        return PatientScope(manager, user.linked_id)
    return Scope()



# AuthService: sign up, log in, and managing accounts

class AuthService:
    """Signs users up and logs them in. Uses the database, or memory when offline."""

    MAX_ATTEMPTS = 5          # wrong passwords allowed before a short lock
    LOCK_SECONDS = 30

    def __init__(self, database=None, manager=None):
        self.__db = database
        self.__manager = manager          # used to check patient and doctor records
        self.__users = {}                 # only used when there is no database
        self.__failed = {}                # username -> (failed count, locked until)

    @property
    def is_offline(self):
        return self.__db is None

    # ---------- Finding accounts ----------
    def has_users(self):
        if self.__db:
            return self.__db.count_users() > 0
        return bool(self.__users)

    def find_user(self, username_or_email):
        key = str(username_or_email).strip().lower()
        if not key:
            return None
        if self.__db:
            row = self.__db.find_user(key)
            return User(*row) if row else None
        for user in self.__users.values():
            if key in (user.username, user.email):
                return user
        return None

    def find_user_by_link(self, linked_id):
        linked_id = str(linked_id).strip().upper()
        if self.__db:
            row = self.__db.find_user_by_link(linked_id)
            return User(*row) if row else None
        for user in self.__users.values():
            if user.linked_id == linked_id:
                return user
        return None

    def all_users(self):
        if self.__db:
            return [User(*row) for row in self.__db.load_users()]
        return sorted(self.__users.values(), key=lambda u: (u.role, u.username))

    def __save(self, user):
        if self.__db:
            self.__db.save_user(user)
        else:
            self.__users[user.username] = user

    # ---------- Checking a patient or doctor record ----------
    def __find_record(self, role, record_id, email):
        """Return the Patient or Doctor whose ID AND email match, or raise ValueError."""
        if self.__manager is None:
            raise ValueError("Records are not available, so this account can't be checked.")
        record_id = str(record_id).strip().upper()
        if role == "Patient":
            record = self.__manager.find_patient(record_id)
            label = "patient ID"
        else:
            record = self.__manager.find_doctor(record_id)
            label = "staff ID"
        if record is None or record.email != str(email).strip().lower():
            # One message for both cases, so nobody can test which IDs exist
            raise ValueError(f"That {label} and email don't match our records. Use the "
                             f"email the hospital has for you, or ask the Admin.")
        if self.find_user_by_link(record.person_id):
            raise ValueError(f"An account already exists for {record_id}. Log in instead, "
                             "or ask the Admin to reset the password.")
        return record

    def __check_new_names(self, user):
        if self.find_user(user.username):
            raise ValueError(f"The username '{user.username}' is already taken.")
        if self.find_user(user.email):
            raise ValueError("An account with that email already exists.")

    # ---------- Sign up (on the log in screen) ----------
    def sign_up(self, account_type, username, email, password, confirm_password,
                full_name="", record_id=""):
        """account_type: 'Patient', 'Doctor', or 'Admin' (only for the very first account)."""
        if password != confirm_password:
            raise ValueError("The two passwords do not match.")
        if account_type == "Admin":
            if self.has_users():
                raise ValueError("Only the first account can sign up as Admin. "
                                 "Ask the Admin to create staff accounts.")
            user = User.create(username, full_name, email, password, "Admin")
        elif account_type in User.LINKED_ROLES:
            record = self.__find_record(account_type, record_id, email)
            user = User.create(username, record.full_name, email, password,
                               account_type, record.person_id)
        else:
            raise ValueError("Please choose Patient or Doctor.")
        self.__check_new_names(user)
        self.__save(user)
        return user

    # ---------- Log in ----------
    def log_in(self, username_or_email, password):
        key = str(username_or_email).strip().lower()
        if not key or not password:
            raise ValueError("Please enter your username (or email) and password.")

        count, locked_until = self.__failed.get(key, (0, 0.0))
        wait = locked_until - time.monotonic()
        if wait > 0:
            raise ValueError(f"Too many failed attempts. Try again in {math.ceil(wait)} seconds.")

        user = self.find_user(key)
        if user is None or not user.check_password(password):
            count += 1
            if count >= AuthService.MAX_ATTEMPTS:
                self.__failed[key] = (0, time.monotonic() + AuthService.LOCK_SECONDS)
                raise ValueError("Too many failed attempts. Please wait "
                                 f"{AuthService.LOCK_SECONDS} seconds and try again.")
            self.__failed[key] = (count, 0.0)
            # Same message either way, so nobody can find out which usernames exist
            raise ValueError("Incorrect username or password.")

        self.__failed.pop(key, None)
        return user

    # ---------- Your own account (Settings page) ----------
    def update_profile(self, user, full_name, email, avatar):
        """Change your name, email and picture. If saving fails, nothing changes."""
        old = (user.full_name, user.email, user.avatar)
        try:
            user.full_name = full_name
            user.email = email
            user.avatar = avatar
            other = self.find_user(user.email)
            if other is not None and other.username != user.username:
                raise ValueError("Another account already uses that email.")
            self.__save(user)
        except Exception:
            user.full_name, user.email, user.avatar = old
            raise

    def change_password(self, user, current_password, new_password, confirm_password):
        if not user.check_password(current_password):
            raise ValueError("Your current password is not correct.")
        if new_password != confirm_password:
            raise ValueError("The two new passwords do not match.")
        if new_password == current_password:
            raise ValueError("The new password must be different from the current one.")
        user.set_password(new_password)
        self.__save(user)

    # ---------- Admin only (Accounts page) ----------
    @staticmethod
    def __require_admin(admin):
        if admin is None or not admin.is_admin:
            raise ValueError("Only the Admin can manage accounts.")

    def create_account(self, admin, role, username, full_name, email, password,
                       record_id=""):
        """The Admin makes an account for anyone, with a starting password."""
        AuthService.__require_admin(admin)
        if role in User.LINKED_ROLES:
            record = self.__find_record(role, record_id, email)
            user = User.create(username, record.full_name, email, password, role,
                               record.person_id)
        else:
            user = User.create(username, full_name, email, password, role)
        self.__check_new_names(user)
        self.__save(user)
        return user

    def reset_password(self, admin, username, new_password):
        AuthService.__require_admin(admin)
        user = self.find_user(username)
        if user is None:
            raise ValueError(f"No account called '{username}'.")
        user.set_password(new_password)
        self.__save(user)
        return user

    def delete_account(self, admin, username):
        AuthService.__require_admin(admin)
        user = self.find_user(username)
        if user is None:
            raise ValueError(f"No account called '{username}'.")
        if user.username == admin.username:
            raise ValueError("You can't delete your own account while you are logged in.")
        if self.__db:
            self.__db.delete_user(user.username)
        else:
            del self.__users[user.username]



# TESTS: only run when this file is run directly (py auth.py)

if __name__ == "__main__":
    from manager import PatientManager
    records = PatientManager()
    records.load_sample_data()
    auth = AuthService(manager=records)                  # memory only, no database

    admin = auth.sign_up("Admin", "admin", "admin@lifecare.example.com",
                         "Hospital2026", "Hospital2026", full_name="Records Office")
    print("Signed up:", admin)
    print("Stored hash (first 16 characters):", admin.to_tuple()[3][:16], "...")

    patient = auth.sign_up("Patient", "isatu", "isatu.kamara21@example.com",
                           "Health2026", "Health2026", record_id="PAT001")
    print("Signed up:", patient, "| linked to", patient.linked_id)
    doctor = auth.create_account(admin, "Doctor", "drkamara", "", "dr.abu.kamara@example.com",
                                 "Clinic2026", record_id="DOC001")
    print("Admin created:", doctor, "| linked to", doctor.linked_id)
    print("Logged in with email:", auth.log_in("Isatu.Kamara21@example.com", "Health2026"))

    doctor_scope = scope_for(doctor, records)
    print("Doctor can see records:",
          len([r for r in records.get_all_records() if doctor_scope.record(r)]),
          "| patients:", len([p for p in records.get_all_patients() if doctor_scope.patient(p)]))
    patient_scope = scope_for(patient, records)
    print("Patient can see records:",
          len([r for r in records.get_all_records() if patient_scope.record(r)]))

    try:
        auth.sign_up("Patient", "pretender", "someone@gmail.com", "abc12345", "abc12345",
                     record_id="PAT001")
    except ValueError as error:
        print("Error:", error)                      # email doesn't match the record

    try:
        auth.sign_up("Patient", "isatu2", "isatu.kamara21@example.com", "abc12345",
                     "abc12345", record_id="PAT001")
    except ValueError as error:
        print("Error:", error)                      # that patient already has an account

    try:
        auth.sign_up("Admin", "boss", "boss@example.com", "abc12345", "abc12345",
                     full_name="Boss")
    except ValueError as error:
        print("Error:", error)                      # only the first account can be Admin

    try:
        auth.log_in("admin", "wrong-password")
    except ValueError as error:
        print("Error:", error)                      # wrong password
