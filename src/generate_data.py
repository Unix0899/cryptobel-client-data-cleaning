"""
Generate the fictitious raw export: about 1,000 people, entered by hand over three years, with the
defects a contact base collects over time (duplicates, mixed formats, empty fields, test rows).

Nothing here is real. E-mail addresses use the reserved ".example" domain and phone numbers follow an
obviously artificial pattern (0499 55 xx xx). Fixed seed: the same file is produced on every run.
"""
import csv
import random
from datetime import date, timedelta

from common import EXTRACT_DATE, RAW, REF

SEED = 2025
PEOPLE = 1018

FIRST = ["Camille", "Lucas", "Emma", "Louis", "Julie", "Thomas", "Sarah", "Nathan", "Laura", "Maxime", "Chloé",
         "Antoine", "Manon", "Nicolas", "Léa", "Julien", "Marie", "Pierre", "Sophie", "Hugo", "Elise", "Arthur",
         "Pauline", "Simon", "Charlotte", "Mathieu", "Amélie", "Olivier", "Inès", "Benoît", "Nora", "Yassine",
         "Fatima", "Mehdi", "Aya", "Karim", "Lotte", "Jef", "Emma", "Daan", "Femke", "Wout", "Sanne", "Bram",
         "Lies", "Koen", "An", "Pieter", "Eva", "Jonas", "Noor", "Tom", "Ines", "David", "Clara", "Kevin",
         "Aline", "Quentin", "Céline", "Romain"]
LAST = ["Dubois", "Lambert", "Martin", "Dupont", "Simon", "Leroy", "Laurent", "Claes", "Peeters", "Janssens",
        "Maes", "Jacobs", "Mertens", "Willems", "Goossens", "Wouters", "De Smet", "Vermeulen", "Van Damme",
        "Hermans", "Michiels", "Desmet", "Lemaire", "Renard", "François", "Gérard", "Petit", "Henry", "Denis",
        "Collin", "Bertrand", "Marchal", "Noël", "Fontaine", "Charlier", "Dumont", "Lejeune", "Adam", "Thiry",
        "El Amrani", "Benali", "Haddad", "Nguyen", "Kaya", "Yilmaz", "Pauwels", "Segers", "De Clercq", "Aerts",
        "Smets", "Bogaert", "Carlier", "Delvaux", "Evrard", "Gilson", "Hubert", "Jadot", "Lecomte", "Massart"]
DOMAINS = ["mail.example", "post.example", "webmail.example", "inbox.example", "courrier.example"]

# postcode, reference city, region, alternative spellings typed by hand
POSTCODES = [
    ("1000", "Bruxelles", "Brussels", ["Brussel", "Brussels", "Bxl"]),
    ("1030", "Schaerbeek", "Brussels", ["Schaarbeek"]),
    ("1040", "Etterbeek", "Brussels", []),
    ("1050", "Ixelles", "Brussels", ["Elsene"]),
    ("1060", "Saint-Gilles", "Brussels", ["St-Gilles", "Sint-Gillis"]),
    ("1070", "Anderlecht", "Brussels", []),
    ("1080", "Molenbeek-Saint-Jean", "Brussels", ["Molenbeek"]),
    ("1180", "Uccle", "Brussels", ["Ukkel"]),
    ("1190", "Forest", "Brussels", ["Vorst"]),
    ("1200", "Woluwe-Saint-Lambert", "Brussels", ["Woluwe"]),
    ("1300", "Wavre", "Wallonia", []),
    ("1348", "Louvain-la-Neuve", "Wallonia", ["LLN"]),
    ("1400", "Nivelles", "Wallonia", []),
    ("4000", "Liège", "Wallonia", ["Liege", "Luik"]),
    ("4800", "Verviers", "Wallonia", []),
    ("5000", "Namur", "Wallonia", ["Namen"]),
    ("6000", "Charleroi", "Wallonia", []),
    ("6700", "Arlon", "Wallonia", []),
    ("7000", "Mons", "Wallonia", ["Bergen"]),
    ("7500", "Tournai", "Wallonia", ["Doornik"]),
    ("1500", "Halle", "Flanders", []),
    ("1800", "Vilvoorde", "Flanders", ["Vilvorde"]),
    ("2000", "Antwerpen", "Flanders", ["Anvers", "Antwerp"]),
    ("2800", "Mechelen", "Flanders", ["Malines"]),
    ("3000", "Leuven", "Flanders", ["Louvain"]),
    ("3500", "Hasselt", "Flanders", []),
    ("8000", "Brugge", "Flanders", ["Bruges"]),
    ("8500", "Kortrijk", "Flanders", ["Courtrai"]),
    ("9000", "Gent", "Flanders", ["Gand", "Ghent"]),
    ("9300", "Aalst", "Flanders", ["Alost"]),
]
REGION_WEIGHT = {"Brussels": 5, "Wallonia": 3, "Flanders": 2}

# field, clean label, labels found in the export
LABELS = [
    ("language", "FR", ["FR", "fr", "Français", "francais", "French", "Fr"]),
    ("language", "NL", ["NL", "nl", "Nederlands", "Dutch", "Néerlandais"]),
    ("language", "EN", ["EN", "en", "English", "Anglais"]),
    ("source", "Webinar", ["Webinar", "webinar", "Webinaire", "WEBINAR", "Web-conf"]),
    ("source", "Event", ["Event", "Évènement", "Evenement", "event", "Salon"]),
    ("source", "Phone line", ["Phone", "Téléphone", "Tel", "Ligne téléphonique", "phone line"]),
    ("source", "Website form", ["Website", "Site web", "Formulaire", "site", "Web form"]),
    ("source", "Newsletter", ["Newsletter", "newsletter", "NL sign-up", "Lettre d'info"]),
    ("interest", "Getting started", ["Getting started", "Débuter", "debuter", "Beginner guide", "Bases"]),
    ("interest", "Security and scams", ["Security", "Sécurité", "Arnaques", "Scams", "securite"]),
    ("interest", "Taxes", ["Taxes", "Fiscalité", "fiscalite", "Tax"]),
    ("interest", "Investing", ["Investing", "Investir", "Investissement", "investing"]),
    ("consent", "Yes", ["Oui", "oui", "Yes", "yes", "Y", "1", "OK"]),
    ("consent", "No", ["Non", "non", "No", "no", "N", "0"]),
]
COLUMNS = ["client_id", "first_name", "last_name", "email", "phone", "postcode", "city", "language",
           "signup_date", "source", "interest", "newsletter_consent", "last_contact_date"]


def messy_case(rng, s):
    r = rng.random()
    if r < 0.62:
        return s
    if r < 0.78:
        return s.upper()
    if r < 0.92:
        return s.lower()
    return f" {s}  " if rng.random() < 0.5 else s + " "


def fmt_phone(rng, digits9, style=None):
    """digits9 = national number without the leading 0 (499550123)."""
    a, b, c, d = digits9[:3], digits9[3:5], digits9[5:7], digits9[7:9]
    styles = [f"0{a} {b} {c} {d}", f"0{a}/{b}.{c}.{d}", f"+32{digits9}", f"0032 {a} {b} {c} {d}",
              f"+32 (0){a} {b} {c} {d}", f"0{digits9}", f"0{a}-{b}-{c}-{d}", digits9]
    weights = [30, 14, 14, 6, 6, 22, 5, 3]
    return style if style else rng.choices(styles, weights)[0]


def fmt_date(rng, d):
    return rng.choices([d.isoformat(), d.strftime("%d/%m/%Y"), d.strftime("%d-%m-%Y"), d.strftime("%Y/%m/%d")],
                       [46, 34, 12, 8])[0]


def label(rng, field, clean):
    return rng.choice(next(v for f, c, v in LABELS if f == field and c == clean))


def ascii_fold(s):
    table = str.maketrans("éèêëàâîïôöûüçÉÈ", "eeeeaaiioouucEE")
    return s.translate(table).lower().replace(" ", "").replace("'", "")


def sqlite_lower(s):
    """What SQLite's LOWER() returns: only unaccented letters change. The reference tables list labels
    in that form, so 'ÉVÈNEMENT' typed in capitals is still recognised by a plain SQL join."""
    return "".join(c.lower() if c.isascii() else c for c in s)


def main():
    rng = random.Random(SEED)
    extract = date.fromisoformat(EXTRACT_DATE)
    start = date(2022, 1, 10)
    span = (extract - start).days - 14
    by_region = {r: [p for p in POSTCODES if p[2] == r] for r in REGION_WEIGHT}
    used_mail, people = set(), []
    phones = rng.sample(range(10000), PEOPLE)
    for i in range(PEOPLE):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        region = rng.choices(list(REGION_WEIGHT), list(REGION_WEIGHT.values()))[0]
        pc, city, _, alts = rng.choice(by_region[region])
        lang = {"Brussels": ["FR"] * 7 + ["NL"] * 2 + ["EN"] * 2, "Wallonia": ["FR"] * 19 + ["EN"],
                "Flanders": ["NL"] * 15 + ["FR"] * 3 + ["EN"] * 2}[region]
        base = f"{ascii_fold(first)}.{ascii_fold(last)}"
        mail, n = f"{base}@{rng.choice(DOMAINS)}", 1
        while mail in used_mail:
            n += 1
            mail = f"{base}{n}@{rng.choice(DOMAINS)}"
        used_mail.add(mail)
        signup = start + timedelta(days=int(span * rng.random() ** 0.75))     # more sign-ups in recent months
        contacted = rng.random() < 0.64
        last_contact = signup + timedelta(days=rng.randint(0, (extract - signup).days)) if contacted else None
        people.append({
            "first": first, "last": last, "mail": mail, "phone": f"49955{phones[i]:04d}", "pc": pc, "city": city,
            "alts": alts, "lang": rng.choice(lang), "signup": signup, "last_contact": last_contact,
            "source": rng.choices(["Webinar", "Event", "Phone line", "Website form", "Newsletter"],
                                  [30, 16, 12, 24, 18])[0],
            "interest": rng.choices(["Getting started", "Security and scams", "Taxes", "Investing"],
                                    [36, 30, 14, 20])[0],
            "consent": rng.choices(["Yes", "No", ""], [58, 13, 29])[0],
            # which contact details this person really gave
            "has_mail": rng.random() > 0.07, "has_phone": rng.random() > 0.12,
        })

    def row(p, duplicate=False):
        r = dict.fromkeys(COLUMNS, "")
        r["first_name"], r["last_name"] = messy_case(rng, p["first"]), messy_case(rng, p["last"])
        if p["has_mail"]:
            m = p["mail"]
            x = rng.random()
            if not duplicate and x < 0.032:                       # typed wrong: not a usable address
                m = rng.choice([m.replace("@", ""), m.replace(".example", ",example"), m.replace("@", "@@"),
                                m.split(".example")[0].split("@")[0] + "@" + "mail"])
                p["bad_mail"] = True
            elif x < 0.20:
                m = m.upper() if rng.random() < 0.5 else m.capitalize()
            elif x < 0.26:
                m = " " + m + " "
            r["email"] = m
        if p["has_phone"]:
            if not duplicate and rng.random() < 0.016:
                r["phone"] = "0" + p["phone"][:6]                 # too short to be a number
                p["bad_phone"] = True
            else:
                r["phone"] = fmt_phone(rng, p["phone"])
        if rng.random() > 0.05:
            r["postcode"] = p["pc"] if rng.random() > 0.06 else "B-" + p["pc"]
        city = rng.choice([p["city"]] * 5 + p["alts"]) if rng.random() > 0.04 else ""
        r["city"] = messy_case(rng, city) if city else ""
        r["language"] = label(rng, "language", p["lang"]) if rng.random() > 0.06 else ""
        if rng.random() > 0.03:
            d = p["signup"] if rng.random() > 0.006 else date(2031, p["signup"].month, min(p["signup"].day, 28))
            r["signup_date"] = fmt_date(rng, d)
        r["source"] = label(rng, "source", p["source"])
        r["interest"] = label(rng, "interest", p["interest"]) if rng.random() > 0.04 else ""
        r["newsletter_consent"] = label(rng, "consent", p["consent"]) if p["consent"] else ""
        if p["last_contact"]:
            r["last_contact_date"] = fmt_date(rng, p["last_contact"])
        return r

    rows = []
    for p in people:
        rows.append(row(p))
    # the same person entered again (a second form, a second event): 9 % of people, some of them three times
    for p in people:
        usable = (p["has_mail"] and not p.get("bad_mail")) or (p["has_phone"] and not p.get("bad_phone"))
        if usable and rng.random() < 0.095:
            for _ in range(2 if rng.random() < 0.12 else 1):
                d = row(p, duplicate=True)
                keep_mail = p["has_mail"] and not p.get("bad_mail")
                if p.get("bad_mail"):
                    d["email"] = ""                   # the person is then recognised by the phone number
                # a duplicate always keeps the detail that identifies the person, and often loses the rest
                if keep_mail and rng.random() < 0.35:
                    d["phone"] = ""
                if rng.random() < 0.4:
                    d["last_contact_date"] = ""
                if rng.random() < 0.3:
                    d["newsletter_consent"] = ""
                rows.append(d)
    # test entries and empty lines left in the file
    for name in ["test", "TEST", "Test", "xxx", "asdf", "demo", "test", "Test2", "essai", "ESSAI", "xxx", "test"]:
        r = dict.fromkeys(COLUMNS, "")
        r.update(first_name=name, last_name=rng.choice(["test", "xxx", "", "demo"]),
                 email=rng.choice(["test@test.example", "", "a@a.example"]), source=rng.choice(["Website", "site"]))
        rows.append(r)
    for _ in range(7):
        r = dict.fromkeys(COLUMNS, "")
        r["source"] = rng.choice(["Event", "Salon", "Tel"])
        rows.append(r)
    rng.shuffle(rows)
    for i, r in enumerate(rows, 1):
        r["client_id"] = f"CL-{i:04d}"

    RAW.mkdir(parents=True, exist_ok=True)
    REF.mkdir(parents=True, exist_ok=True)
    with open(RAW / "clients_export.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLUMNS)
        w.writeheader()
        w.writerows(rows)
    with open(REF / "ref_postcode.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["postcode", "city", "region"])
        w.writerows([(pc, c, r) for pc, c, r, _ in POSTCODES])
    with open(REF / "ref_city_alias.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["city_alias", "postcode"])
        for pc, c, _, alts in POSTCODES:
            for a in sorted({sqlite_lower(x) for n in [c] + alts for x in (n, n.upper())}):
                w.writerow([a, pc])
    with open(REF / "ref_label.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["field", "raw_label", "clean_label"])
        for field, clean, variants in LABELS:
            for v in sorted({sqlite_lower(y) for x in variants for y in (x, x.upper())}):
                w.writerow([field, v, clean])
    print(f"raw export written: {len(rows)} rows for {PEOPLE} fictitious people")


if __name__ == "__main__":
    main()
