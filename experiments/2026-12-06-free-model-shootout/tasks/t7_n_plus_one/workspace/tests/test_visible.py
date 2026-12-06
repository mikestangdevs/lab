import json

from report import build_report


def test_one_order(tmp_path):
    (tmp_path / "c").mkdir()
    (tmp_path / "c" / "7.json").write_text(json.dumps({"name": "Ann", "tier": "gold"}))
    (tmp_path / "orders.json").write_text(json.dumps([{"id": "o1", "customer_id": 7, "amount": 3}]))
    out = build_report(str(tmp_path / "orders.json"), str(tmp_path / "c"))
    assert out == "o1: Ann (gold) 3.00\nTOTAL gold: 3.00"
