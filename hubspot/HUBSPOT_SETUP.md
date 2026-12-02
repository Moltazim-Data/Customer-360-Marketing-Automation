# HubSpot setup

## 1. Custom contact properties (Settings → Properties → Contact)
| Label | Internal name | Type |
|---|---|---|
| C360 Plan | `c360_plan` | Dropdown: Starter, Professional, Enterprise |
| C360 MRR | `c360_mrr` | Number (currency) |
| C360 Contract end | `c360_contract_end` | Date |
| C360 Segment | `c360_segment` | Dropdown: VIP, Active customer, At risk (inactive), Churned – win back, Hot lead, Nurture lead |
| C360 Marketing opt-in | `c360_marketing_optin` | Single checkbox |
| C360 Days since active | `c360_days_since_active` | Number |

## 2. Import
Contacts → Import → file `output/hubspot_import_all.csv` → object *Contacts* → match by **e-mail** (updates existing contacts, no duplicates). Columns map 1:1 to the internal names above.

## 3. Active lists (segments)
| List | Filter |
|---|---|
| Renewal 60d | `C360 Contract end` is within the next 60 days **AND** `C360 Segment` is not *Churned – win back* **AND** `C360 Marketing opt-in` = true |
| Re-activation | `C360 Segment` = *At risk (inactive)* **AND** `C360 Marketing opt-in` = true |
| VIP | `C360 Segment` = *VIP* (for sales / account management, not for mass mailing) |

Active lists update automatically every time the weekly sync changes the properties.

## 4. Workflow "Renewal journey"
| Step | Action |
|---|---|
| Enrollment | contact joins list *Renewal 60d* (re-enrollment off) |
| Day 0 | E-mail 1 – "Your contract renews soon": what the customer achieved, renewal options |
| Delay 7 days | |
| Day 7 | E-mail 2 – feature tips based on the plan (Starter → upgrade benefits) |
| Delay 7 days | |
| Day 14 | If no reply / no meeting booked → **task for the account manager** + E-mail 3 with a booking link |
| Goal | contract renewed (`C360 Contract end` moves into the future) → contact leaves the workflow |

## 5. Workflow "Re-activation"
Enrollment: list *Re-activation* → E-mail with 3 quick wins + webinar invite → after 10 days still inactive → task for customer success.

## GDPR
Marketing e-mails only to contacts with opt-in; VIP and at-risk customers without opt-in are handled by personal contact (account manager), not by automated campaigns.
