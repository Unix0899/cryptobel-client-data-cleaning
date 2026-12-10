"""Controls run at the end of every rebuild. One failure stops the pipeline."""
import csv
import sqlite3

from common import DB, EXTRACT_DATE, POWERBI_DATA, RAW


def main():
    con = sqlite3.connect(DB)
    one = lambda q: con.execute(q).fetchone()[0]  # noqa: E731
    with open(RAW / "clients_export.csv", encoding="utf-8", newline="") as f:
        raw_lines = sum(1 for _ in csv.reader(f)) - 1
    with open(POWERBI_DATA / "Clients.csv", encoding="utf-8", newline="") as f:
        pbi_lines = sum(1 for _ in csv.reader(f)) - 1
    clients = one("SELECT COUNT(*) FROM clients_clean")
    checks = {
        "every raw line is loaded": one("SELECT COUNT(*) FROM raw_clients") == raw_lines,
        "raw lines = removed + merged + kept":
            one("SELECT SUM(lines) FROM row_counts WHERE step_no BETWEEN 2 AND 5") == raw_lines,
        "no control fails on the clean base": one("SELECT SUM(clean_lines) FROM quality_checks") == 0,
        "no client appears twice (e-mail)":
            one("SELECT COUNT(email) - COUNT(DISTINCT email) FROM clients_clean") == 0,
        "no client appears twice (phone)":
            one("SELECT COUNT(phone) - COUNT(DISTINCT phone) FROM clients_clean") == 0,
        "segments add up to the base": one("SELECT SUM(clients) FROM v_segment_summary") == clients,
        "nobody who refused is in the mailing list":
            one("SELECT COUNT(*) FROM v_mailing_list m JOIN clients_clean c USING (client_id) "
                "WHERE c.consent <> 'Yes' OR c.email_valid = 0") == 0,
        "no date after the export": one(
            f"SELECT COUNT(*) FROM clients_clean WHERE signup_date > '{EXTRACT_DATE}' "
            f"OR last_contact_date > '{EXTRACT_DATE}'") == 0,
        "Power BI reads the same clients": pbi_lines == clients,
    }
    con.close()
    for name, ok in checks.items():
        print(("PASS  " if ok else "FAIL  ") + name)
    if not all(checks.values()):
        raise SystemExit("controls failed")
    print(f"{len(checks)} controls passed")
    return checks


if __name__ == "__main__":
    main()
