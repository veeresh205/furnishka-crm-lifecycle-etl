import re
import pandas as pd
from datetime import datetime

TODAY = datetime(2026, 11, 16).date()


def clean_text(value):
    if pd.isna(value):
        return None
    value = str(value).strip()
    return value if value else None


def clean_email(value):
    value = clean_text(value)
    if not value:
        return None

    value = value.lower()

    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

    return value if re.match(pattern, value) else None


def clean_phone(value):
    value = clean_text(value)
    if not value:
        return None

    digits = re.sub(r"\D", "", value)

    if len(digits) < 7 or len(digits) > 15:
        return None

    return digits


def parse_date(value):
    value = clean_text(value)

    if not value:
        return None

    formats = ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%b-%Y", "%d-%B-%Y"]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    return None


def clean_amount(value):
    value = clean_text(value)

    if not value:
        return None

    try:
        amount = float(re.sub(r"[$,\s]", "", value))
        if amount < 0:
            return None
        return amount
    except ValueError:
        return None


def clean_country(value):
    value = clean_text(value)

    if not value:
        return None

    aliases = {
        "usa": "United States",
        "us": "United States",
        "u.s.a": "United States",
        "uk": "United Kingdom",
        "gb": "United Kingdom",
        "in": "India",
        "de": "Germany",
    }

    key = value.lower()

    return aliases.get(key, value.title())


def clean_leads(df):
    df = df.copy()
    rejects = []

    df["email"] = df["email"].apply(clean_email)
    df["phone"] = df["phone"].apply(clean_phone)
    df["country"] = df["country"].apply(clean_country)
    df["created_date"] = df["created_date"].apply(parse_date)

    for col in ["first_name", "last_name", "company", "industry"]:
        df[col] = df[col].apply(clean_text)

    df["lead_status"] = df["lead_status"].fillna("").str.strip().str.lower()

    valid_statuses = {
        "new",
        "working",
        "qualified",
        "converted",
        "lost",
        "disqualified",
    }

    df["lead_status"] = df["lead_status"].str.title()

    df["company_size"] = pd.to_numeric(df["company_size"], errors="coerce")

    for index, row in df.iterrows():
        reason = None

        if not clean_text(row["lead_id"]):
            reason = "Missing lead ID"
        elif not row["email"]:
            reason = "Missing or invalid email"
        elif not row["created_date"]:
            reason = "Missing or invalid created date"
        elif row["created_date"] > TODAY:
            reason = "Lead creation date is in the future"
        elif row["lead_status"].lower() not in valid_statuses:
            reason = "Invalid lead status"

        if reason:
            rejects.append(
                {"record_type": "lead", "record_id": row["lead_id"], "reason": reason}
            )

    rejected_ids = {str(item["record_id"]) for item in rejects}

    valid = df[~df["lead_id"].astype(str).isin(rejected_ids)].copy()

    # Keep the earliest lead record for each email.
    valid = valid.sort_values("created_date")

    duplicate_mask = valid.duplicated(subset=["email"], keep="first")

    for _, row in valid[duplicate_mask].iterrows():
        rejects.append(
            {
                "record_type": "lead",
                "record_id": row["lead_id"],
                "reason": "Duplicate email; merged with earliest lead",
            }
        )

    valid = valid.drop_duplicates(subset=["email"], keep="first")

    return valid, pd.DataFrame(rejects)
