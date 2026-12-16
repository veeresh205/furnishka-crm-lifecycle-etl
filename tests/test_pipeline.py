import pandas as pd

from src.cleaning import clean_email, clean_phone, parse_date, clean_amount

from src.routing import calculate_lead_score, classify_lead


def test_email_cleaning():
    assert clean_email(" TEST@Example.com ") == "test@example.com"
    assert clean_email("invalid-email") is None


def test_phone_cleaning():
    assert clean_phone("+91 9877834855") == "919877834855"
    assert clean_phone("123") is None


def test_date_cleaning():
    assert str(parse_date("16/11/2026")) == "2026-11-16"
    assert parse_date("invalid-date") is None


def test_amount_cleaning():
    assert clean_amount("12,500") == 12500.0
    assert clean_amount("$5,000") == 5000.0
    assert clean_amount("-500") is None


def test_lead_score():
    activities = pd.DataFrame(
        [
            {"activity_type": "meeting", "activity_date": "2026-11-10"},
            {"activity_type": "demo_request", "activity_date": "2026-11-12"},
        ]
    )

    assert calculate_lead_score(activities) == 35


def test_sql_routing():
    lead = {"lead_id": "L001", "lead_status": "New", "company_size": 100}

    opportunities = pd.DataFrame(columns=["lead_id", "stage"])

    orders = pd.DataFrame(columns=["lead_id", "contract_end_date", "order_date"])

    tickets = pd.DataFrame(columns=["lead_id", "status", "severity"])

    result = classify_lead(lead, opportunities, orders, tickets, 65)

    assert result["lifecycle_stage"] == "SQL"
    assert result["team"] == "Inside Sales"
    assert result["priority"] == "P1"


def test_service_routing_precedence():
    lead = {"lead_id": "L002", "lead_status": "New", "company_size": 100}

    opportunities = pd.DataFrame(columns=["lead_id", "stage"])
    orders = pd.DataFrame(columns=["lead_id", "contract_end_date", "order_date"])

    tickets = pd.DataFrame([{"lead_id": "L002", "status": "Open", "severity": "High"}])

    result = classify_lead(lead, opportunities, orders, tickets, 80)

    assert result["team"] == "Service"
    assert result["priority"] == "P1"


def test_every_routed_lead_has_one_team_and_stage():
    # Validate the generated warehouse output.
    import sqlite3

    conn = sqlite3.connect("output/crm_warehouse.db")

    df = pd.read_sql_query("SELECT lead_id, lifecycle_stage, team FROM leads", conn)

    conn.close()

    assert df["lead_id"].is_unique
    assert df["team"].notna().all()
    assert df["lifecycle_stage"].notna().all()
