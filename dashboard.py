import sqlite3
import subprocess
import sys
import threading
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
PIPELINE_FILE = BASE_DIR / "src" / "pipeline.py"
DATABASE_FILE = BASE_DIR / "output" / "crm_warehouse.db"
FRONTEND_FILE = BASE_DIR / "frontend" / "index.html"

app = FastAPI(
    title="Furnishka CRM Lifecycle Dashboard",
    version="1.0.0",
    description="Interactive CRM ETL, lead scoring and lifecycle routing dashboard.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline_lock = threading.Lock()

last_pipeline_result = {
    "status": "not_run",
    "message": "Run the ETL pipeline to generate dashboard results.",
}


# --------------------------------------------------
# DATABASE HELPERS
# --------------------------------------------------


def get_connection():
    if not DATABASE_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="CRM database not found. Run the ETL pipeline first.",
        )

    return sqlite3.connect(DATABASE_FILE, timeout=30)


def get_table_names():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            """).fetchall()

    return [row[0] for row in rows]


def read_table(table_name):
    allowed_tables = get_table_names()

    if table_name not in allowed_tables:
        raise HTTPException(
            status_code=404,
            detail=f"Table '{table_name}' not found. Run the ETL pipeline first.",
        )

    with get_connection() as conn:
        df = pd.read_sql_query(
            f'SELECT * FROM "{table_name}"',
            conn,
        )

    df = df.astype(object).where(pd.notna(df), None)

    return df


# --------------------------------------------------
# FRONTEND
# --------------------------------------------------


@app.get("/", include_in_schema=False)
def home():
    if not FRONTEND_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Frontend file not found. Create frontend/index.html first.",
        )

    return FileResponse(FRONTEND_FILE)


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "service": "Furnishka CRM Lifecycle Dashboard",
        "database_exists": DATABASE_FILE.exists(),
        "frontend_exists": FRONTEND_FILE.exists(),
    }


# --------------------------------------------------
# RUN ETL PIPELINE
# --------------------------------------------------


@app.post("/api/run-etl")
def run_etl():

    global last_pipeline_result

    if not PIPELINE_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="src/pipeline.py was not found.",
        )

    if not pipeline_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="The ETL pipeline is already running.",
        )

    try:
        result = subprocess.run(
            [sys.executable, str(PIPELINE_FILE)],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=180,
        )

        if result.returncode != 0:
            last_pipeline_result = {
                "status": "failed",
                "message": "ETL pipeline execution failed.",
                "error": result.stderr[-5000:],
            }

            raise HTTPException(
                status_code=500,
                detail=last_pipeline_result,
            )

        last_pipeline_result = {
            "status": "completed",
            "message": "CRM ETL pipeline completed successfully.",
            "output": result.stdout[-5000:],
        }

        return last_pipeline_result

    except subprocess.TimeoutExpired:
        last_pipeline_result = {
            "status": "failed",
            "message": "ETL pipeline exceeded the 180-second time limit.",
        }

        raise HTTPException(
            status_code=504,
            detail=last_pipeline_result["message"],
        )

    except HTTPException:
        raise

    except Exception as error:
        last_pipeline_result = {
            "status": "failed",
            "message": str(error),
        }

        raise HTTPException(
            status_code=500,
            detail=last_pipeline_result,
        )

    finally:
        pipeline_lock.release()


# --------------------------------------------------
# PIPELINE STATUS
# --------------------------------------------------


@app.get("/api/pipeline-status")
def pipeline_status():
    return last_pipeline_result


# --------------------------------------------------
# DASHBOARD OVERVIEW
# --------------------------------------------------


@app.get("/api/overview")
def dashboard_overview():

    tables = get_table_names()

    counts = {}

    for table in [
        "leads",
        "activities",
        "opportunities",
        "orders",
        "tickets",
        "rejects",
    ]:
        counts[table] = len(read_table(table)) if table in tables else 0

    team_count = 0

    if "leads" in tables:
        leads = read_table("leads")

        if "team" in leads.columns:
            team_count = leads["team"].nunique()

    return {
        "pipeline_status": last_pipeline_result["status"],
        "total_leads": counts["leads"],
        "total_activities": counts["activities"],
        "total_opportunities": counts["opportunities"],
        "total_orders": counts["orders"],
        "total_tickets": counts["tickets"],
        "rejected_records": counts["rejects"],
        "teams": team_count,
    }


# --------------------------------------------------
# LEAD RECORDS
# --------------------------------------------------


@app.get("/api/leads")
def get_leads(
    search: str = "",
    team: str = "",
    limit: int = Query(default=100, ge=1, le=1000),
):

    df = read_table("leads")

    if search:
        searchable_columns = [
            col for col in ["lead_id", "name", "email", "company"] if col in df.columns
        ]

        if searchable_columns:
            mask = pd.Series(False, index=df.index)

            for col in searchable_columns:
                mask |= (
                    df[col]
                    .astype(str)
                    .str.contains(
                        search,
                        case=False,
                        na=False,
                        regex=False,
                    )
                )

            df = df[mask]

    if team and "team" in df.columns:
        df = df[df["team"].astype(str).str.lower() == team.lower()]

    return {
        "total": len(df),
        "leads": df.head(limit).to_dict(orient="records"),
    }


# --------------------------------------------------
# TEAM QUEUES
# --------------------------------------------------


@app.get("/api/queues")
def get_queues():

    df = read_table("leads")

    if "team" not in df.columns:
        return {
            "total_teams": 0,
            "queues": [],
        }

    queues = []

    for team, group in df.groupby("team", dropna=False):

        queues.append(
            {
                "team": str(team),
                "lead_count": len(group),
                "leads": group.to_dict(orient="records"),
            }
        )

    return {
        "total_teams": len(queues),
        "queues": queues,
    }


# --------------------------------------------------
# REJECTED RECORDS
# --------------------------------------------------


@app.get("/api/rejects")
def get_rejects():

    df = read_table("rejects")

    return {
        "total_rejected": len(df),
        "records": df.to_dict(orient="records"),
    }


# --------------------------------------------------
# ANALYTICS
# --------------------------------------------------


@app.get("/api/analytics")
def get_analytics():

    df = read_table("leads")

    analytics = {}

    if "team" in df.columns:
        analytics["team_distribution"] = (
            df["team"].fillna("Unknown").value_counts().to_dict()
        )

    if "lead_score" in df.columns:
        scores = pd.to_numeric(
            df["lead_score"],
            errors="coerce",
        ).dropna()

        analytics["average_lead_score"] = (
            round(float(scores.mean()), 2) if not scores.empty else 0
        )

    if "lifecycle_stage" in df.columns:
        analytics["lifecycle_distribution"] = (
            df["lifecycle_stage"].fillna("Unknown").value_counts().to_dict()
        )

    return analytics


# --------------------------------------------------
# STARTUP INFORMATION
# --------------------------------------------------


@app.get("/api/info")
def dashboard_info():
    return {
        "application": "Furnishka CRM Lifecycle Dashboard",
        "pipeline": str(PIPELINE_FILE),
        "database": str(DATABASE_FILE),
        "frontend": str(FRONTEND_FILE),
        "endpoints": [
            "/api/health",
            "/api/run-etl",
            "/api/pipeline-status",
            "/api/overview",
            "/api/leads",
            "/api/queues",
            "/api/rejects",
            "/api/analytics",
        ],
    }
