"""
Build the Power BI layer from this one file:

  powerbi/Cryptobel_Client_Base/     Power BI Project (PBIP): model in TMDL, 3 report pages
  powerbi/DAX_MEASURES.md            every measure, documented

The report reads the four CSV files of powerbi/data. Their folder is a model parameter (DataFolder),
so the project opens on any machine. Canvas 1280 x 720, navy and teal, white cards.
"""
import itertools
import json
import shutil
import uuid

import pandas as pd

from common import DISCLOSURE, POWERBI, POWERBI_DATA, ROOT

NAME = "Cryptobel_Client_Base"
PROJECT = POWERBI / NAME
FOOTER = "Fictitious data: public reconstruction, no real person. Context: a real internship at Cryptobel."


NAVY, TEAL, TEAL2, GREY, AMBER, RED, INK, MUTED, BORDER, PAGE_BG = (
    "#0D2A45", "#0F8B8D", "#65B8B5", "#C9D3DC", "#C7851A", "#B5473A", "#102033", "#607086", "#DCE4EA", "#F6F8FA")

_ids = itertools.count(1)


# --------------------------------------------------------------------------- literals
def lit(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def text(s: str) -> dict:
    return lit("'" + s.replace("'", "''") + "'")


def color(hex_code: str) -> dict:
    return {"solid": {"color": text(hex_code)}}


TRUE, FALSE = lit("true"), lit("false")


# --------------------------------------------------------------------------- fields
class Report:
    def __init__(self, measure_home: dict):
        self.measure_home = measure_home          # measure name -> table
        self.sections = []

    # a field is ("m", measure) or ("c", table, column)
    def _entity(self, f):
        return self.measure_home[f[1]] if f[0] == "m" else f[1]

    def _prop(self, f):
        return f[1] if f[0] == "m" else f[2]

    def ref(self, f):
        return f"{self._entity(f)}.{self._prop(f)}"

    def _expr(self, f, alias):
        kind = "Measure" if f[0] == "m" else "Column"
        return {kind: {"Expression": {"SourceRef": {"Source": alias}}, "Property": self._prop(f)}}

    def query(self, fields, order_by=None, descending=True):
        aliases, frm = {}, []
        for f in fields + ([order_by] if order_by else []):
            e = self._entity(f)
            if e not in aliases:
                aliases[e] = f"t{len(aliases)}"
                frm.append({"Name": aliases[e], "Entity": e, "Type": 0})
        select, seen = [], set()
        for f in fields:
            r = self.ref(f)
            if r in seen:
                continue
            seen.add(r)
            select.append({**self._expr(f, aliases[self._entity(f)]), "Name": r, "NativeReferenceName": self._prop(f)})
        q = {"Version": 2, "From": frm, "Select": select}
        if order_by:
            q["OrderBy"] = [{"Direction": 2 if descending else 1,
                             "Expression": self._expr(order_by, aliases[self._entity(order_by)])}]
        return q

    # ----------------------------------------------------------------------- visual container
    def container(self, page, x, y, w, h, single_visual):
        z = len(page["visualContainers"]) * 1000
        name = f"{next(_ids):020x}"
        config = {"name": name,
                  "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
                  "singleVisual": single_visual}
        page["visualContainers"].append({"x": x, "y": y, "z": z, "width": w, "height": h,
                                         "config": json.dumps(config), "filters": "[]"})

    def visual(self, page, vtype, x, y, w, h, roles: dict, title=None, objects=None, order_by=None,
               descending=True, card_style=True, slicer_sync=None):
        fields = [f for fs in roles.values() for f in fs]
        projections = {role: [{"queryRef": self.ref(f), **({"active": True} if vtype == "slicer" else {})}
                              for f in fs] for role, fs in roles.items()}
        vc = {}
        if title:
            vc["title"] = [{"properties": {"show": TRUE, "text": text(title), "fontColor": color(INK),
                                           "fontSize": lit("11D"), "bold": TRUE}}]
        else:
            vc["title"] = [{"properties": {"show": FALSE}}]
        if card_style:
            vc["background"] = [{"properties": {"show": TRUE, "color": color("#FFFFFF"), "transparency": lit("0D")}}]
            vc["border"] = [{"properties": {"show": TRUE, "color": color(BORDER), "radius": lit("8D")}}]
            vc["padding"] = [{"properties": {"top": lit("10D"), "bottom": lit("10D"), "left": lit("12D"),
                                             "right": lit("12D")}}]
        sv = {"visualType": vtype, "projections": projections,
              "prototypeQuery": self.query(fields, order_by, descending),
              "drillFilterOtherVisuals": True, "hasDefaultSort": order_by is None,
              "objects": objects or {}, "vcObjects": vc}
        if slicer_sync:
            sv["syncGroup"] = {"groupName": slicer_sync, "fieldChanges": True, "filterChanges": True}
        self.container(page, x, y, w, h, sv)

    def textbox(self, page, x, y, w, h, paragraphs):
        """paragraphs: list of (text, size_pt, bold, color)."""
        paras = [{"textRuns": [{"value": t, "textStyle": {"fontSize": f"{size}pt", "color": col,
                                                          **({"fontWeight": "bold"} if bold else {})}}]}
                 for t, size, bold, col in paragraphs]
        self.container(page, x, y, w, h, {
            "visualType": "textbox", "drillFilterOtherVisuals": True,
            "objects": {"general": [{"properties": {"paragraphs": paras}}]},
            "vcObjects": {"background": [{"properties": {"show": FALSE}}]}})

    # ----------------------------------------------------------------------- page
    def page(self, title, question, slicers=True):
        p = {"config": json.dumps({"objects": {"background": [{"properties": {"color": color(PAGE_BG),
                                                                              "transparency": lit("0D")}}]}}),
             "displayName": title, "displayOption": 1, "filters": "[]", "height": 720.0,
             "name": f"ReportSection{len(self.sections) + 1}", "ordinal": len(self.sections),
             "visualContainers": [], "width": 1280.0}
        self.sections.append(p)
        self.textbox(p, 12, 4, 660, 66, [(title, 16, True, NAVY), (question, 10, False, MUTED)])
        if slicers:
            for i, (label, column) in enumerate([("Language", "language"), ("Region", "region"),
                                                 ("Interest", "interest")]):
                self.visual(p, "slicer", 692 + i * 196, 2, 184, 72, {"Values": [("c", "Clients", column)]},
                            title=label, objects={"data": [{"properties": {"mode": text("Dropdown")}}],
                                                  "header": [{"properties": {"show": FALSE}}]},
                            slicer_sync=label.lower())
        self.textbox(p, 16, 688, 1100, 30, [(FOOTER, 8, False, MUTED)])
        return p

    def cards(self, page, measures, y=80, h=80):
        n = len(measures)
        gap = 12
        w = (1248 - gap * (n - 1)) / n
        for i, m in enumerate(measures):
            self.visual(page, "card", round(16 + i * (w + gap)), y, round(w), h, {"Values": [("m", m)]},
                        objects={"labels": [{"properties": {"color": color(NAVY), "fontSize": lit("22D")}}],
                                 "categoryLabels": [{"properties": {"color": color(MUTED), "fontSize": lit("9D")}}]})

    def build(self) -> dict:
        return {"config": json.dumps({"version": "5.59", "themeCollection": {}, "activeSectionIndex": 0,
                                      "linguisticSchemaSyncVersion": 0, "objects": {}}),
                "layoutOptimization": 0, "resourcePackages": [], "sections": self.sections}


# --------------------------------------------------------------------------- common chart settings
def bar_objects(fill=TEAL, labels=True, series_colors=None):
    obj = {"categoryAxis": [{"properties": {"showAxisTitle": FALSE}}],
           "valueAxis": [{"properties": {"showAxisTitle": FALSE, "show": FALSE if labels else TRUE}}],
           "labels": [{"properties": {"show": TRUE if labels else FALSE, "color": color(INK)}}]}
    if series_colors:
        obj["dataPoint"] = [{"properties": {"fill": color(c)}, "selector": {"metadata": ref}}
                            for ref, c in series_colors.items()]
    else:
        obj["dataPoint"] = [{"properties": {"fill": color(fill)}}]
    return obj


# --------------------------------------------------------------------------- measures (table, name, dax, format, folder, description)
MEASURES = [
    ("Clients", "Clients", "COUNTROWS ( Clients )", "#,0", "1 Base", "One line per client after cleaning."),
    ("Clients", "Email Usable %", "DIVIDE ( SUM ( Clients[email_valid] ), [Clients] )", "0%", "1 Base",
     "Share of clients with an e-mail address that can be used."),
    ("Clients", "Phone Usable %", "DIVIDE ( SUM ( Clients[phone_valid] ), [Clients] )", "0%", "1 Base",
     "Share of clients with a phone number that can be used."),
    ("Clients", "Avg Fields Filled", "AVERAGE ( Clients[filled_fields] )", "0.0", "1 Base",
     "Out of the eight useful fields."),
    ("Clients", "Sign-ups", "CALCULATE ( [Clients], NOT ISBLANK ( Clients[signup_date] ) )", "#,0", "1 Base",
     "Clients with a known sign-up date."),
    ("Clients", "Email Ready", 'CALCULATE ( [Clients], Clients[segment] = "1 Email ready" ) + 0', "#,0",
     "2 Marketing", "Valid e-mail address and consent given."),
    ("Clients", "Email Ready %", "DIVIDE ( [Email Ready], [Clients] )", "0%", "2 Marketing", ""),
    ("Clients", "Ask for Consent", 'CALCULATE ( [Clients], Clients[segment] = "2 Ask for consent" ) + 0', "#,0",
     "2 Marketing", "Valid e-mail address, consent not recorded."),
    ("Clients", "Phone Follow-up", 'CALCULATE ( [Clients], Clients[segment] = "3 Phone follow-up" ) + 0', "#,0",
     "2 Marketing", "No usable e-mail address, usable phone number."),
    ("Clients", "Do Not Contact", 'CALCULATE ( [Clients], Clients[segment] = "5 Do not contact" ) + 0', "#,0",
     "2 Marketing", "Consent refused."),
    ("Clients", "To Relaunch First",
     'CALCULATE ( [Email Ready], Clients[contact_recency] IN { "3 Over 12 months", "4 Never contacted" } ) + 0',
     "#,0", "2 Marketing", "E-mail ready and not contacted for a year, or never."),
    ("RowCounts", "Raw Lines", "CALCULATE ( SUM ( RowCounts[lines] ), RowCounts[step_no] = 1 )", "#,0",
     "3 Cleaning", "Lines in the raw export."),
    ("RowCounts", "Test and Empty Lines Removed",
     "CALCULATE ( SUM ( RowCounts[lines] ), RowCounts[step_no] IN { 2, 3 } )", "#,0", "3 Cleaning", ""),
    ("RowCounts", "Duplicate Lines Merged", "CALCULATE ( SUM ( RowCounts[lines] ), RowCounts[step_no] = 4 )",
     "#,0", "3 Cleaning", ""),
    ("QualityChecks", "Defects in Raw Export", "SUM ( QualityChecks[raw_lines] )", "#,0", "3 Cleaning",
     "Lines failing a control before cleaning."),
    ("QualityChecks", "Defects After Cleaning", "SUM ( QualityChecks[clean_lines] ) + 0", "#,0", "3 Cleaning",
     "Must stay at 0."),
]
PAGES = ["Data Quality", "Client Base", "Marketing Relaunch"]
PANDAS_TO_TMDL = {"int64": ("int64", "Int64.Type"), "float64": ("double", "type number"),
                  "object": ("string", "type text"), "str": ("string", "type text"), "string": ("string", "type text")}
TEXT_COLUMNS = {"postcode", "phone"}                 # never numbers, whatever they look like


def build_report() -> dict:
    r = Report({m: t for t, m, *_ in MEASURES})
    M = lambda name: ("m", name)  # noqa: E731
    C = lambda col: ("c", "Clients", col)  # noqa: E731
    ref = r.ref

    p = r.page("Data Quality", "What was wrong in the export, and is it fixed?", slicers=False)
    r.cards(p, ["Raw Lines", "Test and Empty Lines Removed", "Duplicate Lines Merged", "Clients",
                "Email Usable %", "Phone Usable %"])
    r.visual(p, "clusteredBarChart", 16, 170, 700, 518,
             {"Category": [("c", "QualityChecks", "check_name")],
              "Y": [M("Defects in Raw Export"), M("Defects After Cleaning")]},
             title="Lines failing each control: raw export vs clean base", order_by=M("Defects in Raw Export"),
             objects=bar_objects(series_colors={ref(M("Defects in Raw Export")): GREY,
                                                ref(M("Defects After Cleaning")): TEAL}))
    r.visual(p, "tableEx", 728, 170, 536, 518,
             {"Values": [("c", "CleaningLog", "Rule"), ("c", "CleaningLog", "Lines"),
                         ("c", "CleaningLog", "Action")]},
             title="Cleaning rules applied")

    p = r.page("Client Base", "Who is in the base once it is clean?")
    r.cards(p, ["Clients", "Email Usable %", "Phone Usable %", "Avg Fields Filled"])
    r.visual(p, "clusteredColumnChart", 16, 170, 616, 256, {"Category": [C("signup_quarter")], "Y": [M("Sign-ups")]},
             title="Sign-ups by quarter", order_by=C("signup_quarter"), descending=False,
             objects=bar_objects())
    r.visual(p, "clusteredBarChart", 644, 170, 620, 256, {"Category": [C("source")], "Y": [M("Clients")]},
             title="Clients by source", order_by=M("Clients"), objects=bar_objects())
    r.visual(p, "clusteredBarChart", 16, 438, 400, 250, {"Category": [C("region")], "Y": [M("Clients")]},
             title="Clients by region", order_by=M("Clients"), objects=bar_objects(fill=NAVY))
    r.visual(p, "clusteredColumnChart", 428, 438, 400, 250, {"Category": [C("language")], "Y": [M("Clients")]},
             title="Clients by language", order_by=M("Clients"), objects=bar_objects(fill=NAVY))
    r.visual(p, "clusteredBarChart", 840, 438, 424, 250, {"Category": [C("interest")], "Y": [M("Clients")]},
             title="Clients by interest", order_by=M("Clients"), objects=bar_objects())

    p = r.page("Marketing Relaunch", "Who can be contacted, how, and who comes first?")
    r.cards(p, ["Email Ready", "Ask for Consent", "Phone Follow-up", "Do Not Contact", "To Relaunch First"])
    r.visual(p, "clusteredBarChart", 16, 170, 616, 256, {"Category": [C("segment")], "Y": [M("Clients")]},
             title="What marketing can do with each client", order_by=C("segment"), descending=False,
             objects=bar_objects())
    r.visual(p, "clusteredColumnChart", 644, 170, 620, 256,
             {"Category": [C("contact_recency")], "Y": [M("Email Ready")]},
             title="E-mail ready clients by time since last contact", order_by=C("contact_recency"),
             descending=False, objects=bar_objects(fill=NAVY))
    r.visual(p, "clusteredBarChart", 16, 438, 400, 250, {"Category": [C("interest")], "Y": [M("To Relaunch First")]},
             title="To relaunch first, by interest", order_by=M("To Relaunch First"), objects=bar_objects())
    r.visual(p, "clusteredColumnChart", 428, 438, 300, 250,
             {"Category": [C("language")], "Y": [M("To Relaunch First")]},
             title="To relaunch first, by language", order_by=M("To Relaunch First"),
             objects=bar_objects(fill=NAVY))
    r.visual(p, "pivotTable", 740, 438, 524, 250,
             {"Rows": [C("source")], "Values": [M("Clients"), M("Email Ready"), M("Email Ready %"),
                                                M("Ask for Consent")]},
             title="E-mail ready by source", order_by=M("Clients"))
    return r.build()


def tag() -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "cryptobel-clients-" + str(next(tag.counter))))


tag.counter = iter(range(1, 100000))


def tmdl_table(name: str, df: pd.DataFrame) -> str:
    lines = [f"table {name}", f"\tlineageTag: {tag()}", ""]
    for t, m, dax, fmt, folder, desc in MEASURES:
        if t != name:
            continue
        if desc:
            lines.append(f"\t/// {desc}")
        lines += [f"\tmeasure '{m}' = {dax}", f'\t\tformatString: "{fmt}"', f"\t\tdisplayFolder: {folder}",
                  f"\t\tlineageTag: {tag()}", ""]
    types = []
    for col, dtype in df.dtypes.items():
        whole = str(dtype) == "float64" and (df[col].dropna() % 1 == 0).all()
        if col in TEXT_COLUMNS:
            tm, mt = "string", "type text"
        elif col.endswith("_date"):
            tm, mt = "dateTime", "type date"
        elif whole:
            tm, mt = "int64", "Int64.Type"
        else:
            tm, mt = PANDAS_TO_TMDL.get(str(dtype), ("string", "type text"))
        types.append((col, mt))
        lines += [f"\tcolumn {col}", f"\t\tdataType: {tm}"]
        if tm == "dateTime":
            lines.append("\t\tformatString: dd/mm/yyyy")
        lines += ["\t\tsummarizeBy: none", f"\t\tsourceColumn: {col}", f"\t\tlineageTag: {tag()}", ""]
    type_list = ", ".join(f'{{"{c}", {t}}}' for c, t in types)
    lines += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
              f'\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & "{name}.csv"), '
              '[Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
              "\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
              "\t\t\t\t    EmptyToNull = Table.ReplaceValue(Promoted, \"\", null, Replacer.ReplaceValue, "
              "Table.ColumnNames(Promoted)),",
              f'\t\t\t\t    Typed = Table.TransformColumnTypes(EmptyToNull, {{{type_list}}}, "en-US")',
              "\t\t\t\tin", "\t\t\t\t    Typed", ""]
    return "\n".join(lines)


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main():
    tables = {n: pd.read_csv(POWERBI_DATA / f"{n}.csv", dtype={c: str for c in TEXT_COLUMNS})
              for n in ["Clients", "QualityChecks", "RowCounts", "CleaningLog"]}
    if PROJECT.exists():
        shutil.rmtree(PROJECT)
    sm, rp = PROJECT / f"{NAME}.SemanticModel", PROJECT / f"{NAME}.Report"
    write(PROJECT / f"{NAME}.pbip", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}}, indent=2))
    write(sm / "definition.pbism", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {"qnaEnabled": False}}, indent=2))
    write(sm / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    folder = str(POWERBI_DATA) + "\\"
    write(sm / "definition" / "expressions.tmdl",
          "/// Folder that contains the CSV files (powerbi/data). Change it after cloning the repository.\n"
          f'expression DataFolder = "{folder}" meta [IsParameterQuery = true, Type = "Text", '
          'IsParameterQueryRequired = true]\n'
          f"\tlineageTag: {tag()}\n")
    model = [f"/// {DISCLOSURE}", "model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
             "\tdiscourageImplicitMeasures", "\tsourceQueryCulture: en-US", "",
             "\tannotation Disclosure = Fictitious data - no real person", ""]
    model += [f"ref table {t}" for t in tables]
    write(sm / "definition" / "model.tmdl", "\n".join(model) + "\n")
    for name, df in tables.items():
        write(sm / "definition" / "tables" / f"{name}.tmdl", tmdl_table(name, df))
    write(rp / "definition.pbir", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}}, indent=2))
    report = build_report()
    assert [s["displayName"] for s in report["sections"]] == PAGES
    write(rp / "report.json", json.dumps(report, indent=2, ensure_ascii=False))

    doc = ["# DAX measures", "", f"> {DISCLOSURE}", "",
           f"{len(MEASURES)} measures, written once in `src/build_powerbi.py`.", ""]
    for t, m, dax, fmt, f, desc in MEASURES:
        doc += [f"### {m}", "", f"Table `{t}` · format `{fmt}`" + (f" · {desc}" if desc else ""), "",
                "```DAX", f"{m} = {dax}", "```", ""]
    write(POWERBI / "DAX_MEASURES.md", "\n".join(doc))
    print(f"Power BI project written: {PROJECT.relative_to(ROOT)} ({len(tables)} tables, {len(MEASURES)} measures)")


if __name__ == "__main__":
    main()
