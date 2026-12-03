# Customer 360 & Marketing Automation – HubSpot

[![tests](https://github.com/Moltazim-Data/customer-360-marketing-automation/actions/workflows/tests.yml/badge.svg)](https://github.com/Moltazim-Data/customer-360-marketing-automation/actions/workflows/tests.yml) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

> Practice project for a SaaS company in the DACH market: customer data from **three systems** (CRM, billing, product usage) is cleaned and merged into **one customer view**, segmented in SQL and synced to **HubSpot** to trigger automated renewal and re-activation journeys – refreshed weekly with **n8n**.

All data is fictional sample data (reference date 2026-11-20).

## Problem
Marketing wants personalised, automated campaigns, but the three systems don't agree: duplicate contacts, inconsistent e-mails, countries written three ways, decimal commas, mixed date formats and duplicate product events.

## Result
| KPI | Value |
|---|---|
| CRM rows → unique customers | **431 → 400** (6 without e-mail, 25 duplicates removed) |
| Duplicate product events removed | 30 |
| Contracts without a CRM contact | 0 |
| Active MRR | €20,303 |
| **MRR at risk** (active, inactive 30+ days) | **€3,418 (16.8 %)** |
| Renewal trigger (contract ends ≤ 60 days, opt-in) | **9 contacts** |
| Re-activation trigger (inactive 30+ days, opt-in) | **27 contacts** |

![Segments](reports/figures/segments.png)
![Data quality](reports/figures/data_quality.png)

## Architecture
```
crm_contacts.csv ─┐
contracts.csv ────┼─► src/etl.py ─► SQLite (stg_*) ─► sql/models.sql ─► customer_360 + segments + triggers
product_usage.csv ┘   clean · dedupe                    CTE · window function · CASE
                                                              │
                     output/hubspot_import_all.csv ◄──────────┘
                              │
                 src/hubspot_sync.py / n8n (weekly) ─► HubSpot properties ─► active lists ─► workflows
                                                                      └─► Power BI report
```

## Segments
| Segment | Rule | Customers | MRR |
|---|---|---|---|
| VIP | active Enterprise contract | 21 | €10,429 |
| Active customer | active contract, used the product in the last 30 days | 70 | €6,456 |
| At risk (inactive) | active contract, no activity for 30+ days | 42 | €3,418 |
| Churned – win back | contract expired or cancelled | 66 | (former €9,181) |
| Hot lead | MQL or opportunity, no contract | 53 | – |
| Nurture lead | other leads | 148 | – |

## Contents
| Folder | Content |
|---|---|
| `data/raw/` | the three raw exports (with their quality problems) |
| `src/etl.py` | extract → clean/standardise → dedupe → load to SQLite → model → data quality report → HubSpot files |
| `sql/models.sql` | `customer_360` view (CTE + `ROW_NUMBER()` + LEFT JOINs), segments, trigger views, KPI view |
| `sql/analysis.sql` | analysis queries (MRR per plan, active but unused, MRR at risk, orphan contracts) |
| `src/hubspot_sync.py` | batch upsert to the HubSpot CRM API by e-mail (dry run by default) |
| `hubspot/HUBSPOT_SETUP.md` | custom properties, import mapping, active lists, renewal + re-activation workflows, GDPR rules |
| `n8n/` | importable n8n workflow: weekly ETL → HubSpot sync → e-mail summary |
| `powerbi/POWERBI.md` | DAX measures and page layout |
| `output/` | generated files: `hubspot_import_all.csv`, trigger lists, `dq_report.json`, `kpi_segments.csv` |
| `tests/` | pytest checks for cleaning counts, one row per customer, triggers, API batches |

## Quick start
```bash
pip install -r requirements.txt
python src/etl.py            # pipeline + outputs
python src/charts.py         # README charts
python src/hubspot_sync.py   # dry run of the HubSpot sync
pytest -q
```

## Key decisions
- **E-mail as the customer key** (lower-case, trimmed); for duplicates the **oldest** CRM record is kept as the original contact.
- **Upsert by e-mail** in HubSpot → re-running the sync updates contacts instead of creating duplicates.
- **Opt-in in every marketing trigger** (GDPR); customers without opt-in are handled by the account manager.
- **Data quality report on every run**, so problems in the source systems become visible instead of silently fixed.

**Tech:** Python (pandas) · SQL (SQLite, CTEs, window functions) · HubSpot CRM API · n8n · Power BI (DAX) · pytest

## License
MIT – see [LICENSE](LICENSE). Sample data only.

---

### 🇩🇪 Kurzfassung
Übungsprojekt: Kundendaten aus CRM, Abrechnung und Produktnutzung werden bereinigt (431 → 400 Kund:innen), in einer zentralen Kundensicht (Customer 360) zusammengeführt, per SQL segmentiert und als HubSpot-Eigenschaften synchronisiert. Daraus entstehen automatische Kampagnen: Verlängerung (9 Kontakte) und Reaktivierung (27 Kontakte); wöchentliche Aktualisierung mit n8n, Reporting in Power BI. Fiktive Musterdaten.

**Author:** Abdelhamid Moltazim · Vienna
