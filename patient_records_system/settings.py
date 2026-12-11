# settings.py - Patient Records Management System
# hospital settings and the app logo
#
# The Admin changes these on the Settings page. They are saved in the
# app_settings table, so every user sees the same hospital name and logo,
# and the printed patient summaries use them too.

import os

# The hospital logo that ships with the app (in the assets folder)
DEFAULT_LOGO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "assets", "lifecare_logo.png")


class AppSettings:
    """The hospital's details and logo, kept in the database (or memory when offline)."""

    # Every setting and its starting value (a dictionary of defaults)
    DEFAULTS = {
        "hospital_name": "LifeCare Hospital, Freetown",
        "app_name": "LifeCare",
        "address": "Wilkinson Road, Freetown, Sierra Leone",
        "phone": "+232 76 100 000",
        "email": "records@lifecare.example.com",
        "report_note": "This patient summary was produced by the Patient Records Management "
                       "System. It is confidential: share it only with the patient and the "
                       "people caring for them.",
    }
    TEXT_KEYS = tuple(DEFAULTS)            # the text settings, in order
    MAX_LOGO_BYTES = 2_000_000

    def __init__(self, database=None):
        self.__db = database
        self.__values = dict(AppSettings.DEFAULTS)
        self.__logo = None
        if database:
            for key, value in database.load_settings().items():
                if key == "logo":
                    self.__logo = value
                elif key in AppSettings.DEFAULTS and value:
                    self.__values[key] = value

    # ---------- Text settings ----------
    def get(self, key):
        return self.__values[key]

    def set(self, key, value):
        if key not in AppSettings.DEFAULTS:
            raise ValueError(f"Unknown setting '{key}'.")
        value = " ".join(str(value).split())
        if not value:
            raise ValueError("Settings can't be empty.")
        if self.__db:
            self.__db.save_setting(key, value)
        self.__values[key] = value

    def update(self, changes):
        """Save several settings; check them all first so nothing half-saves."""
        cleaned = {}
        for key, value in changes.items():
            if key not in AppSettings.DEFAULTS:
                raise ValueError(f"Unknown setting '{key}'.")
            value = " ".join(str(value).split())
            if not value:
                label = key.replace("_", " ")
                raise ValueError(f"The {label} can't be empty.")
            cleaned[key] = value
        for key, value in cleaned.items():
            self.set(key, value)

    # ---------- The logo ----------
    @staticmethod
    def default_logo():
        """The LifeCare logo from the assets folder (None if the file is missing)."""
        try:
            with open(DEFAULT_LOGO_FILE, "rb") as file:
                return file.read()
        except OSError:
            return None

    @property
    def logo(self):
        """The logo as PNG bytes: the one the Admin uploaded, otherwise the
        LifeCare logo. (None only if both are missing - then 🏥 is shown.)"""
        return self.__logo or AppSettings.default_logo()

    @property
    def has_custom_logo(self):
        return bool(self.__logo)

    @logo.setter
    def logo(self, png_bytes):
        if png_bytes is not None and len(png_bytes) > AppSettings.MAX_LOGO_BYTES:
            raise ValueError("That logo is too large. Please choose one under 2 MB.")
        if self.__db:
            self.__db.save_setting("logo", png_bytes)
        self.__logo = png_bytes or None

    def __getattr__(self, name):
        """Lets other code write settings.hospital_name instead of settings.get('hospital_name')."""
        if name in AppSettings.DEFAULTS:
            return self.get(name)
        raise AttributeError(name)


# TESTS: only run when this file is run directly (py settings.py)

if __name__ == "__main__":
    settings = AppSettings()                 # memory only, no database
    print("Hospital:", settings.hospital_name)
    print("Phone:", settings.phone, "|", settings.email)
    settings.update({"hospital_name": "LifeCare Hospital, Bo", "phone": "+232 77 200 000"})
    print("Changed to:", settings.hospital_name, "|", settings.phone)
    settings.logo = b"\x89PNG test logo bytes"
    print("Logo saved:", len(settings.logo), "bytes")
    try:
        settings.update({"hospital_name": "   "})
    except ValueError as error:
        print("Error:", error)
