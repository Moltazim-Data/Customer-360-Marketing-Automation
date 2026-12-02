"""Sync the Customer 360 segments to HubSpot contacts (batch upsert by e-mail).

Default is a dry run (prints what would be sent). To send for real:
    export HUBSPOT_TOKEN=<private app token with crm.objects.contacts.write>
    python src/hubspot_sync.py --send
"""
import argparse
import json
import os
import pathlib
import urllib.request

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = "https://api.hubapi.com/crm/v3/objects/contacts/batch/upsert"
PROPS = ["firstname", "lastname", "company", "c360_plan", "c360_mrr", "c360_contract_end",
         "c360_segment", "c360_marketing_optin", "c360_days_since_active"]


def build_batches(csv_path, size=100):
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    inputs = [{"idProperty": "email", "id": r["email"],
               "properties": {p: r[p] for p in PROPS if r.get(p, "") != ""}} for _, r in df.iterrows()]
    return [inputs[i:i + size] for i in range(0, len(inputs), size)]


def send(batch, token):
    req = urllib.request.Request(URL, data=json.dumps({"inputs": batch}).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=str(ROOT / "output" / "hubspot_import_all.csv"))
    ap.add_argument("--send", action="store_true", help="send to HubSpot (default: dry run)")
    a = ap.parse_args()
    batches = build_batches(a.file)
    print(f"{sum(map(len, batches))} contacts in {len(batches)} batches")
    if not a.send:
        print("Dry run – first record:", json.dumps(batches[0][0], ensure_ascii=False, indent=2))
    else:
        token = os.environ["HUBSPOT_TOKEN"]
        for i, b in enumerate(batches, 1):
            print(f"batch {i}: HTTP {send(b, token)}")
