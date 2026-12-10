# DAX measures

> Professional context based on a real internship at Cryptobel. Public reconstruction using fictitious data: no real person appears in this project.

16 measures, written once in `src/build_powerbi.py`.

### Clients

Table `Clients` · format `#,0` · One line per client after cleaning.

```DAX
Clients = COUNTROWS ( Clients )
```

### Email Usable %

Table `Clients` · format `0%` · Share of clients with an e-mail address that can be used.

```DAX
Email Usable % = DIVIDE ( SUM ( Clients[email_valid] ), [Clients] )
```

### Phone Usable %

Table `Clients` · format `0%` · Share of clients with a phone number that can be used.

```DAX
Phone Usable % = DIVIDE ( SUM ( Clients[phone_valid] ), [Clients] )
```

### Avg Fields Filled

Table `Clients` · format `0.0` · Out of the eight useful fields.

```DAX
Avg Fields Filled = AVERAGE ( Clients[filled_fields] )
```

### Sign-ups

Table `Clients` · format `#,0` · Clients with a known sign-up date.

```DAX
Sign-ups = CALCULATE ( [Clients], NOT ISBLANK ( Clients[signup_date] ) )
```

### Email Ready

Table `Clients` · format `#,0` · Valid e-mail address and consent given.

```DAX
Email Ready = CALCULATE ( [Clients], Clients[segment] = "1 Email ready" ) + 0
```

### Email Ready %

Table `Clients` · format `0%`

```DAX
Email Ready % = DIVIDE ( [Email Ready], [Clients] )
```

### Ask for Consent

Table `Clients` · format `#,0` · Valid e-mail address, consent not recorded.

```DAX
Ask for Consent = CALCULATE ( [Clients], Clients[segment] = "2 Ask for consent" ) + 0
```

### Phone Follow-up

Table `Clients` · format `#,0` · No usable e-mail address, usable phone number.

```DAX
Phone Follow-up = CALCULATE ( [Clients], Clients[segment] = "3 Phone follow-up" ) + 0
```

### Do Not Contact

Table `Clients` · format `#,0` · Consent refused.

```DAX
Do Not Contact = CALCULATE ( [Clients], Clients[segment] = "5 Do not contact" ) + 0
```

### To Relaunch First

Table `Clients` · format `#,0` · E-mail ready and not contacted for a year, or never.

```DAX
To Relaunch First = CALCULATE ( [Email Ready], Clients[contact_recency] IN { "3 Over 12 months", "4 Never contacted" } ) + 0
```

### Raw Lines

Table `RowCounts` · format `#,0` · Lines in the raw export.

```DAX
Raw Lines = CALCULATE ( SUM ( RowCounts[lines] ), RowCounts[step_no] = 1 )
```

### Test and Empty Lines Removed

Table `RowCounts` · format `#,0`

```DAX
Test and Empty Lines Removed = CALCULATE ( SUM ( RowCounts[lines] ), RowCounts[step_no] IN { 2, 3 } )
```

### Duplicate Lines Merged

Table `RowCounts` · format `#,0`

```DAX
Duplicate Lines Merged = CALCULATE ( SUM ( RowCounts[lines] ), RowCounts[step_no] = 4 )
```

### Defects in Raw Export

Table `QualityChecks` · format `#,0` · Lines failing a control before cleaning.

```DAX
Defects in Raw Export = SUM ( QualityChecks[raw_lines] )
```

### Defects After Cleaning

Table `QualityChecks` · format `#,0` · Must stay at 0.

```DAX
Defects After Cleaning = SUM ( QualityChecks[clean_lines] ) + 0
```
