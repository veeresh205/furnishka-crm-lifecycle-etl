from datetime import timedelta
import pandas as pd

TODAY = pd.Timestamp("2026-11-16")

# Activity weights used to calculate lead score
ACTIVITY_WEIGHTS = {
    "web_visit": 2,
    "email_open": 3,
    "form_submit": 10,
    "call": 8,
    "meeting": 15,
    "demo_request": 20,
}


def calculate_lead_score(activities):
    """Calculate lead score from valid activities."""

    score = 0

    for _, activity in activities.iterrows():
        activity_type = str(activity.get("activity_type", "")).strip().lower()

        raw_date = activity.get("activity_date")

        # Correctly handle ISO dates and other date formats
        if isinstance(raw_date, str):
            raw_date = raw_date.strip()

            if len(raw_date) >= 10 and raw_date[4:5] == "-":
                activity_date = pd.to_datetime(
                    raw_date, format="mixed", errors="coerce"
                )
            else:
                activity_date = pd.to_datetime(raw_date, errors="coerce", dayfirst=True)
        else:
            activity_date = pd.to_datetime(raw_date, errors="coerce")

        # Ignore invalid and future activities
        if pd.isna(activity_date) or activity_date.normalize() > TODAY:
            continue

        score += ACTIVITY_WEIGHTS.get(activity_type, 0)

    return min(score, 100)


def classify_lead(lead, opportunities, orders, tickets, lead_score=0):
    """Assign exactly one lifecycle stage and team."""

    lead_id = lead["lead_id"]

    lead_opps = opportunities[opportunities["lead_id"] == lead_id]

    lead_orders = orders[orders["lead_id"] == lead_id]

    lead_tickets = tickets[tickets["lead_id"] == lead_id]

    # Rule 1: High severity unresolved support tickets
    active_tickets = lead_tickets[
        lead_tickets["status"].str.lower().isin(["open", "pending", "escalated"])
    ]

    high_tickets = active_tickets[active_tickets["severity"].str.lower() == "high"]

    if not high_tickets.empty:
        return {
            "lifecycle_stage": "Service",
            "team": "Service",
            "priority": "P1",
            "reason": "High-severity unresolved support ticket",
        }

    # Rule 2: Customers with an upcoming renewal
    if not lead_orders.empty:

        end_dates = pd.to_datetime(
            lead_orders["contract_end_date"], errors="coerce", dayfirst=True
        )

        upcoming = end_dates[
            (end_dates >= TODAY) & (end_dates <= TODAY + timedelta(days=90))
        ]

        if not upcoming.empty:
            return {
                "lifecycle_stage": "Renewal",
                "team": "Renewals",
                "priority": "P1",
                "reason": "Contract ending within 90 days",
            }

        # Rule 3: New customers need onboarding
        order_dates = pd.to_datetime(
            lead_orders["order_date"], errors="coerce", dayfirst=True
        )

        recent = order_dates[
            (order_dates <= TODAY) & (order_dates >= TODAY - timedelta(days=30))
        ]

        if not recent.empty:
            return {
                "lifecycle_stage": "Customer Onboarding",
                "team": "Customer Success",
                "priority": "P1",
                "reason": "Recently purchased customer",
            }

        return {
            "lifecycle_stage": "Active Customer",
            "team": "Account Management",
            "priority": "P2",
            "reason": "Existing customer with an order",
        }

    # Rule 4: Open sales opportunities
    open_opps = lead_opps[
        lead_opps["stage"]
        .str.lower()
        .isin(["qualification", "proposal", "negotiation"])
    ]

    if not open_opps.empty:

        company_size = pd.to_numeric(lead.get("company_size", 0), errors="coerce")

        enterprise = pd.notna(company_size) and company_size >= 500

        if enterprise:
            return {
                "lifecycle_stage": "Opportunity",
                "team": "Enterprise Sales",
                "priority": "P1",
                "reason": "Open opportunity from enterprise account",
            }

        return {
            "lifecycle_stage": "Opportunity",
            "team": "Inside Sales",
            "priority": "P1",
            "reason": "Lead has an open sales opportunity",
        }

    # Rule 5: Lost leads
    status = str(lead.get("lead_status", "")).strip().lower()

    if status == "lost":
        return {
            "lifecycle_stage": "Lost",
            "team": "Win-back",
            "priority": "P2",
            "reason": "Previously lost lead eligible for win-back",
        }

    # Rule 6: Qualified sales leads
    if lead_score >= 60 or status == "qualified":
        return {
            "lifecycle_stage": "SQL",
            "team": "Inside Sales",
            "priority": "P1",
            "reason": f"Sales-qualified lead; score {lead_score}",
        }

    # Rule 7: Marketing-qualified leads
    if lead_score >= 30:
        return {
            "lifecycle_stage": "MQL",
            "team": "Inside Sales",
            "priority": "P2",
            "reason": f"Marketing-qualified lead; score {lead_score}",
        }

    # Rule 8: Disqualified leads
    if status == "disqualified":
        return {
            "lifecycle_stage": "Disqualified",
            "team": "Reactivation",
            "priority": "P3",
            "reason": "Lead previously marked disqualified",
        }

    # Rule 9: Remaining leads
    if lead_score == 0:
        return {
            "lifecycle_stage": "Dormant",
            "team": "Reactivation",
            "priority": "P3",
            "reason": "No valid recorded engagement",
        }

    return {
        "lifecycle_stage": "Nurture",
        "team": "Marketing Nurture",
        "priority": "P3",
        "reason": f"Lead needs further nurturing; score {lead_score}",
    }
