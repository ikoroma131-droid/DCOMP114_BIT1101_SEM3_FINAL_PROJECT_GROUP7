# manager.py - Patient Records Management System
# PatientManager - data structures and CRUD
# PatientManager keeps every object in memory using dictionaries and a list,
# and gives the GUI simple methods to Add, Update, Delete and Display them.
# If it is given a Database, every change is also saved to PostgreSQL.

from collections import Counter

from models import Department, Doctor, MedicalRecord, Patient, Service, to_date


class PatientManager:
    """Stores and manages all departments, doctors, patients, services and medical records."""

    def __init__(self, database=None):
        # The Database object (or None = keep data in memory only)
        self.__db = database
        # Dictionaries: find any object instantly by its ID   {ID: object}
        self.__departments = {}
        self.__doctors = {}
        self.__patients = {}
        self.__services = {}
        # List: medical records are kept in the order they were added
        self.__records = []


    # Private helpers (used by the update methods)

    @staticmethod
    def __apply_changes(obj, changes, save=None):
        """Change several attributes at once, then save. If anything fails, undo it all."""
        old_values = {}
        try:
            for name, value in changes.items():
                prop = getattr(type(obj), name, None)
                if not isinstance(prop, property) or prop.fset is None:
                    raise ValueError(f"'{name}' cannot be changed.")
                old_values[name] = getattr(obj, name)
                setattr(obj, name, value)          # goes through the setter = validation
            if save is not None:
                save(obj)                          # write the new values to PostgreSQL
        except Exception:
            for name, value in reversed(list(old_values.items())):   # undo what changed
                setattr(obj, name, value)
            raise

    def __saver(self, method_name):
        """The Database save method to use, or None when there is no database."""
        return getattr(self.__db, method_name) if self.__db else None

    @staticmethod
    def __clean_id(value):
        return str(value).strip().upper()


    # DEPARTMENTS

    def add_department(self, department):
        if not isinstance(department, Department):
            raise TypeError("Only a Department object can be added.")
        if department.department_id in self.__departments:
            raise ValueError(f"The department {department.department_id} already exists.")
        if any(d.name.lower() == department.name.lower() for d in self.__departments.values()):
            raise ValueError(f"There is already a department called {department.name}.")
        if self.__db:
            self.__db.save_department(department)  # save first: if it fails, nothing changes
        self.__departments[department.department_id] = department

    def find_department(self, department_id):
        return self.__departments.get(self.__clean_id(department_id))

    def update_department(self, department_id, **changes):
        department = self.find_department(department_id)
        if department is None:
            raise ValueError(f"No department with ID {department_id}.")
        new_name = " ".join(str(changes.get("name", department.name)).split()).lower()
        if any(d is not department and d.name.lower() == new_name
               for d in self.__departments.values()):
            raise ValueError(f"There is already a department called {changes['name']}.")
        self.__apply_changes(department, changes, self.__saver("save_department"))

    def delete_department(self, department_id):
        department = self.find_department(department_id)
        if department is None:
            raise ValueError(f"No department with ID {department_id}.")
        staff = [d.person_id for d in self.__doctors.values() if d.department is department]
        if staff:
            raise ValueError(f"{department.name} still has doctors ({', '.join(staff)}). "
                             "Move them to another department first.")
        offered = [s.service_id for s in self.__services.values() if s.department is department]
        if offered:
            raise ValueError(f"{department.name} still has services ({', '.join(offered)}). "
                             "Delete those first.")
        if self.__db:
            self.__db.delete_department(department.department_id)
        del self.__departments[department.department_id]

    def get_all_departments(self):
        return list(self.__departments.values())


    # DOCTORS

    def add_doctor(self, doctor):
        if not isinstance(doctor, Doctor):
            raise TypeError("Only a Doctor object can be added.")
        if doctor.person_id in self.__doctors or doctor.person_id in self.__patients:
            raise ValueError(f"The ID {doctor.person_id} is already in use.")
        if doctor.department.department_id not in self.__departments:
            raise ValueError(f"Add the department {doctor.department.department_id} first.")
        if self.__db:
            self.__db.save_doctor(doctor)
        self.__doctors[doctor.person_id] = doctor

    def find_doctor(self, doctor_id):
        return self.__doctors.get(self.__clean_id(doctor_id))

    def update_doctor(self, doctor_id, **changes):
        doctor = self.find_doctor(doctor_id)
        if doctor is None:
            raise ValueError(f"No doctor with ID {doctor_id}.")
        self.__apply_changes(doctor, changes, self.__saver("save_doctor"))

    def move_doctor_to_department(self, doctor_id, department_id):
        """Move a doctor to another department. Not allowed while their records
        belong to services of the old department (trigger 2 in the database)."""
        doctor = self.find_doctor(doctor_id)
        department = self.find_department(department_id)
        if doctor is None:
            raise ValueError(f"No doctor with ID {doctor_id}.")
        if department is None:
            raise ValueError(f"No department with ID {department_id}.")
        if department is doctor.department:
            return
        if self.get_records_for_doctor(doctor.person_id):
            raise ValueError(f"{doctor.title_name} already has medical records in "
                             f"{doctor.department.name}, so they can't be moved to "
                             f"{department.name}.")
        old_department = doctor.department
        doctor.assign_department(department)
        if self.__db:
            try:
                self.__db.save_doctor(doctor)
            except Exception:
                doctor.assign_department(old_department)     # put it back
                raise

    def delete_doctor(self, doctor_id):
        doctor = self.find_doctor(doctor_id)
        if doctor is None:
            raise ValueError(f"No doctor with ID {doctor_id}.")
        if self.get_records_for_doctor(doctor.person_id):
            raise ValueError(f"{doctor.title_name} still has medical records. "
                             "Delete those records first.")
        if self.__db:
            self.__db.delete_doctor(doctor.person_id)
        del self.__doctors[doctor.person_id]

    def get_all_doctors(self):
        return list(self.__doctors.values())


    # PATIENTS

    def add_patient(self, patient):
        if not isinstance(patient, Patient):
            raise TypeError("Only a Patient object can be added.")
        if patient.person_id in self.__patients or patient.person_id in self.__doctors:
            raise ValueError(f"The ID {patient.person_id} is already in use.")
        if self.__db:
            self.__db.save_patient(patient)
        self.__patients[patient.person_id] = patient

    def find_patient(self, patient_id):
        return self.__patients.get(self.__clean_id(patient_id))

    def update_patient(self, patient_id, **changes):
        patient = self.find_patient(patient_id)
        if patient is None:
            raise ValueError(f"No patient with ID {patient_id}.")
        if "date_of_birth" in changes:
            # A visit can't be before the patient was born
            born = to_date(changes["date_of_birth"], "Date of birth")
            visits = self.get_records_for_patient(patient.person_id)
            if visits and born > min(r.visit_date for r in visits):
                raise ValueError(f"{patient.full_name} has a visit on "
                                 f"{min(r.visit_date for r in visits)}, so the date of birth "
                                 "must be on or before that day.")
        self.__apply_changes(patient, changes, self.__saver("save_patient"))

    def delete_patient(self, patient_id):
        patient = self.find_patient(patient_id)
        if patient is None:
            raise ValueError(f"No patient with ID {patient_id}.")
        if self.get_records_for_patient(patient.person_id):
            raise ValueError(f"{patient.full_name} still has medical records. "
                             "Delete those records first.")
        if self.__db:
            self.__db.delete_patient(patient.person_id)
        del self.__patients[patient.person_id]

    def get_all_patients(self):
        return list(self.__patients.values())


    # SERVICES

    def add_service(self, service):
        if not isinstance(service, Service):
            raise TypeError("Only a Service object can be added.")
        if service.service_id in self.__services:
            raise ValueError(f"The service {service.service_id} already exists.")
        if service.department.department_id not in self.__departments:
            raise ValueError(f"Add the department {service.department.department_id} first.")
        if self.__db:
            self.__db.save_service(service)
        self.__services[service.service_id] = service

    def find_service(self, service_id):
        return self.__services.get(self.__clean_id(service_id))

    def update_service(self, service_id, **changes):
        service = self.find_service(service_id)
        if service is None:
            raise ValueError(f"No service with ID {service_id}.")
        self.__apply_changes(service, changes, self.__saver("save_service"))

    def delete_service(self, service_id):
        service = self.find_service(service_id)
        if service is None:
            raise ValueError(f"No service with ID {service_id}.")
        if any(r.service is service for r in self.__records):
            raise ValueError(f"{service.name} has been used in medical records. "
                             "Delete those records first.")
        if self.__db:
            self.__db.delete_service(service.service_id)
        del self.__services[service.service_id]

    def get_all_services(self):
        return list(self.__services.values())


    # MEDICAL RECORDS (stored in a list)

    def add_record(self, record):
        if not isinstance(record, MedicalRecord):
            raise TypeError("Only a MedicalRecord object can be added.")
        if self.find_record(record.record_id) is not None:
            raise ValueError(f"The record {record.record_id} already exists.")
        if record.patient.person_id not in self.__patients:
            raise ValueError(f"Add the patient {record.patient.person_id} first.")
        if record.service.service_id not in self.__services:
            raise ValueError(f"Add the service {record.service.service_id} first.")
        if record.doctor.person_id not in self.__doctors:
            raise ValueError(f"Add the doctor {record.doctor.person_id} first.")
        self.__check_one_per_day(record.patient, record.service, record.visit_date)
        if self.__db:
            self.__db.save_record(record)
        self.__records.append(record)

    def __check_one_per_day(self, patient, service, visit_date, leave_out=None):
        """A patient can only have each service once on the same day.
        (The database checks this too, with UNIQUE one_service_per_patient_per_day.)"""
        for existing in self.__records:
            if (existing.patient is patient and existing.service is service
                    and existing.visit_date == visit_date
                    and existing.record_id != leave_out):
                raise ValueError(f"{patient.full_name} already has {service.name} on "
                                 f"{visit_date} ({existing.record_id}).")

    def find_record(self, record_id):
        record_id = self.__clean_id(record_id)
        for record in self.__records:
            if record.record_id == record_id:
                return record
        return None

    def update_record(self, record_id, **changes):
        """Change the doctor, visit date, diagnosis or notes of a record."""
        record = self.find_record(record_id)
        if record is None:
            raise ValueError(f"No record with ID {record_id}.")
        if "doctor" in changes and not isinstance(changes["doctor"], Doctor):
            changes["doctor"] = self.find_doctor(changes["doctor"] or "")
            if changes["doctor"] is None:
                raise ValueError("Please choose a doctor.")
        if "visit_date" in changes:
            self.__check_one_per_day(record.patient, record.service,
                                     to_date(changes["visit_date"], "Visit date"),
                                     leave_out=record.record_id)
        self.__apply_changes(record, changes, self.__saver("save_record"))

    def delete_record(self, record_id):
        record = self.find_record(record_id)
        if record is None:
            raise ValueError(f"No record with ID {record_id}.")
        if self.__db:
            self.__db.delete_record(record.record_id)
        self.__records.remove(record)

    def get_all_records(self):
        return list(self.__records)        # a copy, so the real list stays protected

    def get_records_for_patient(self, patient_id):
        patient_id = self.__clean_id(patient_id)
        return [r for r in self.__records if r.patient.person_id == patient_id]

    def get_records_for_doctor(self, doctor_id):
        doctor_id = self.__clean_id(doctor_id)
        return [r for r in self.__records if r.doctor.person_id == doctor_id]

    def next_record_id(self):
        """The next free ID, e.g. REC184."""
        numbers = [int(r.record_id[3:]) for r in self.__records
                   if r.record_id.startswith("REC") and r.record_id[3:].isdigit()]
        return f"REC{max(numbers, default=0) + 1:03d}"

    def get_patient_total_fees(self, patient_id):
        """Add up the fees of a patient's visits (the same as fn_patient_total_fees())."""
        return round(sum(r.fee for r in self.get_records_for_patient(patient_id)), 2)

    @staticmethod
    def common_diagnoses(records, count=5):
        """The most common diagnoses in a list of records, as (diagnosis, cases)."""
        return Counter(r.diagnosis for r in records).most_common(count)

    # DISPLAY

    def display_all(self, limit=None):
        """Print every record (or only the first 'limit' of each kind)."""
        sections = (
            ("DEPARTMENTS", self.get_all_departments()),
            ("DOCTORS", self.get_all_doctors()),
            ("PATIENTS", self.get_all_patients()),
            ("SERVICES", self.get_all_services()),
            ("MEDICAL RECORDS", self.get_all_records()),
        )
        for title, items in sections:
            print(f"\n===== {title} ({len(items)}) =====")
            if not items:
                print("(none)")
            for item in items[:limit]:
                print(item)
            if limit is not None and len(items) > limit:
                print(f"... and {len(items) - limit} more")


    # DATABASE: load everything saved in PostgreSQL into memory

    def load_from_database(self):
        """Rebuild all the objects from the database rows (only when the manager is empty)."""
        if not self.__db:
            raise ValueError("There is no database to load from.")
        database, self.__db = self.__db, None      # don't save back what we are loading
        try:
            for row in database.load_departments():
                self.add_department(Department(*row))
            for (person_id, first, last, email, phone, specialisation,
                 department_id) in database.load_doctors():
                self.add_doctor(Doctor(person_id, first, last, email, phone, specialisation,
                                       self.find_department(department_id)))
            for row in database.load_patients():
                self.add_patient(Patient(*row))
            for service_id, name, department_id, fee in database.load_services():
                self.add_service(Service(service_id, name, self.find_department(department_id),
                                         fee))
            for (record_id, patient_id, service_id, doctor_id, visit_date, diagnosis,
                 notes) in database.load_records():
                self.add_record(MedicalRecord(record_id, self.find_patient(patient_id),
                                              self.find_service(service_id),
                                              self.find_doctor(doctor_id),
                                              visit_date, diagnosis, notes))
        finally:
            self.__db = database

    def is_empty(self):
        return not (self.__departments or self.__doctors or self.__patients
                    or self.__services or self.__records)

    def close(self):
        if self.__db:
            self.__db.close()

    # SAMPLE DATA (loaded once, into an empty database)
    # Each record is a tuple, because this starting data never changes.
    # It is the same data as database/sample_data.sql. All names, phone
    # numbers and emails are made up for testing.

    SAMPLE_DEPARTMENTS = (   # ID, name, location, phone
        ("DEP001", "General Medicine", "Block A, Ground Floor", "+232 76 100 001"),
        ("DEP002", "Paediatrics", "Block B, Ground Floor", "+232 76 100 002"),
        ("DEP003", "Maternity and Gynaecology", "Block B, First Floor", "+232 76 100 003"),
        ("DEP004", "Laboratory", "Block A, First Floor", "+232 76 100 004"),
        ("DEP005", "Radiology", "Block C, Ground Floor", "+232 76 100 005"),
        ("DEP006", "Dental", "Block C, First Floor", "+232 76 100 006"),
    )

    SAMPLE_DOCTORS = (   # ID, first name, last name, email, phone, specialisation, department
        ("DOC001", "Abu Bakarr", "Kamara", "dr.abu.kamara@example.com", "+232 76 201 307", "General Practice", "DEP001"),
        ("DOC002", "Fatmata", "Sesay", "dr.fatmata.sesay@example.com", "+232 76 202 314", "Internal Medicine", "DEP001"),
        ("DOC003", "Joseph", "Williams", "dr.joseph.williams@example.com", "+232 76 203 321", "Family Medicine", "DEP001"),
        ("DOC004", "Isatu", "Bangura", "dr.isatu.bangura@example.com", "+232 76 204 328", "Paediatrics", "DEP002"),
        ("DOC005", "Sahr", "Lamin", "dr.sahr.lamin@example.com", "+232 76 205 335", "Neonatology", "DEP002"),
        ("DOC006", "Mariama", "Jalloh", "dr.mariama.jalloh@example.com", "+232 76 206 342", "Obstetrics", "DEP003"),
        ("DOC007", "Hawa", "Turay", "dr.hawa.turay@example.com", "+232 76 207 349", "Gynaecology", "DEP003"),
        ("DOC008", "Mohamed", "Conteh", "dr.mohamed.conteh@example.com", "+232 76 208 356", "Clinical Pathology", "DEP004"),
        ("DOC009", "Emmanuel", "Cole", "dr.emmanuel.cole@example.com", "+232 76 209 363", "Radiology", "DEP005"),
        ("DOC010", "Aminata", "Koroma", "dr.aminata.koroma@example.com", "+232 76 210 370", "Dentistry", "DEP006"),
    )

    SAMPLE_PATIENTS = (   # ID, first name, last name, email, phone, gender, date of birth, blood group, address
        ("PAT001", "Isatu", "Kamara", "isatu.kamara21@example.com", "+232 78 675 803", "Female", "1975-01-14", "O+", "74 Old Railway Line, Calaba Town, Freetown"),
        ("PAT002", "Christiana", "Bangura", "christiana.bangura99@example.com", "+232 76 126 622", "Female", "1992-01-10", "A+", "61 Hill Road, Brookfields, Freetown"),
        ("PAT003", "Kadiatu", "Jalloh", "kadiatu.jalloh19@example.com", "+232 79 114 194", "Female", "1998-12-09", "B+", "1 Market Street, Hill Station, Freetown"),
        ("PAT004", "Zainab", "Kallon", "zainab.kallon3@example.com", "+232 77 761 642", "Female", "1985-07-28", "O+", "28 Old Railway Line, Calaba Town, Freetown"),
        ("PAT005", "Brima", "Sankoh", "brima.sankoh91@example.com", "+232 78 472 572", "Male", "2018-06-20", "AB+", "55 Main Road, Murray Town, Freetown"),
        ("PAT006", "Lansana", "Dumbuya", "lansana.dumbuya71@example.com", "+232 30 895 886", "Male", "2022-09-11", "B+", "63 Old Railway Line, Hill Station, Freetown"),
        ("PAT007", "Nancy", "Bah", "nancy.bah24@example.com", "+232 79 962 845", "Female", "2000-11-17", "O+", "62 Main Road, Brookfields, Freetown"),
        ("PAT008", "Agnes", "Kallon", "agnes.kallon55@example.com", "+232 88 921 868", "Female", "2016-05-04", "A+", "111 Bai Bureh Road, Goderich, Freetown"),
        ("PAT009", "Fatmata", "Jalloh", "fatmata.jalloh23@example.com", "+232 76 763 657", "Female", "1987-08-13", "B+", "120 Old Railway Line, Lumley, Freetown"),
        ("PAT010", "Alhaji", "Fofanah", "alhaji.fofanah72@example.com", "+232 88 848 319", "Male", "1973-02-20", "O+", "73 Hill Road, Hill Station, Freetown"),
        ("PAT011", "Isatu", "Thomas", "isatu.thomas50@example.com", "+232 78 535 645", "Female", "1984-04-06", "A+", "54 Old Railway Line, Wilberforce, Freetown"),
        ("PAT012", "Agnes", "Turay", "agnes.turay34@example.com", "+232 76 546 275", "Female", "1971-05-24", "A+", "14 Spur Road, Lumley, Freetown"),
        ("PAT013", "Emmanuel", "Turay", "emmanuel.turay41@example.com", "+232 30 697 688", "Male", "1997-07-05", "AB-", "99 Old Railway Line, Goderich, Freetown"),
        ("PAT014", "Kelvin", "Jalloh", "kelvin.jalloh60@example.com", "+232 79 792 999", "Male", "1955-09-17", "B+", "16 Spur Road, Aberdeen, Freetown"),
        ("PAT015", "Mabinty", "Barrie", "mabinty.barrie46@example.com", "+232 76 853 832", "Female", "1953-02-19", "AB-", "56 Main Road, Congo Town, Freetown"),
        ("PAT016", "Salamatu", "Kanu", "salamatu.kanu67@example.com", "+232 79 555 222", "Female", "1979-01-27", "O+", "68 Old Railway Line, Calaba Town, Freetown"),
        ("PAT017", "Foday", "Bangura", "foday.bangura14@example.com", "+232 88 421 383", "Male", "1967-08-27", "A+", "76 Old Railway Line, Wilberforce, Freetown"),
        ("PAT018", "Salamatu", "Kargbo", "salamatu.kargbo64@example.com", "+232 79 685 733", "Female", "1991-05-08", "AB+", "104 Back Street, Kissy, Freetown"),
        ("PAT019", "Ishmael", "Sankoh", "ishmael.sankoh39@example.com", "+232 79 426 699", "Male", "1948-05-18", "A+", "116 Main Road, Calaba Town, Freetown"),
        ("PAT020", "Momoh", "Jalloh", "momoh.jalloh80@example.com", "+232 78 569 712", "Male", "1989-11-29", "O+", "30 Spur Road, Waterloo, Freetown"),
        ("PAT021", "Alhaji", "Jalloh", "alhaji.jalloh1@example.com", "+232 76 999 565", "Male", "1977-03-16", "B+", "83 Hill Road, Murray Town, Freetown"),
        ("PAT022", "Mariatu", "Tarawally", "mariatu.tarawally12@example.com", "+232 88 650 399", "Female", "2019-01-09", "A-", "37 Market Street, Kissy, Freetown"),
        ("PAT023", "Hawa", "Johnson", "hawa.johnson61@example.com", "+232 88 234 712", "Female", "1996-03-15", "A+", "113 Spur Road, Calaba Town, Freetown"),
        ("PAT024", "Agnes", "Thomas", "agnes.thomas38@example.com", "+232 78 568 931", "Female", "2002-06-19", "AB-", "13 Market Street, Waterloo, Freetown"),
        ("PAT025", "Kadiatu", "Kargbo", "kadiatu.kargbo66@example.com", "+232 30 980 205", "Female", "2023-10-17", "O-", "114 Back Street, Hill Station, Freetown"),
        ("PAT026", "Augustine", "Mansaray", "augustine.mansaray81@example.com", "+232 30 567 790", "Male", "2011-05-03", "O+", "61 Spur Road, Calaba Town, Freetown"),
        ("PAT027", "Joseph", "Kanu", "joseph.kanu23@example.com", "+232 78 575 609", "Male", "1981-01-16", "A+", "100 Old Railway Line, Murray Town, Freetown"),
        ("PAT028", "Jeneba", "Barrie", "jeneba.barrie67@example.com", "+232 77 485 114", "Female", "1993-04-23", "O+", "14 Market Street, Wilberforce, Freetown"),
        ("PAT029", "Mariatu", "Dumbuya", "mariatu.dumbuya21@example.com", "+232 77 902 901", "Female", "1994-07-31", "B+", "118 Bai Bureh Road, Congo Town, Freetown"),
        ("PAT030", "Abubakar", "Jalloh", "abubakar.jalloh35@example.com", "+232 76 133 253", "Male", "2009-02-04", "B+", "84 Bai Bureh Road, Goderich, Freetown"),
        ("PAT031", "Mariatu", "Fofanah", "mariatu.fofanah32@example.com", "+232 76 735 145", "Female", "1998-03-28", "B-", "97 Bai Bureh Road, Congo Town, Freetown"),
        ("PAT032", "Hawa", "Sesay", "hawa.sesay67@example.com", "+232 30 205 834", "Female", "2011-07-09", "O+", "80 Market Street, Goderich, Freetown"),
        ("PAT033", "Adama", "Kamara", "adama.kamara11@example.com", "+232 76 394 936", "Female", "2021-08-21", "B-", "13 Market Street, Lumley, Freetown"),
        ("PAT034", "Haja", "Kanu", "haja.kanu33@example.com", "+232 76 114 521", "Female", "1965-03-04", "A+", "111 Old Railway Line, Congo Town, Freetown"),
        ("PAT035", "Christiana", "Kargbo", "christiana.kargbo78@example.com", "+232 30 770 831", "Female", "1958-11-26", "A+", "79 Main Road, Murray Town, Freetown"),
        ("PAT036", "Agnes", "Barrie", "agnes.barrie40@example.com", "+232 88 918 762", "Female", "2009-07-27", "A+", "65 Spur Road, Goderich, Freetown"),
        ("PAT037", "Momoh", "Bah", "momoh.bah73@example.com", "+232 79 625 630", "Male", "2014-11-30", "O+", "104 Main Road, Hill Station, Freetown"),
        ("PAT038", "Augustine", "Thomas", "augustine.thomas27@example.com", "+232 79 357 456", "Male", "2021-01-22", "B+", "119 Hill Road, Murray Town, Freetown"),
        ("PAT039", "Mohamed", "Sesay", "mohamed.sesay31@example.com", "+232 76 417 225", "Male", "1962-05-28", "AB+", "13 Spur Road, Calaba Town, Freetown"),
        ("PAT040", "Yeabu", "Lahai", "yeabu.lahai34@example.com", "+232 30 597 577", "Female", "2004-03-25", "A+", "66 Old Railway Line, Goderich, Freetown"),
    )

    SAMPLE_SERVICES = (   # ID, name, department, fee (Le)
        ("SRV001", "General consultation", "DEP001", 150),
        ("SRV002", "Follow-up visit", "DEP001", 75),
        ("SRV003", "Child consultation", "DEP002", 120),
        ("SRV004", "Immunisation", "DEP002", 50),
        ("SRV005", "Antenatal check-up", "DEP003", 100),
        ("SRV006", "Postnatal check-up", "DEP003", 100),
        ("SRV007", "Malaria test (RDT)", "DEP004", 40),
        ("SRV008", "Full blood count", "DEP004", 80),
        ("SRV009", "Chest X-ray", "DEP005", 250),
        ("SRV010", "Ultrasound scan", "DEP005", 300),
        ("SRV011", "Dental check-up", "DEP006", 100),
        ("SRV012", "Tooth extraction", "DEP006", 200),
    )

    SAMPLE_RECORDS = (   # ID, patient, service, doctor, visit date, diagnosis, notes
        ("REC001", "PAT026", "SRV012", "DOC010", "2026-01-07", "Decayed molar", "Extraction done, painkillers given"),
        ("REC002", "PAT001", "SRV012", "DOC010", "2026-01-10", "Decayed molar", "Extraction done, painkillers given"),
        ("REC003", "PAT010", "SRV001", "DOC003", "2026-01-10", "Peptic ulcer", "Omeprazole for 4 weeks"),
        ("REC004", "PAT011", "SRV012", "DOC010", "2026-01-14", "Broken tooth", "Extraction done"),
        ("REC005", "PAT005", "SRV007", "DOC008", "2026-01-19", "Malaria negative", "No malaria parasites seen"),
        ("REC006", "PAT012", "SRV001", "DOC002", "2026-01-19", "Malaria", "Prescribed ACT for 3 days"),
        ("REC007", "PAT017", "SRV001", "DOC001", "2026-01-19", "Type 2 diabetes", "Diet advice, metformin started"),
        ("REC008", "PAT018", "SRV011", "DOC010", "2026-01-19", "Healthy teeth", "Cleaning done"),
        ("REC009", "PAT030", "SRV001", "DOC003", "2026-01-19", "Hypertension", "Started on amlodipine, check BP monthly"),
        ("REC010", "PAT037", "SRV003", "DOC004", "2026-01-20", "Malaria", "Paediatric ACT by weight"),
        ("REC011", "PAT028", "SRV007", "DOC008", "2026-01-21", "Malaria negative", "No malaria parasites seen"),
        ("REC012", "PAT027", "SRV001", "DOC003", "2026-01-23", "Gastroenteritis", "ORS and zinc"),
        ("REC013", "PAT035", "SRV010", "DOC009", "2026-01-23", "Normal scan", "No abnormality seen"),
        ("REC014", "PAT001", "SRV010", "DOC009", "2026-01-24", "Normal scan", "No abnormality seen"),
        ("REC015", "PAT010", "SRV012", "DOC010", "2026-01-24", "Broken tooth", "Extraction done"),
        ("REC016", "PAT035", "SRV012", "DOC010", "2026-01-24", "Decayed molar", "Extraction done, painkillers given"),
        ("REC017", "PAT024", "SRV009", "DOC009", "2026-01-26", "Clear chest", "No abnormality seen"),
        ("REC018", "PAT004", "SRV002", "DOC002", "2026-01-27", "Recovered from malaria", "No further treatment"),
        ("REC019", "PAT027", "SRV001", "DOC001", "2026-01-29", "Hypertension", "Started on amlodipine, check BP monthly"),
        ("REC020", "PAT005", "SRV011", "DOC010", "2026-02-06", "Healthy teeth", "Cleaning done"),
        ("REC021", "PAT027", "SRV001", "DOC001", "2026-02-07", "Malaria", "Prescribed ACT for 3 days"),
        ("REC022", "PAT027", "SRV010", "DOC009", "2026-02-10", "Normal scan", "No abnormality seen"),
        ("REC023", "PAT021", "SRV009", "DOC009", "2026-02-14", "Chest infection signs", "Report sent to doctor"),
        ("REC024", "PAT012", "SRV002", "DOC003", "2026-02-17", "Recovered from malaria", "No further treatment"),
        ("REC025", "PAT026", "SRV001", "DOC001", "2026-02-17", "Malaria", "Prescribed ACT for 3 days"),
        ("REC026", "PAT007", "SRV009", "DOC009", "2026-02-18", "Chest infection signs", "Report sent to doctor"),
        ("REC027", "PAT031", "SRV012", "DOC010", "2026-02-23", "Broken tooth", "Extraction done"),
        ("REC028", "PAT003", "SRV007", "DOC008", "2026-02-25", "Malaria negative", "No malaria parasites seen"),
        ("REC029", "PAT038", "SRV004", "DOC004", "2026-02-28", "Routine immunisation", "Yellow fever vaccine given"),
        ("REC030", "PAT026", "SRV008", "DOC008", "2026-03-02", "Low haemoglobin", "Result sent to doctor"),
        ("REC031", "PAT037", "SRV008", "DOC008", "2026-03-05", "Normal blood count", "All values in range"),
        ("REC032", "PAT016", "SRV009", "DOC009", "2026-03-11", "Clear chest", "No abnormality seen"),
        ("REC033", "PAT031", "SRV007", "DOC008", "2026-03-11", "Malaria positive", "Referred to doctor for treatment"),
        ("REC034", "PAT010", "SRV001", "DOC003", "2026-03-12", "Malaria", "Prescribed ACT, return if fever continues"),
        ("REC035", "PAT029", "SRV005", "DOC006", "2026-03-12", "Anaemia in pregnancy", "Iron tablets, recheck in 4 weeks"),
        ("REC036", "PAT016", "SRV007", "DOC008", "2026-03-13", "Malaria negative", "No malaria parasites seen"),
        ("REC037", "PAT001", "SRV008", "DOC008", "2026-03-16", "Raised white cell count", "Possible infection, sent to doctor"),
        ("REC038", "PAT021", "SRV008", "DOC008", "2026-03-16", "Raised white cell count", "Possible infection, sent to doctor"),
        ("REC039", "PAT029", "SRV007", "DOC008", "2026-03-17", "Malaria positive", "Referred to doctor for treatment"),
        ("REC040", "PAT009", "SRV010", "DOC009", "2026-03-19", "Single healthy pregnancy", "Growth normal for dates"),
        ("REC041", "PAT008", "SRV003", "DOC005", "2026-03-20", "Diarrhoea", "ORS and zinc for 10 days"),
        ("REC042", "PAT038", "SRV012", "DOC010", "2026-03-23", "Decayed molar", "Extraction done, painkillers given"),
        ("REC043", "PAT005", "SRV003", "DOC004", "2026-03-24", "Diarrhoea", "ORS and zinc for 10 days"),
        ("REC044", "PAT022", "SRV011", "DOC010", "2026-03-24", "Healthy teeth", "Cleaning done"),
        ("REC045", "PAT011", "SRV001", "DOC001", "2026-03-25", "Gastroenteritis", "ORS and zinc"),
        ("REC046", "PAT018", "SRV001", "DOC001", "2026-03-25", "Malaria", "Prescribed ACT for 3 days"),
        ("REC047", "PAT037", "SRV012", "DOC010", "2026-03-26", "Broken tooth", "Extraction done"),
        ("REC048", "PAT002", "SRV005", "DOC007", "2026-03-27", "Normal pregnancy", "Iron and folic acid given"),
        ("REC049", "PAT019", "SRV010", "DOC009", "2026-03-27", "Normal scan", "No abnormality seen"),
        ("REC050", "PAT031", "SRV005", "DOC007", "2026-03-27", "Normal pregnancy", "Iron and folic acid given"),
        ("REC051", "PAT028", "SRV010", "DOC009", "2026-03-30", "Single healthy pregnancy", "Growth normal for dates"),
        ("REC052", "PAT016", "SRV011", "DOC010", "2026-04-06", "Tooth decay", "Filling booked"),
        ("REC053", "PAT012", "SRV010", "DOC009", "2026-04-09", "Normal scan", "No abnormality seen"),
        ("REC054", "PAT017", "SRV011", "DOC010", "2026-04-10", "Tooth decay", "Filling booked"),
        ("REC055", "PAT025", "SRV007", "DOC008", "2026-04-11", "Malaria negative", "No malaria parasites seen"),
        ("REC056", "PAT007", "SRV009", "DOC009", "2026-04-15", "Chest infection signs", "Report sent to doctor"),
        ("REC057", "PAT011", "SRV005", "DOC006", "2026-04-20", "Normal pregnancy", "IPTp given"),
        ("REC058", "PAT016", "SRV001", "DOC003", "2026-04-23", "Gastroenteritis", "ORS and zinc"),
        ("REC059", "PAT019", "SRV012", "DOC010", "2026-04-23", "Decayed molar", "Extraction done, painkillers given"),
        ("REC060", "PAT033", "SRV004", "DOC005", "2026-04-24", "Routine immunisation", "Yellow fever vaccine given"),
        ("REC061", "PAT036", "SRV011", "DOC010", "2026-04-25", "Tooth decay", "Filling booked"),
        ("REC062", "PAT001", "SRV010", "DOC009", "2026-04-28", "Normal scan", "No abnormality seen"),
        ("REC063", "PAT021", "SRV001", "DOC002", "2026-04-28", "Malaria", "Prescribed ACT, return if fever continues"),
        ("REC064", "PAT007", "SRV011", "DOC010", "2026-04-30", "Tooth decay", "Filling booked"),
        ("REC065", "PAT018", "SRV005", "DOC007", "2026-04-30", "Normal pregnancy", "Iron and folic acid given"),
        ("REC066", "PAT036", "SRV010", "DOC009", "2026-04-30", "Normal scan", "No abnormality seen"),
        ("REC067", "PAT034", "SRV002", "DOC001", "2026-05-02", "Type 2 diabetes - review", "Blood sugar improving"),
        ("REC068", "PAT024", "SRV010", "DOC009", "2026-05-07", "Single healthy pregnancy", "Growth normal for dates"),
        ("REC069", "PAT015", "SRV012", "DOC010", "2026-05-08", "Decayed molar", "Extraction done, painkillers given"),
        ("REC070", "PAT007", "SRV001", "DOC003", "2026-05-11", "Gastroenteritis", "ORS and zinc"),
        ("REC071", "PAT030", "SRV012", "DOC010", "2026-05-14", "Broken tooth", "Extraction done"),
        ("REC072", "PAT012", "SRV009", "DOC009", "2026-05-15", "Chest infection signs", "Report sent to doctor"),
        ("REC073", "PAT023", "SRV007", "DOC008", "2026-05-15", "Malaria positive", "Referred to doctor for treatment"),
        ("REC074", "PAT006", "SRV003", "DOC005", "2026-05-19", "Malaria", "Paediatric ACT by weight"),
        ("REC075", "PAT026", "SRV011", "DOC010", "2026-05-19", "Tooth decay", "Filling booked"),
        ("REC076", "PAT008", "SRV004", "DOC005", "2026-05-21", "Routine immunisation", "Pentavalent dose given"),
        ("REC077", "PAT008", "SRV011", "DOC010", "2026-05-22", "Tooth decay", "Filling booked"),
        ("REC078", "PAT013", "SRV010", "DOC009", "2026-05-25", "Normal scan", "No abnormality seen"),
        ("REC079", "PAT004", "SRV001", "DOC003", "2026-06-03", "Peptic ulcer", "Omeprazole for 4 weeks"),
        ("REC080", "PAT009", "SRV005", "DOC007", "2026-06-04", "Normal pregnancy", "IPTp given"),
        ("REC081", "PAT021", "SRV007", "DOC008", "2026-06-05", "Malaria positive", "Referred to doctor for treatment"),
        ("REC082", "PAT032", "SRV001", "DOC002", "2026-06-06", "Malaria", "Prescribed ACT, return if fever continues"),
        ("REC083", "PAT030", "SRV011", "DOC010", "2026-06-09", "Healthy teeth", "Cleaning done"),
        ("REC084", "PAT024", "SRV009", "DOC009", "2026-06-11", "Chest infection signs", "Report sent to doctor"),
        ("REC085", "PAT004", "SRV007", "DOC008", "2026-06-12", "Malaria positive", "Referred to doctor for treatment"),
        ("REC086", "PAT019", "SRV009", "DOC009", "2026-06-12", "Clear chest", "No abnormality seen"),
        ("REC087", "PAT005", "SRV003", "DOC004", "2026-06-15", "Diarrhoea", "ORS and zinc for 10 days"),
        ("REC088", "PAT014", "SRV001", "DOC002", "2026-06-16", "Hypertension", "Started on amlodipine, check BP monthly"),
        ("REC089", "PAT037", "SRV011", "DOC010", "2026-06-18", "Healthy teeth", "Cleaning done"),
        ("REC090", "PAT029", "SRV011", "DOC010", "2026-06-19", "Healthy teeth", "Cleaning done"),
        ("REC091", "PAT016", "SRV001", "DOC003", "2026-06-20", "Malaria", "Prescribed ACT, return if fever continues"),
        ("REC092", "PAT010", "SRV007", "DOC008", "2026-06-23", "Malaria positive", "Referred to doctor for treatment"),
        ("REC093", "PAT009", "SRV008", "DOC008", "2026-06-26", "Raised white cell count", "Possible infection, sent to doctor"),
        ("REC094", "PAT012", "SRV001", "DOC002", "2026-06-29", "Gastroenteritis", "ORS and zinc"),
        ("REC095", "PAT006", "SRV003", "DOC005", "2026-07-02", "Malaria", "Paediatric ACT by weight"),
        ("REC096", "PAT036", "SRV002", "DOC003", "2026-07-03", "Recovered from malaria", "No further treatment"),
        ("REC097", "PAT018", "SRV005", "DOC007", "2026-07-04", "Anaemia in pregnancy", "Iron tablets, recheck in 4 weeks"),
        ("REC098", "PAT004", "SRV011", "DOC010", "2026-07-06", "Healthy teeth", "Cleaning done"),
        ("REC099", "PAT036", "SRV007", "DOC008", "2026-07-06", "Malaria positive", "Referred to doctor for treatment"),
        ("REC100", "PAT001", "SRV012", "DOC010", "2026-07-08", "Broken tooth", "Extraction done"),
        ("REC101", "PAT020", "SRV002", "DOC001", "2026-07-10", "Typhoid fever - improving", "Finish antibiotics"),
        ("REC102", "PAT013", "SRV001", "DOC002", "2026-07-11", "Upper respiratory infection", "Rest and fluids"),
        ("REC103", "PAT003", "SRV010", "DOC009", "2026-07-14", "Normal scan", "No abnormality seen"),
        ("REC104", "PAT002", "SRV001", "DOC002", "2026-07-15", "Gastroenteritis", "ORS and zinc"),
        ("REC105", "PAT025", "SRV004", "DOC004", "2026-07-20", "Routine immunisation", "Yellow fever vaccine given"),
        ("REC106", "PAT032", "SRV001", "DOC002", "2026-07-21", "Gastroenteritis", "ORS and zinc"),
        ("REC107", "PAT004", "SRV001", "DOC003", "2026-07-23", "Peptic ulcer", "Omeprazole for 4 weeks"),
        ("REC108", "PAT023", "SRV008", "DOC008", "2026-07-24", "Raised white cell count", "Possible infection, sent to doctor"),
        ("REC109", "PAT028", "SRV009", "DOC009", "2026-07-25", "Clear chest", "No abnormality seen"),
        ("REC110", "PAT028", "SRV001", "DOC003", "2026-07-28", "Hypertension", "Started on amlodipine, check BP monthly"),
        ("REC111", "PAT009", "SRV002", "DOC001", "2026-07-29", "Type 2 diabetes - review", "Blood sugar improving"),
        ("REC112", "PAT033", "SRV008", "DOC008", "2026-07-30", "Normal blood count", "All values in range"),
        ("REC113", "PAT031", "SRV001", "DOC001", "2026-08-01", "Gastroenteritis", "ORS and zinc"),
        ("REC114", "PAT036", "SRV010", "DOC009", "2026-08-08", "Normal scan", "No abnormality seen"),
        ("REC115", "PAT035", "SRV011", "DOC010", "2026-08-13", "Tooth decay", "Filling booked"),
        ("REC116", "PAT018", "SRV012", "DOC010", "2026-08-14", "Decayed molar", "Extraction done, painkillers given"),
        ("REC117", "PAT020", "SRV012", "DOC010", "2026-08-14", "Decayed molar", "Extraction done, painkillers given"),
        ("REC118", "PAT008", "SRV003", "DOC004", "2026-08-19", "Malnutrition (mild)", "Feeding plan given to mother"),
        ("REC119", "PAT035", "SRV012", "DOC010", "2026-08-24", "Broken tooth", "Extraction done"),
        ("REC120", "PAT030", "SRV008", "DOC008", "2026-08-27", "Raised white cell count", "Possible infection, sent to doctor"),
        ("REC121", "PAT037", "SRV003", "DOC005", "2026-08-27", "Skin infection", "Topical cream"),
        ("REC122", "PAT019", "SRV001", "DOC003", "2026-08-28", "Upper respiratory infection", "Rest and fluids"),
        ("REC123", "PAT025", "SRV008", "DOC008", "2026-08-31", "Normal blood count", "All values in range"),
        ("REC124", "PAT024", "SRV006", "DOC006", "2026-09-01", "Postnatal anaemia", "Iron supplements"),
        ("REC125", "PAT028", "SRV008", "DOC008", "2026-09-01", "Low haemoglobin", "Result sent to doctor"),
        ("REC126", "PAT032", "SRV001", "DOC002", "2026-09-02", "Hypertension", "Started on amlodipine, check BP monthly"),
        ("REC127", "PAT018", "SRV007", "DOC008", "2026-09-03", "Malaria positive", "Referred to doctor for treatment"),
        ("REC128", "PAT010", "SRV009", "DOC009", "2026-09-05", "Clear chest", "No abnormality seen"),
        ("REC129", "PAT001", "SRV002", "DOC002", "2026-09-07", "Type 2 diabetes - review", "Blood sugar improving"),
        ("REC130", "PAT025", "SRV003", "DOC004", "2026-09-09", "Malnutrition (mild)", "Feeding plan given to mother"),
        ("REC131", "PAT002", "SRV007", "DOC008", "2026-09-10", "Malaria negative", "No malaria parasites seen"),
        ("REC132", "PAT006", "SRV007", "DOC008", "2026-09-10", "Malaria negative", "No malaria parasites seen"),
        ("REC133", "PAT038", "SRV011", "DOC010", "2026-09-10", "Healthy teeth", "Cleaning done"),
        ("REC134", "PAT013", "SRV011", "DOC010", "2026-09-12", "Tooth decay", "Filling booked"),
        ("REC135", "PAT007", "SRV002", "DOC002", "2026-09-14", "Recovered from malaria", "No further treatment"),
        ("REC136", "PAT027", "SRV007", "DOC008", "2026-09-15", "Malaria positive", "Referred to doctor for treatment"),
        ("REC137", "PAT007", "SRV010", "DOC009", "2026-09-21", "Single healthy pregnancy", "Growth normal for dates"),
        ("REC138", "PAT004", "SRV008", "DOC008", "2026-09-22", "Normal blood count", "All values in range"),
        ("REC139", "PAT014", "SRV010", "DOC009", "2026-09-22", "Normal scan", "No abnormality seen"),
        ("REC140", "PAT030", "SRV001", "DOC001", "2026-09-24", "Malaria", "Prescribed ACT for 3 days"),
        ("REC141", "PAT027", "SRV007", "DOC008", "2026-09-25", "Malaria negative", "No malaria parasites seen"),
        ("REC142", "PAT020", "SRV009", "DOC009", "2026-09-28", "Chest infection signs", "Report sent to doctor"),
        ("REC143", "PAT025", "SRV011", "DOC010", "2026-09-28", "Tooth decay", "Filling booked"),
        ("REC144", "PAT021", "SRV010", "DOC009", "2026-10-01", "Normal scan", "No abnormality seen"),
        ("REC145", "PAT022", "SRV012", "DOC010", "2026-10-02", "Broken tooth", "Extraction done"),
        ("REC146", "PAT034", "SRV002", "DOC001", "2026-10-06", "Type 2 diabetes - review", "Blood sugar improving"),
        ("REC147", "PAT005", "SRV008", "DOC008", "2026-10-07", "Normal blood count", "All values in range"),
        ("REC148", "PAT017", "SRV008", "DOC008", "2026-10-09", "Raised white cell count", "Possible infection, sent to doctor"),
        ("REC149", "PAT034", "SRV010", "DOC009", "2026-10-09", "Normal scan", "No abnormality seen"),
        ("REC150", "PAT002", "SRV009", "DOC009", "2026-10-12", "Clear chest", "No abnormality seen"),
        ("REC151", "PAT020", "SRV011", "DOC010", "2026-10-12", "Tooth decay", "Filling booked"),
        ("REC152", "PAT026", "SRV011", "DOC010", "2026-10-15", "Tooth decay", "Filling booked"),
        ("REC153", "PAT011", "SRV006", "DOC006", "2026-10-16", "Normal recovery after delivery", "Breastfeeding advice"),
        ("REC154", "PAT028", "SRV008", "DOC008", "2026-10-16", "Raised white cell count", "Possible infection, sent to doctor"),
        ("REC155", "PAT015", "SRV011", "DOC010", "2026-10-19", "Tooth decay", "Filling booked"),
        ("REC156", "PAT026", "SRV001", "DOC001", "2026-10-20", "Typhoid fever", "Antibiotics, review in 1 week"),
        ("REC157", "PAT022", "SRV012", "DOC010", "2026-10-26", "Decayed molar", "Extraction done, painkillers given"),
        ("REC158", "PAT014", "SRV007", "DOC008", "2026-10-29", "Malaria positive", "Referred to doctor for treatment"),
        ("REC159", "PAT025", "SRV007", "DOC008", "2026-10-29", "Malaria positive", "Referred to doctor for treatment"),
        ("REC160", "PAT007", "SRV001", "DOC001", "2026-10-31", "Typhoid fever", "Antibiotics, review in 1 week"),
        ("REC161", "PAT008", "SRV012", "DOC010", "2026-11-03", "Decayed molar", "Extraction done, painkillers given"),
        ("REC162", "PAT023", "SRV010", "DOC009", "2026-11-09", "Single healthy pregnancy", "Growth normal for dates"),
        ("REC163", "PAT016", "SRV010", "DOC009", "2026-11-11", "Normal scan", "No abnormality seen"),
        ("REC164", "PAT021", "SRV007", "DOC008", "2026-11-12", "Malaria negative", "No malaria parasites seen"),
        ("REC165", "PAT031", "SRV001", "DOC001", "2026-11-12", "Malaria", "Prescribed ACT, return if fever continues"),
        ("REC166", "PAT033", "SRV003", "DOC004", "2026-11-14", "Diarrhoea", "ORS and zinc for 10 days"),
        ("REC167", "PAT014", "SRV008", "DOC008", "2026-11-16", "Low haemoglobin", "Result sent to doctor"),
        ("REC168", "PAT016", "SRV010", "DOC009", "2026-11-16", "Normal scan", "No abnormality seen"),
        ("REC169", "PAT027", "SRV007", "DOC008", "2026-11-17", "Malaria negative", "No malaria parasites seen"),
        ("REC170", "PAT011", "SRV005", "DOC007", "2026-11-19", "Normal pregnancy", "Iron and folic acid given"),
        ("REC171", "PAT019", "SRV011", "DOC010", "2026-11-19", "Healthy teeth", "Cleaning done"),
        ("REC172", "PAT028", "SRV011", "DOC010", "2026-11-19", "Healthy teeth", "Cleaning done"),
        ("REC173", "PAT036", "SRV001", "DOC001", "2026-11-19", "Malaria", "Prescribed ACT, return if fever continues"),
        ("REC174", "PAT037", "SRV007", "DOC008", "2026-11-21", "Malaria positive", "Referred to doctor for treatment"),
        ("REC175", "PAT004", "SRV007", "DOC008", "2026-11-23", "Malaria negative", "No malaria parasites seen"),
        ("REC176", "PAT015", "SRV008", "DOC008", "2026-11-23", "Normal blood count", "All values in range"),
        ("REC177", "PAT030", "SRV002", "DOC003", "2026-11-23", "Type 2 diabetes - review", "Blood sugar improving"),
        ("REC178", "PAT026", "SRV010", "DOC009", "2026-11-24", "Normal scan", "No abnormality seen"),
        ("REC179", "PAT001", "SRV010", "DOC009", "2026-11-25", "Normal scan", "No abnormality seen"),
        ("REC180", "PAT009", "SRV005", "DOC006", "2026-11-25", "Anaemia in pregnancy", "Iron tablets, recheck in 4 weeks"),
        ("REC181", "PAT031", "SRV005", "DOC006", "2026-11-25", "Anaemia in pregnancy", "Iron tablets, recheck in 4 weeks"),
        ("REC182", "PAT035", "SRV009", "DOC009", "2026-11-26", "Chest infection signs", "Report sent to doctor"),
        ("REC183", "PAT003", "SRV011", "DOC010", "2026-11-28", "Tooth decay", "Filling booked"),
    )

    def load_sample_data(self):
        """Fill the manager (and the database) with the sample records above."""
        for row in PatientManager.SAMPLE_DEPARTMENTS:
            self.add_department(Department(*row))
        for *details, department_id in PatientManager.SAMPLE_DOCTORS:
            self.add_doctor(Doctor(*details, self.find_department(department_id)))
        for row in PatientManager.SAMPLE_PATIENTS:
            self.add_patient(Patient(*row))
        for service_id, name, department_id, fee in PatientManager.SAMPLE_SERVICES:
            self.add_service(Service(service_id, name, self.find_department(department_id), fee))
        for (record_id, patient_id, service_id, doctor_id, visit_date, diagnosis,
             notes) in PatientManager.SAMPLE_RECORDS:
            self.add_record(MedicalRecord(record_id, self.find_patient(patient_id),
                                          self.find_service(service_id),
                                          self.find_doctor(doctor_id),
                                          visit_date, diagnosis, notes))


# TESTS: only run when this file is run directly (py manager.py)
if __name__ == "__main__":
    manager = PatientManager()
    manager.load_sample_data()

    print("########## DISPLAY ##########")
    manager.display_all(limit=3)

    print("\n########## ADD ##########")
    new_patient = Patient("PAT041", "Mariama", "Jalloh", "mariama.jalloh@example.com",
                          "+232 76 555 123", "Female", "1996-04-02", "A+",
                          "12 Spur Road, Wilberforce, Freetown")
    manager.add_patient(new_patient)
    print("Added:", manager.find_patient("PAT041"))
    visit = MedicalRecord(manager.next_record_id(), new_patient, manager.find_service("SRV001"),
                          manager.find_doctor("DOC002"), "2026-11-30", "Malaria",
                          "Prescribed ACT")
    manager.add_record(visit)
    print("Added:", visit)

    print("\n########## UPDATE ##########")
    manager.update_patient("PAT041", phone="+232 77 555 123", address="3 Hill Road, Freetown")
    print(manager.find_patient("PAT041").display_info())
    manager.update_record(visit.record_id, diagnosis="Typhoid fever")
    print("Updated:", manager.find_record(visit.record_id))

    print("\n########## DELETE ##########")
    manager.delete_record(visit.record_id)
    manager.delete_patient("PAT041")
    print("Patients left:", len(manager.get_all_patients()),
          "| PAT041 still there:", manager.find_patient("PAT041") is not None)

    print("\n########## REPORT ##########")
    print("Isatu Kamara's total fees: Le", manager.get_patient_total_fees("PAT001"))
    print("Most common diagnoses:", manager.common_diagnoses(manager.get_all_records(), 3))

    print("\n########## RULES BLOCK BAD ACTIONS ##########")
    try:
        manager.add_patient(Patient("PAT001", "Copy", "Cat", "copy@example.com",
                                    "+232 76 000 000", "Male", "1990-01-01", "O+", "Freetown"))
    except ValueError as error:
        print("Error:", error)

    try:
        manager.delete_patient("PAT001")             # she still has records
    except ValueError as error:
        print("Error:", error)

    try:
        manager.update_patient("PAT002", blood_group="AB+", email="not-an-email")
    except ValueError as error:
        print("Error:", error)
    print("PAT002 blood group after the failed update:", manager.find_patient("PAT002").blood_group)

    try:
        manager.update_patient("PAT002", person_id="PAT999")   # read-only
    except ValueError as error:
        print("Error:", error)

    try:
        first = manager.get_all_records()[0]
        manager.add_record(MedicalRecord("REC999", first.patient, first.service, first.doctor,
                                         first.visit_date, "Copy"))
    except ValueError as error:
        print("Error:", error)

    try:
        manager.delete_department("DEP001")          # still has doctors
    except ValueError as error:
        print("Error:", error)
