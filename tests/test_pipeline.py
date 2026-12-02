import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import etl
import hubspot_sync

dq, seg = etl.run()


def test_cleaning_counts():
    assert dq["crm_missing_email"] == 6
    assert dq["crm_duplicate_contacts"] == 25
    assert dq["usage_duplicate_events"] == 30


def test_one_row_per_customer():
    assert dq["customer_360_rows"] == dq["rows_out"]["stg_contacts"] == 400


def test_every_customer_has_one_segment():
    assert seg["customers"].sum() == 400


def test_triggers():
    assert dq["trigger_renewal_60d"] == 9
    assert dq["trigger_reactivation_30d"] == 27


def test_hubspot_batches():
    b = hubspot_sync.build_batches(etl.OUT / "hubspot_import_all.csv")
    assert sum(map(len, b)) == 400 and all(len(x) <= 100 for x in b)
    assert b[0][0]["idProperty"] == "email"
