"""
One command rebuilds everything:
  1. the fictitious raw export            (src/generate_data.py)
  2. the SQLite database and the cleaning (sql/01 to 04, plain SQL)
  3. the clean CSV files and the Power BI tables
  4. the Excel workbook                   (src/build_excel.py)
  5. the Power BI project                 (src/build_powerbi.py)
  6. the controls                         (src/checks.py): the run stops if one fails
"""
import csv
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import build_excel            # noqa: E402
import build_powerbi          # noqa: E402
import checks                 # noqa: E402
import generate_data          # noqa: E402
from common import CLEAN, DB, EXTRACT_DATE, POWERBI_DATA, RAW, REF, SQL  # noqa: E402


def load_csv(con, table, path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    con.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(rows[0]))})", rows[1:])


def export(con, query, path):
    cur = con.execute(query)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([c[0] for c in cur.description])
        w.writerows(cur)


def main():
    generate_data.main()
    DB.parent.mkdir(exist_ok=True)
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("CREATE TABLE params (extract_date TEXT NOT NULL)")
    con.execute("INSERT INTO params VALUES (?)", (EXTRACT_DATE,))
    con.executescript((SQL / "01_schema.sql").read_text(encoding="utf-8"))
    load_csv(con, "ref_postcode", REF / "ref_postcode.csv")
    load_csv(con, "ref_city_alias", REF / "ref_city_alias.csv")
    load_csv(con, "ref_label", REF / "ref_label.csv")
    load_csv(con, "raw_clients", RAW / "clients_export.csv")
    for name in ("02_clean.sql", "03_quality_checks.sql", "04_marketing_views.sql"):
        con.executescript((SQL / name).read_text(encoding="utf-8"))
    con.commit()

    export(con, "SELECT * FROM clients_clean ORDER BY client_id", CLEAN / "clients_clean.csv")
    export(con, "SELECT * FROM v_mailing_list", CLEAN / "mailing_list_email_ready.csv")
    export(con, "SELECT * FROM clients_clean ORDER BY client_id", POWERBI_DATA / "Clients.csv")
    export(con, "SELECT * FROM quality_checks ORDER BY check_no", POWERBI_DATA / "QualityChecks.csv")
    export(con, "SELECT * FROM row_counts ORDER BY step_no", POWERBI_DATA / "RowCounts.csv")
    export(con, "SELECT step AS Step, rule AS Rule, lines_affected AS Lines, action AS Action FROM cleaning_log ORDER BY step", POWERBI_DATA / "CleaningLog.csv")
    n_raw = con.execute("SELECT COUNT(*) FROM raw_clients").fetchone()[0]
    n_clean = con.execute("SELECT COUNT(*) FROM clients_clean").fetchone()[0]
    print(f"cleaning done: {n_raw} raw lines -> {n_clean} clients")
    con.close()

    build_excel.main()
    build_powerbi.main()
    checks.main()


if __name__ == "__main__":
    main()
