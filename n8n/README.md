# n8n – weekly refresh & HubSpot sync

`weekly_customer360.json` → n8n → *Workflows → Import from file*.

| Step | Node | What it does |
|---|---|---|
| 1 | Schedule trigger | every Monday 07:00 |
| 2 | Execute Command | runs `python src/etl.py` (clean → model → export) |
| 3–4 | Read file + Extract from file | reads `output/hubspot_import_all.csv` |
| 5 | Loop over items (100) | HubSpot batch limit = 100 records |
| 6 | HTTP Request | `POST /crm/v3/objects/contacts/batch/upsert`, upsert by e-mail |
| 7–9 | Read + parse `dq_report.json`, Send e-mail | weekly summary: customers, triggers, MRR at risk, duplicates |

**Setup:** credential *HubSpot App Token* (private app, scope `crm.objects.contacts.write`); adjust the folder path `/data/customer-360` and the e-mail address. Self-hosted n8n is needed for the *Execute Command* node.

**Error handling:** the HTTP node stops the run on an API error, so the e-mail is only sent after a successful sync; n8n's error workflow can send an alert.
