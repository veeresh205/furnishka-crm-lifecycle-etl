# Furnishka CRM Lifecycle ETL

A Python-based ETL pipeline that cleans CRM data, calculates lead engagement scores, classifies customer lifecycle stages and routes leads to the appropriate teams.

## 1. Technology Stack

- Python 3.11
- Pandas
- SQLite
- Pytest

## 2. Project Structure

```text
crm-lifecycle-etl/
├── data/
│   └── raw/
│       ├── leads.csv
│       ├── activities.csv
│       ├── opportunities.csv
│       ├── orders.csv
│       └── tickets.csv
├── src/
│   ├── cleaning.py
│   ├── routing.py
│   └── pipeline.py
├── tests/
│   └── test_pipeline.py
├── docs/
│   ├── lifecycle_design.md
│   └── decisions.md
├── sql/
│   └── analytics.sql
├── output/
├── README.md
└── requirements.txt
```

## 3. Installation

Install Python 3.9 or newer.

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 4. Run the ETL Pipeline

Execute:

```bash
python src/pipeline.py
```

The pipeline extracts the five CSV files, cleans CRM records, calculates lead scores, classifies lifecycle stages and routes leads to teams.

The business reference date is 2026-11-16.

## 5. Generated Outputs

The pipeline generates:

- SQLite database: `output/crm_warehouse.db`
- Team-specific CSV work queues.
- Rejected records: `output/rejects.csv`
- Execution logs: `output/pipeline.log`

## 6. Lifecycle Classification

The pipeline supports:

- Service
- Renewal
- Customer Onboarding
- Active Customer
- Opportunity
- SQL
- MQL
- Lost
- Disqualified
- Dormant
- Nurture

Nine teams receive their respective work queues.

## 7. Lead Scoring

| Activity     | Points |
| ------------ | -----: |
| Web Visit    |      2 |
| Email Open   |      3 |
| Form Submit  |     10 |
| Call         |      8 |
| Meeting      |     15 |
| Demo Request |     20 |

SQL threshold: 60.

MQL threshold: 30.

Maximum score: 100.

## 8. Run Automated Tests

```bash
python -m pytest tests/ -v
```

## 9. Analytics

Five SQL queries are available in:

`sql/analytics.sql`

They cover lifecycle distribution, team workload, renewal value, lead-source conversion and high-severity support tickets.

## 10. Documentation

- `docs/lifecycle_design.md`: Lifecycle stages and team ownership.
- `docs/decisions.md`: Technical assumptions, trade-offs and future improvements.

## 11. Future Improvements

- Incremental data loading.
- Historical lifecycle snapshots.
- Configurable routing rules.
- Advanced duplicate detection.
- Production monitoring and alerting.

## 12. Data Handling

The supplied CRM dataset is synthetic and intended only for this assignment. The solution should be maintained in a private repository.
