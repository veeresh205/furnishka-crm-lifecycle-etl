# Technical Decisions and Assumptions

## 1. Technology Choices

- Python 3.11: Main programming language.
- Pandas: CSV extraction, cleaning and transformation.
- SQLite: Relational warehouse.
- Pytest: Automated testing.
- Git and GitHub: Version control and submission.

## 2. Data Cleaning Decisions

- Emails are converted to lowercase and validated.
- Phone numbers are normalized by removing formatting characters.
- Dates are standardized using a fixed reference date of 2026-11-16.
- Currency strings are converted into numeric values.
- Lead statuses are normalized to consistent casing.
- Invalid records are recorded in a rejects file with reasons.
- Duplicate leads are identified using normalized email addresses.

## 3. Lifecycle Decisions

- High-severity unresolved tickets receive the highest routing precedence.
- Contracts ending within 90 days are assigned to Renewals.
- Customers with recent orders are assigned to Customer Success.
- Existing customers are assigned to Account Management.
- Enterprise accounts are identified using a 500-employee threshold.
- Lead scores are capped at 100.
- SQL threshold is 60 and MQL threshold is 30.

## 4. Pipeline Decisions

- A fixed business date ensures reproducible results.
- SQLite tables are replaced during full pipeline runs to avoid accumulating duplicate rows.
- Separate CSV files are generated for each responsible team.
- Pipeline counts and execution details are logged.
- The warehouse stores cleaned leads, child records and rejected records.

## 5. Known Limitations

- Incremental loading is not implemented.
- Duplicate matching currently relies on email.
- Production-grade monitoring and alerting are not implemented.
- Historical lifecycle snapshots are not implemented.
- Additional validation and reconciliation of child records are required.

## 6. Future Improvements

- Implement incremental loading using updated timestamps.
- Move lifecycle rules and score weights into configuration tables.
- Add historical lifecycle snapshots.
- Introduce automated data-quality monitoring.
- Add production scheduling and failure notifications.
- Improve duplicate matching using email, phone and company information.

## 7. Rule Changes Without Rewriting History

Lifecycle rules should be version-controlled.

Each pipeline execution should record the rule version and business reference date. A new SQL threshold or routing rule should create a new version.

Historical results should remain available for auditing, while new executions use the updated rules.
