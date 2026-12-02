"""Customer 360 pipeline.

Extract (3 CSV exports) -> Transform (clean, standardise, deduplicate) -> Load (SQLite)
-> Model (customer_360, segments, triggers) -> Data quality report -> HubSpot import files.

Run:  python src/etl.py
"""
import json
import pathlib
import sqlite3

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "output"
DB = OUT / "customer360.db"
COUNTRY_MAP = {"austria": "AT", "österreich": "AT", "at": "AT", "germany": "DE", "deutschland": "DE",
               "de": "DE", "switzerland": "CH", "schweiz": "CH", "ch": "CH"}


def _norm(s: pd.Series) -> pd.Series:
    return s.str.strip().str.lower()


def extract():
    read = lambda f: pd.read_csv(RAW / f, dtype=str, keep_default_na=False)
    return read("crm_contacts.csv"), read("contracts.csv"), read("product_usage.csv")


def transform(crm, con, use):
    dq = {"rows_in": {"crm_contacts": len(crm), "contracts": len(con), "product_usage": len(use)}}

    # CRM contacts: e-mail as the key, drop missing, keep the oldest record per e-mail
    crm = crm.copy()
    crm["email"] = _norm(crm["email"])
    dq["crm_missing_email"] = int((crm["email"] == "").sum())
    crm = crm[crm["email"] != ""]
    crm["createdate"] = pd.to_datetime(crm["createdate"])
    dq["crm_duplicate_contacts"] = int(crm.duplicated("email").sum())
    crm = crm.sort_values("createdate").drop_duplicates("email", keep="first")
    crm["country"] = crm["country"].map(lambda c: COUNTRY_MAP.get(c.strip().lower(), c.strip().upper() or None))
    crm["newsletter_optin"] = crm["newsletter_optin"].str.strip().str.lower().isin(["true", "yes", "1"])

    # Contracts: e-mail, decimal comma, mixed date formats
    con = con.copy()
    con["customer_email"] = _norm(con["customer_email"])
    con["mrr_eur"] = con["mrr_eur"].str.replace(",", ".").astype(float)
    con["start_date"] = pd.to_datetime(con["start_date"], format="mixed", dayfirst=True)
    con["end_date"] = pd.to_datetime(con["end_date"], format="%Y-%m-%d")

    # Product usage: e-mail, exact duplicate events
    use = use.copy()
    use["user_email"] = _norm(use["user_email"])
    dq["usage_duplicate_events"] = int(use.duplicated("event_id").sum())
    use = use.drop_duplicates("event_id")
    use["event_date"] = pd.to_datetime(use["event_date"])
    use["session_minutes"] = use["session_minutes"].astype(int)

    dq["rows_out"] = {"stg_contacts": len(crm), "stg_contracts": len(con), "stg_usage": len(use)}
    return crm, con, use, dq


def load_and_model(crm, con, use, dq):
    OUT.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as db:
        crm.to_sql("stg_contacts", db, if_exists="replace", index=False)
        con.to_sql("stg_contracts", db, if_exists="replace", index=False)
        use.to_sql("stg_usage", db, if_exists="replace", index=False)
        db.executescript((ROOT / "sql" / "models.sql").read_text(encoding="utf-8"))
        q = lambda sql: db.execute(sql).fetchone()[0]
        dq["customer_360_rows"] = q("SELECT COUNT(*) FROM customer_360")
        dq["contracts_without_crm_contact"] = q(
            "SELECT COUNT(*) FROM stg_contracts c LEFT JOIN stg_contacts p ON p.email = c.customer_email "
            "WHERE p.email IS NULL")
        dq["trigger_renewal_60d"] = q("SELECT COUNT(*) FROM trigger_renewal_60d")
        dq["trigger_reactivation_30d"] = q("SELECT COUNT(*) FROM trigger_inactive_30d")
        dq["mrr_at_risk_eur"] = q("SELECT ROUND(SUM(mrr_eur), 0) FROM customer_360 WHERE segment = 'At risk (inactive)'")
        c360 = pd.read_sql("SELECT * FROM customer_360", db)
        seg = pd.read_sql("SELECT * FROM kpi_segments", db)
        renewal = pd.read_sql("SELECT * FROM trigger_renewal_60d", db)
        reactivation = pd.read_sql("SELECT * FROM trigger_inactive_30d", db)
    return c360, seg, renewal, reactivation, dq


def export_hubspot(c360, renewal, reactivation):
    """CSV files in HubSpot import format (column names = HubSpot internal property names)."""
    hs = c360.rename(columns={"plan": "c360_plan", "mrr_eur": "c360_mrr", "contract_end": "c360_contract_end",
                              "segment": "c360_segment", "newsletter_optin": "c360_marketing_optin",
                              "days_since_active": "c360_days_since_active"})
    cols = ["email", "firstname", "lastname", "company", "country", "lifecyclestage", "c360_plan", "c360_mrr",
            "c360_contract_end", "c360_segment", "c360_marketing_optin", "c360_days_since_active"]
    hs[cols].to_csv(OUT / "hubspot_import_all.csv", index=False)
    renewal.to_csv(OUT / "trigger_renewal_60d.csv", index=False)
    reactivation.to_csv(OUT / "trigger_reactivation_30d.csv", index=False)


def run():
    crm, con, use, dq = transform(*extract())
    c360, seg, renewal, reactivation, dq = load_and_model(crm, con, use, dq)
    export_hubspot(c360, renewal, reactivation)
    (OUT / "dq_report.json").write_text(json.dumps(dq, indent=2, ensure_ascii=False), encoding="utf-8")
    seg.to_csv(OUT / "kpi_segments.csv", index=False)
    return dq, seg


if __name__ == "__main__":
    dq, seg = run()
    print(json.dumps(dq, indent=2, ensure_ascii=False))
    print(seg.to_string(index=False))
