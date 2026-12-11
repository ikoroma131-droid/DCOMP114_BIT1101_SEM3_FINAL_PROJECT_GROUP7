# models.py - Patient Records Management System
# All the domain classes (OOP part of the project).

from abc import ABC, abstractmethod
from datetime import date


def to_date(value, label):
    """Accept a date object or text like "2026-12-15" and return a date."""
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        raise ValueError(f"{label} must be written as YYYY-MM-DD, e.g. 2026-12-15.") from None


# Person, Patient, Doctor

class Person(ABC):
    """Abstract parent class for every person in the system."""

    # Class attribute: ONE value shared by all Person objects
    total_people = 0

    def __init__(self, person_id, first_name, last_name, email, phone):
        # The ID is set once here. It has no setter, so it can't be changed later.
        person_id = str(person_id).strip().upper()
        if not person_id:
            raise ValueError("ID cannot be empty.")
        self.__person_id = person_id

        # These lines use the setters below, so the values are checked
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.phone = phone

        Person.total_people += 1

    # ---------- Getters and setters (encapsulation) ----------
    @property
    def person_id(self):
        return self.__person_id

    @property
    def first_name(self):
        return self.__first_name

    @first_name.setter
    def first_name(self, value):
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("First name cannot be empty.")
        self.__first_name = value

    @property
    def last_name(self):
        return self.__last_name

    @last_name.setter
    def last_name(self, value):
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("Last name cannot be empty.")
        self.__last_name = value

    @property
    def email(self):
        return self.__email

    @email.setter
    def email(self, value):
        value = str(value).strip().lower()
        if not Person.is_valid_email(value):
            raise ValueError(f"'{value}' is not a valid email address.")
        self.__email = value

    @property
    def phone(self):
        return self.__phone

    @phone.setter
    def phone(self, value):
        value = " ".join(str(value).split())
        if not Person.is_valid_phone(value):
            raise ValueError(f"'{value}' is not a valid phone number. Use digits, spaces "
                             "and an optional + at the start, e.g. +232 76 123 456.")
        self.__phone = value

    @property
    def full_name(self):
        return f"{self.__first_name} {self.__last_name}"

    # ---------- Static methods ----------
    @staticmethod
    def is_valid_email(email):
        """Return True if the email has one @ and a dot in the part after it."""
        if email.count("@") != 1:
            return False
        name, domain = email.split("@")
        return (len(name) > 0 and "." in domain
                and not domain.startswith(".") and not domain.endswith("."))

    @staticmethod
    def is_valid_phone(phone):
        """6 to 15 digits, with spaces or dashes allowed and an optional + at the start."""
        digits = phone[1:] if phone.startswith("+") else phone
        if not digits or any(not (ch.isdigit() or ch in " -") for ch in digits):
            return False
        count = sum(ch.isdigit() for ch in digits)
        return 6 <= count <= 15 and len(phone) <= 20

    # ---------- Class method ----------
    @classmethod
    def get_total_people(cls):
        return cls.total_people

    # ---------- Abstract methods: every child class MUST write these ----------
    @abstractmethod
    def get_role(self):
        pass

    @abstractmethod
    def display_info(self):
        # Shared part. Child classes add their own details on top of this.
        return (f"ID: {self.person_id}\nName: {self.full_name}\nEmail: {self.email}\n"
                f"Phone: {self.phone}")

    def __str__(self):
        return f"{self.get_role()}: {self.full_name} ({self.person_id})"


class Patient(Person):
    """A patient. Inherits from Person (single inheritance)."""

    GENDERS = ("Female", "Male")
    BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")

    # Class attribute: counts Patient objects only
    total_patients = 0

    def __init__(self, person_id, first_name, last_name, email, phone, gender,
                 date_of_birth, blood_group, address):
        # 1. Send the shared details up to Person's __init__
        super().__init__(person_id, first_name, last_name, email, phone)
        # 2. Then add what only a Patient has (through the setters below)
        self.gender = gender
        self.date_of_birth = date_of_birth
        self.blood_group = blood_group
        self.address = address
        Patient.total_patients += 1

    @property
    def gender(self):
        return self.__gender

    @gender.setter
    def gender(self, value):
        value = str(value).strip().capitalize()
        if value not in Patient.GENDERS:
            raise ValueError("Gender must be Female or Male.")
        self.__gender = value

    @property
    def date_of_birth(self):
        return self.__date_of_birth

    @date_of_birth.setter
    def date_of_birth(self, value):
        value = to_date(value, "Date of birth")
        if value > date.today():
            raise ValueError("Date of birth can't be in the future.")
        if value.year < 1900:
            raise ValueError("Date of birth must be after 1900.")
        self.__date_of_birth = value

    @property
    def blood_group(self):
        return self.__blood_group

    @blood_group.setter
    def blood_group(self, value):
        value = str(value).strip().upper()
        if value not in Patient.BLOOD_GROUPS:
            raise ValueError(f"Blood group must be one of: {', '.join(Patient.BLOOD_GROUPS)}.")
        self.__blood_group = value

    @property
    def address(self):
        return self.__address

    @address.setter
    def address(self, value):
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("Address cannot be empty.")
        self.__address = value

    def age_on(self, day):
        """Age in whole years on a given day (the same as fn_age() in the database)."""
        born = self.date_of_birth
        return day.year - born.year - ((day.month, day.day) < (born.month, born.day))

    @property
    def age(self):
        return self.age_on(date.today())

    @staticmethod
    def age_group(age):
        """The same groups as fn_age_group() in the database."""
        if age < 13:
            return "Child (0-12)"
        if age < 18:
            return "Teen (13-17)"
        if age < 60:
            return "Adult (18-59)"
        return "Senior (60+)"

    @classmethod
    def get_total_patients(cls):
        return cls.total_patients

    # ---------- Overriding the abstract methods from Person ----------
    def get_role(self):
        return "Patient"

    def display_info(self):
        # super().display_info() gives us ID, name, email and phone from Person
        return (super().display_info()
                + f"\nGender: {self.gender}\nDate of birth: {self.date_of_birth} "
                  f"(age {self.age})\nBlood group: {self.blood_group}\nAddress: {self.address}")


class Doctor(Person):
    """A doctor. Person -> Patient and Person -> Doctor = hierarchical inheritance."""

    # Class attribute: counts Doctor objects only
    total_doctors = 0

    def __init__(self, person_id, first_name, last_name, email, phone, specialisation,
                 department):
        super().__init__(person_id, first_name, last_name, email, phone)
        self.specialisation = specialisation
        self.__department = None
        self.assign_department(department)
        Doctor.total_doctors += 1

    @property
    def specialisation(self):
        return self.__specialisation

    @specialisation.setter
    def specialisation(self, value):
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("Specialisation cannot be empty.")
        self.__specialisation = value

    @property
    def department(self):
        return self.__department

    # ---------- Object interaction: a Doctor holds a Department object ----------
    def assign_department(self, department):
        if not isinstance(department, Department):
            raise TypeError("A doctor must belong to a Department object.")
        self.__department = department

    @property
    def title_name(self):
        return f"Dr. {self.full_name}"

    @classmethod
    def get_total_doctors(cls):
        return cls.total_doctors

    # ---------- Overriding the abstract methods from Person ----------
    def get_role(self):
        return "Doctor"

    def display_info(self):
        return (super().display_info()
                + f"\nSpecialisation: {self.specialisation}\nDepartment: {self.department.name}")


# Department and Service

class Department:
    """A hospital department, for example Paediatrics or Radiology."""

    total_departments = 0

    def __init__(self, department_id, name, location, phone):
        department_id = str(department_id).replace(" ", "").upper()
        if not Department.is_valid_id(department_id):
            raise ValueError(f"'{department_id}' is not a valid department ID. It must be DEP "
                             "followed by 3 digits, e.g. DEP007.")
        self.__department_id = department_id
        self.name = name
        self.location = location
        self.phone = phone
        Department.total_departments += 1

    @property
    def department_id(self):
        return self.__department_id

    @property
    def name(self):
        return self.__name

    @name.setter
    def name(self, value):
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("Department name cannot be empty.")
        self.__name = value

    @property
    def location(self):
        return self.__location

    @location.setter
    def location(self, value):
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("Location cannot be empty.")
        self.__location = value

    @property
    def phone(self):
        return self.__phone

    @phone.setter
    def phone(self, value):
        value = " ".join(str(value).split())
        if not Person.is_valid_phone(value):          # reuses Person's static method
            raise ValueError(f"'{value}' is not a valid phone number.")
        self.__phone = value

    @staticmethod
    def is_valid_id(department_id):
        """DEP followed by 3 digits, e.g. DEP001 (the same CHECK as the database)."""
        return (len(department_id) == 6 and department_id.startswith("DEP")
                and department_id[3:].isdigit())

    @classmethod
    def get_total_departments(cls):
        return cls.total_departments

    def display_info(self):
        return (f"Department: {self.department_id} - {self.name}\n"
                f"Location: {self.location}\nPhone: {self.phone}")

    def __str__(self):
        return f"{self.department_id} - {self.name}"


class Service:
    """Something the hospital provides (a consultation, a test, a scan), with its fee."""

    total_services = 0

    def __init__(self, service_id, name, department, fee):
        service_id = str(service_id).strip().upper()
        if not service_id:
            raise ValueError("Service ID cannot be empty.")
        if not isinstance(department, Department):
            raise TypeError("A service must belong to a Department object.")
        self.__service_id = service_id
        self.__department = department
        self.name = name
        self.fee = fee
        Service.total_services += 1

    @property
    def service_id(self):
        return self.__service_id

    @property
    def department(self):
        return self.__department

    @property
    def name(self):
        return self.__name

    @name.setter
    def name(self, value):
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("Service name cannot be empty.")
        self.__name = value

    @property
    def fee(self):
        return self.__fee

    @fee.setter
    def fee(self, value):
        try:
            value = round(float(value), 2)
        except (TypeError, ValueError):
            raise ValueError("Fee must be a number.") from None
        if value < 0:
            raise ValueError("Fee can't be below 0.")
        self.__fee = value

    @classmethod
    def get_total_services(cls):
        return cls.total_services

    def display_info(self):
        return (f"Service: {self.service_id} - {self.name}\n"
                f"Department: {self.department.name}\nFee: Le {self.fee:,.2f}")

    def __str__(self):
        return f"{self.service_id} - {self.name}"


# MedicalRecord

class MedicalRecord:
    """One visit: a Patient receives a Service from a Doctor on a day."""

    total_records = 0

    def __init__(self, record_id, patient, service, doctor, visit_date, diagnosis, notes=""):
        record_id = str(record_id).strip().upper()
        if not record_id:
            raise ValueError("Record ID cannot be empty.")
        if not isinstance(patient, Patient):
            raise TypeError("A medical record must belong to a Patient object.")
        if not isinstance(service, Service):
            raise TypeError("A medical record needs a Service object.")
        self.__record_id = record_id
        self.__patient = patient
        self.__service = service
        self.__doctor = None
        self.__visit_date = None
        self.doctor = doctor               # set through the setters, so they are checked
        self.visit_date = visit_date
        self.diagnosis = diagnosis
        self.notes = notes
        MedicalRecord.total_records += 1

    @property
    def record_id(self):
        return self.__record_id

    @property
    def patient(self):
        return self.__patient

    @property
    def service(self):
        return self.__service

    @property
    def doctor(self):
        return self.__doctor

    @doctor.setter
    def doctor(self, value):
        if not isinstance(value, Doctor):
            raise TypeError("A medical record must be written by a Doctor object.")
        if not MedicalRecord.doctor_can_give(value, self.__service):
            raise ValueError(f"{value.title_name} works in {value.department.name}, but "
                             f"{self.__service.name} is a {self.__service.department.name} "
                             "service. Choose a doctor from that department.")
        self.__doctor = value

    @property
    def visit_date(self):
        return self.__visit_date

    @visit_date.setter
    def visit_date(self, value):
        value = to_date(value, "Visit date")
        if not MedicalRecord.is_valid_visit_date(value, self.__patient.date_of_birth):
            if value > date.today():
                raise ValueError("The visit date can't be in the future.")
            raise ValueError(f"The visit date can't be before {self.__patient.full_name} "
                             f"was born ({self.__patient.date_of_birth}).")
        self.__visit_date = value

    @property
    def diagnosis(self):
        return self.__diagnosis

    @diagnosis.setter
    def diagnosis(self, value):
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("Diagnosis cannot be empty.")
        if len(value) > 200:
            raise ValueError("Diagnosis must be 200 characters or fewer.")
        self.__diagnosis = value

    @property
    def notes(self):
        return self.__notes

    @notes.setter
    def notes(self, value):
        value = " ".join(str(value or "").split())
        if len(value) > 500:
            raise ValueError("Notes must be 500 characters or fewer.")
        self.__notes = value

    @property
    def fee(self):
        return self.__service.fee

    @property
    def age_at_visit(self):
        return self.__patient.age_on(self.__visit_date)

    # ---------- Static methods: the same rules as the database triggers ----------
    @staticmethod
    def is_valid_visit_date(visit_date, date_of_birth):
        """Not in the future and not before the patient was born (trigger 1)."""
        return date_of_birth <= visit_date <= date.today()

    @staticmethod
    def doctor_can_give(doctor, service):
        """A doctor can only record a service from their own department (trigger 2)."""
        return doctor.department.department_id == service.department.department_id

    @classmethod
    def get_total_records(cls):
        return cls.total_records

    def to_tuple(self):
        """An immutable copy of the record, ready to save to the database."""
        return (self.record_id, self.patient.person_id, self.service.service_id,
                self.doctor.person_id, self.visit_date, self.diagnosis, self.notes)

    def display_info(self):
        return (f"Record {self.record_id} ({self.visit_date})\n"
                f"Patient: {self.patient.full_name}\nService: {self.service.name}\n"
                f"Doctor: {self.doctor.title_name}\nDiagnosis: {self.diagnosis}\n"
                f"Notes: {self.notes or '-'}\nFee: Le {self.fee:,.2f}")

    def __str__(self):
        return f"{self.record_id}: {self.patient.full_name} - {self.diagnosis}"



# TESTS: only run when this file is run directly (py models.py)
if __name__ == "__main__":
    print("----- Department and service -----")
    general = Department("dep001", "General Medicine", "Block A, Ground Floor", "+232 76 100 001")
    dental = Department("DEP006", "Dental", "Block C, First Floor", "+232 76 100 006")
    consult = Service("srv001", "General consultation", general, 150)
    print(general.display_info())
    print(consult.display_info())

    print("\n----- People -----")
    p1 = Patient("pat001", "Isatu", "Kamara", "Isatu.Kamara21@Example.com", "+232 78 675 803",
                 "female", "1975-01-14", "o+", "74 Old Railway Line, Calaba Town, Freetown")
    d1 = Doctor("doc001", "Abu Bakarr", "Kamara", "dr.abu.kamara@example.com",
                "+232 76 201 307", "General Practice", general)
    print(p1)
    print(d1)
    print(p1.display_info())

    print("\n----- Medical record -----")
    r1 = MedicalRecord("rec001", p1, consult, d1, "2026-11-02", "Malaria", "Prescribed ACT")
    print(r1.display_info())
    print("As a tuple:", r1.to_tuple())

    print("\n----- Polymorphism: the same call, a different answer -----")
    for person in (p1, d1):
        print(person.get_role(), "->", person.display_info().splitlines()[-1])

    print("\n----- Counters (class methods) -----")
    print("People:", Person.get_total_people(),
          "| Patients:", Patient.get_total_patients(),
          "| Doctors:", Doctor.get_total_doctors())
    print("Departments:", Department.get_total_departments(),
          "| Services:", Service.get_total_services(),
          "| Records:", MedicalRecord.get_total_records())

    print("\n----- Encapsulation blocks bad data -----")
    try:
        p1.blood_group = "C+"                          # not a real blood group
    except ValueError as error:
        print("Error:", error)

    try:
        p1.person_id = "PAT999"                        # ID is read-only
    except AttributeError as error:
        print("Error:", error)

    try:
        Department("D1", "Bad code", "Nowhere", "+232 76 000 000")   # must be DEP + 3 digits
    except ValueError as error:
        print("Error:", error)

    try:
        dentist = Doctor("DOC010", "Aminata", "Koroma", "dr.aminata@example.com",
                         "+232 76 210 370", "Dentistry", dental)
        MedicalRecord("REC002", p1, consult, dentist, "2026-11-03", "Malaria")
    except ValueError as error:
        print("Error:", error)                          # wrong department

    try:
        MedicalRecord("REC003", p1, consult, d1, "2099-01-01", "Malaria")   # future date
    except ValueError as error:
        print("Error:", error)

    try:
        Person("P001", "Test", "User", "test@mail.com", "+232 76 000 000")  # abstract class
    except TypeError as error:
        print("Error:", error)
