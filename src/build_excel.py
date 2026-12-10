"""
Build the Excel workbook: the raw export, the clean base, the controls and a summary sheet whose
figures are live Excel formulas (COUNTIFS on the clean base), so the marketing team can filter and reuse it.
"""
import csv
import sqlite3

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

from common import DB, DISCLOSURE, EXCEL, EXTRACT_DATE, RAW

NAVY, TEAL, SOFT = "0D2A45", "0F8B8D", "EEF3F6"
H1 = Font(name="Segoe UI", size=16, bold=True, color=NAVY)
H2 = Font(name="Segoe UI", size=11, bold=True, color=NAVY)
BODY = Font(name="Segoe UI", size=10)
HEAD = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")


def add_table(ws, name, header, rows, first_row=1, widths=None):
    for j, h in enumerate(header, 1):
        ws.cell(first_row, j, h)
    for i, r in enumerate(rows, first_row + 1):
        for j, v in enumerate(r, 1):
            ws.cell(i, j, v)
    last = first_row + max(len(rows), 1)
    t = Table(displayName=name, ref=f"A{first_row}:{get_column_letter(len(header))}{last}")
    t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(t)
    ws.freeze_panes = ws.cell(first_row + 1, 1)
    for j, h in enumerate(header, 1):
        width = (widths or {}).get(h) or min(max(len(str(h)) + 4, *(len(str(r[j - 1] or "")) + 2 for r in rows[:200])), 46)
        ws.column_dimensions[get_column_letter(j)].width = width


def main():
    con = sqlite3.connect(DB)
    wb = Workbook()

    ws = wb.active
    ws.title = "Read me"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 92
    ws["B2"], ws["B2"].font = "Cryptobel client base: clean-up", H1
    ws["B3"], ws["B3"].font = DISCLOSURE, BODY
    lines = [("Raw export", "The file as it was exported: one line per form filled in, typed by hand over three years."),
             ("Clean base", "One line per client after the SQL cleaning. Filter any column to build a list."),
             ("Summary", "Counts by segment, language and last contact. The cells are formulas on the clean base."),
             ("Quality checks", "Twelve controls counted before and after cleaning."),
             ("Cleaning log", "What each rule changed."),
             ("Email ready", "Clients with a valid address and consent: the list an e-mail campaign can use."),
             ("Date of the export", EXTRACT_DATE)]
    for i, (a, b) in enumerate(lines, 5):
        ws.cell(i, 2, a).font = H2
        ws.cell(i, 3, b).font = BODY
        ws.cell(i, 3).alignment = Alignment(wrap_text=True, vertical="top")

    ws = wb.create_sheet("Raw export")
    with open(RAW / "clients_export.csv", encoding="utf-8", newline="") as f:
        raw = list(csv.reader(f))
    add_table(ws, "RawExport", raw[0], raw[1:])

    ws = wb.create_sheet("Clean base")
    cur = con.execute("SELECT * FROM clients_clean ORDER BY client_id")
    header = [c[0] for c in cur.description]
    clean = cur.fetchall()
    add_table(ws, "CleanBase", header, clean)
    col = {h: get_column_letter(i) for i, h in enumerate(header, 1)}

    def rng(h):
        return f"'Clean base'!${col[h]}:${col[h]}"

    ws = wb.create_sheet("Summary")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 34
    for c in "CDEFGH":
        ws.column_dimensions[c].width = 14
    ws["B2"], ws["B2"].font = "Summary of the clean base", H1
    ws["B3"], ws["B3"].font = "Every figure is an Excel formula on the sheet 'Clean base'.", BODY

    def block(top, title, heads):
        ws.cell(top, 2, title).font = H2
        for j, h in enumerate(heads, 2):
            c = ws.cell(top + 1, j, h)
            c.font, c.fill = HEAD, PatternFill("solid", fgColor=NAVY)
            c.alignment = Alignment(horizontal="left" if j == 2 else "right")

    total = f"COUNTA({rng('client_id')})-1"
    segments = [r[0] for r in con.execute("SELECT DISTINCT segment FROM clients_clean ORDER BY 1")]
    block(5, "What marketing can do with each client", ["Segment", "Clients", "Share"])
    for i, s in enumerate(segments, 7):
        ws.cell(i, 2, s)
        ws.cell(i, 3, f'=COUNTIFS({rng("segment")},B{i})')
        ws.cell(i, 4, f"=C{i}/({total})").number_format = "0.0%"
    end = 7 + len(segments)
    ws.cell(end, 2, "Total").font = H2
    ws.cell(end, 3, f"=SUM(C7:C{end - 1})").font = H2

    top = end + 2
    langs = ["FR", "NL", "EN", "Unknown"]
    block(top, "Segments by language", ["Segment"] + langs + ["Total"])
    for i, s in enumerate(segments, top + 2):
        ws.cell(i, 2, s)
        for j, lang in enumerate(langs, 3):
            ws.cell(i, j, f'=COUNTIFS({rng("segment")},$B{i},{rng("language")},{get_column_letter(j)}${top + 1})')
        ws.cell(i, 3 + len(langs), f"=SUM(C{i}:{get_column_letter(2 + len(langs))}{i})")

    top = top + len(segments) + 3
    block(top, "E-mail ready clients by time since last contact", ["Last contact", "Clients", "Share"])
    recency = [r[0] for r in con.execute("SELECT DISTINCT contact_recency FROM clients_clean ORDER BY 1")]
    for i, s in enumerate(recency, top + 2):
        ws.cell(i, 2, s)
        ws.cell(i, 3, f'=COUNTIFS({rng("contact_recency")},B{i},{rng("segment")},"1 Email ready")')
        ws.cell(i, 4, f'=C{i}/COUNTIFS({rng("segment")},"1 Email ready")').number_format = "0.0%"

    top = top + len(recency) + 3
    block(top, "Contact details that can be used", ["Detail", "Clients", "Share"])
    for i, (lab, h) in enumerate([("Usable e-mail address", "email_valid"), ("Usable phone number", "phone_valid")], top + 2):
        ws.cell(i, 2, lab)
        ws.cell(i, 3, f"=SUM({rng(h)})")
        ws.cell(i, 4, f"=C{i}/({total})").number_format = "0.0%"
    for row in ws.iter_rows(min_row=5):
        for c in row:
            if c.value is not None and not c.font.bold:
                c.font = BODY

    ws = wb.create_sheet("Quality checks")
    add_table(ws, "QualityChecks", ["No", "Control", "Lines in raw export", "Lines in clean base"],
              con.execute("SELECT * FROM quality_checks ORDER BY check_no").fetchall())
    ws = wb.create_sheet("Cleaning log")
    add_table(ws, "CleaningLog", ["Step", "Rule", "Lines affected", "Action"],
              con.execute("SELECT * FROM cleaning_log ORDER BY step").fetchall())
    ws = wb.create_sheet("Email ready")
    cur = con.execute("SELECT * FROM v_mailing_list")
    add_table(ws, "EmailReady", [c[0] for c in cur.description], cur.fetchall())

    EXCEL.mkdir(exist_ok=True)
    out = EXCEL / "Cryptobel_client_base.xlsx"
    wb.save(out)
    con.close()
    print(f"Excel workbook written: {out.name} ({len(raw) - 1} raw lines, {len(clean)} clients)")


if __name__ == "__main__":
    main()
