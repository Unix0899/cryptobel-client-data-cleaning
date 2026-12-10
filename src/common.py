"""Shared paths and constants for the Cryptobel client base clean-up (fictitious data)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"
CLEAN = ROOT / "data" / "clean"
DB = ROOT / "database" / "cryptobel_clients_demo.sqlite"
SQL = ROOT / "sql"
EXCEL = ROOT / "excel"
POWERBI = ROOT / "powerbi"
POWERBI_DATA = POWERBI / "data"

EXTRACT_DATE = "2025-03-31"          # date of the fictitious export; every age is measured from it
DISCLOSURE = ("Professional context based on a real internship at Cryptobel. "
              "Public reconstruction using fictitious data: no real person appears in this project.")
