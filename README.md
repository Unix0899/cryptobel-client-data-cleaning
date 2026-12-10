# Cryptobel client base: clean-up for marketing

> **Professional context based on a real internship at Cryptobel (Marketing Data Analyst Intern, January to June 2025).**
> **Public reconstruction using fictitious data. No real person appears in this project.**

![Power BI report, Marketing Relaunch page](dashboard/powerbi_03_marketing_relaunch.png)

*Power BI report, Marketing Relaunch page (screenshot from Power BI Desktop, fictitious data).*

## The problem

A base of about 1,000 clients had been filled in by hand for three years. The same person appeared several
times, phone numbers and dates were written in many ways and nobody knew how many clients could really be
contacted. Marketing could not relaunch its actions on that file.

> **How many clients are really in the base, and which ones can marketing contact today?**

## What I did

| Step | Tool | Result |
|---|---|---|
| 1. Load the export as it is | SQL (SQLite) | 1,155 lines, every column kept as text |
| 2. One format per field | SQL | names, e-mail addresses, phone numbers, dates, cities and labels standardised |
| 3. Remove what should not be there | SQL | 12 test entries and 7 empty lines removed, 118 duplicate lines merged |
| 4. Control | SQL | 12 controls counted before and after: 0 defect left in the clean base |
| 5. Hand over a file the team can use | Excel | clean base, summary in formulas, list ready for an e-mail campaign |
| 6. Show the result | Power BI | 3 pages: data quality, client base, marketing relaunch |

## Results (fictitious data)

- **1,155 lines became 1,018 clients.** One line in ten was a duplicate, a test or an empty line.
- **91% of clients have a usable e-mail address** and 86% a usable phone number.
- **531 clients (52%) can receive an e-mail campaign today**: valid address and consent given.
- **282 clients have a valid address but no recorded consent.** They must be asked before any campaign.
- **127 clients refused to be contacted.** They are kept out of every list.
- **281 clients agreed to be contacted and have heard nothing for a year, or never.** They are the first campaign to send.

## Three recommendations

1. **Start with the 281 clients never or no longer contacted**, in their language and on the topic they chose.
2. **Ask the 282 clients without recorded consent** for their agreement, with one short message.
3. **Stop the defects at the source**: one form with a required e-mail address, a consent box and drop-down
   lists for language, source and interest.

## Repository

```text
data/raw/clients_export.csv      fictitious export, as typed by hand
data/reference/                  postcodes, city spellings, label variants
sql/01_schema.sql                raw table and reference tables
sql/02_clean.sql                 the cleaning, in three steps
sql/03_quality_checks.sql        12 controls, before and after
sql/04_marketing_views.sql       segments and lists for marketing
sql/05_analysis.sql              10 questions asked of the clean base
data/clean/                      clean base and e-mail list (CSV)
excel/Cryptobel_client_base.xlsx raw export, clean base, summary in formulas, lists
powerbi/Cryptobel_Client_Base/   Power BI project (PBIP), 3 pages, 16 DAX measures
dashboard/                       screenshots of the report
tests/                           17 tests on the cleaning rules
```

## Run it

```bash
pip install -r requirements.txt
python run_pipeline.py            # rebuilds the data, the database, the Excel file and the Power BI project
python -m pytest -q tests         # 17 tests
```

To open the report, open `powerbi/Cryptobel_Client_Base/Cryptobel_Client_Base.pbip` in Power BI Desktop,
set the `DataFolder` parameter to your `powerbi/data` folder and refresh.

## About the data

The real base cannot be published. This repository rebuilds the same kind of file with invented people:
e-mail addresses use the reserved `.example` domain and phone numbers follow an artificial pattern.
A short Python script writes the fictitious export and runs the SQL files. The cleaning itself is plain SQL.
The figures above describe this fictitious file, not Cryptobel.
