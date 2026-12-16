import os
import sqlite3
import logging
import pandas as pd

from cleaning import clean_leads, clean_email, parse_date, clean_amount
from routing import classify_lead, calculate_lead_score

TODAY = pd.Timestamp("2026-11-16")
RAW = "data/raw"
OUTPUT = "output"
DB = "output/crm_warehouse.db"

os.makedirs(OUTPUT, exist_ok=True)

logging.basicConfig(
    filename="output/pipeline.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    force=True,
)


def read_csv(name):
    return pd.read_csv(os.path.join(RAW, name), dtype=str, keep_default_na=True)


def log_count(name, df):
    logging.info("%s: %s rows", name, len(df))
    print(f"{name}: {len(df)} rows")


def main():

    print("\n===== CRM LIFECYCLE ETL STARTED =====")

    # 1. Extract
    raw = {
        "leads": read_csv("leads.csv"),
        "activities": read_csv("activities.csv"),
        "opportunities": read_csv("opportunities.csv"),
        "orders": read_csv("orders.csv"),
        "tickets": read_csv("tickets.csv"),
    }

    for name, df in raw.items():
        log_count("Extracted " + name, df)

    # 2. Clean leads and build duplicate mapping
    original_leads = raw["leads"].copy()

    cleaned_leads, lead_rejects = clean_leads(original_leads)

    email_to_canonical = dict(zip(cleaned_leads["email"], cleaned_leads["lead_id"]))

    lead_mapping = {}

    for _, row in original_leads.iterrows():
        email = clean_email(row.get("email"))

        if email in email_to_canonical:
            lead_mapping[str(row["lead_id"])] = email_to_canonical[email]

    # 3. Prepare child records
    rejects = lead_rejects.to_dict("records")
    cleaned_children = {}

    date_columns = {
        "activities": ["activity_date"],
        "opportunities": ["close_date"],
        "orders": ["order_date", "contract_end_date"],
        "tickets": ["opened_date"],
    }

    id_columns = {
        "activities": "activity_id",
        "opportunities": "opp_id",
        "orders": "order_id",
        "tickets": "ticket_id",
    }

    for name in date_columns:

        df = raw[name].copy()
        df["original_lead_id"] = df["lead_id"]

        df["lead_id"] = df["lead_id"].astype(str).map(lead_mapping)

        for col in date_columns[name]:
            df[col] = df[col].apply(parse_date)

        for _, row in df.iterrows():
            reason = None

            if not row["lead_id"]:
                reason = "Orphan record: no valid parent lead"
            elif any(pd.isna(row[c]) or row[c] is None for c in date_columns[name]):
                reason = "Missing or invalid date"
            elif name == "activities" and row["activity_date"] > TODAY.date():
                reason = "Future activity date"
            elif name == "tickets" and row["opened_date"] > TODAY.date():
                reason = "Future ticket date"

            if reason:
                rejects.append(
                    {
                        "record_type": name,
                        "record_id": row[id_columns[name]],
                        "reason": reason,
                    }
                )

        valid = df[df["lead_id"].notna()].copy()

        for col in date_columns[name]:
            valid = valid[valid[col].notna()]

        if name == "activities":
            valid = valid[valid["activity_date"] <= TODAY.date()]

        if name == "tickets":
            valid = valid[valid["opened_date"] <= TODAY.date()]

        valid = valid.drop_duplicates(subset=[id_columns[name]], keep="first")

        if name == "opportunities":
            valid["amount"] = valid["amount"].apply(clean_amount)
            valid = valid[valid["amount"].notna()]

            for col in ["stage"]:
                valid[col] = valid[col].str.strip().str.title()

        if name == "orders":
            valid["amount"] = valid["amount"].apply(clean_amount)
            valid = valid[valid["amount"].notna()]

        if name == "tickets":
            valid["status"] = valid["status"].str.strip().str.title()
            valid["severity"] = valid["severity"].str.strip().str.title()

        cleaned_children[name] = valid

        log_count("Cleaned " + name, valid)

    # 4. Calculate lead score and route
    activities = cleaned_children["activities"]
    opportunities = cleaned_children["opportunities"]
    orders = cleaned_children["orders"]
    tickets = cleaned_children["tickets"]

    routed = []

    for _, lead in cleaned_leads.iterrows():

        lead_activities = activities[activities["lead_id"] == lead["lead_id"]]

        score = calculate_lead_score(lead_activities)

        result = classify_lead(lead, opportunities, orders, tickets, score)

        routed.append({**lead.to_dict(), "lead_score": score, **result})

    routed_leads = pd.DataFrame(routed)

    log_count("Routed leads", routed_leads)

    # 5. Save work queues
    for team, queue in routed_leads.groupby("team"):

        filename = team.lower().replace(" ", "_") + "_queue.csv"

        queue.to_csv(os.path.join(OUTPUT, filename), index=False)

        print("Created queue:", filename)

    # 6. Save rejects
    rejects_df = pd.DataFrame(rejects, columns=["record_type", "record_id", "reason"])

    rejects_df.to_csv(os.path.join(OUTPUT, "rejects.csv"), index=False)

    # 7. Load into SQLite
    with sqlite3.connect(DB) as conn:

        routed_leads.to_sql("leads", conn, if_exists="replace", index=False)

        for name, df in cleaned_children.items():
            df.drop(columns=["original_lead_id"], errors="ignore").to_sql(
                name, conn, if_exists="replace", index=False
            )

        rejects_df.to_sql("rejects", conn, if_exists="replace", index=False)

    # 8. Summary
    print("\n===== PIPELINE SUMMARY =====")
    print("Clean leads:", len(cleaned_leads))
    print("Routed leads:", len(routed_leads))
    print("Rejected records:", len(rejects_df))
    print("Teams:", routed_leads["team"].nunique())
    print("SQLite database:", DB)
    print("\n===== PIPELINE COMPLETED =====")


if __name__ == "__main__":
    main()
