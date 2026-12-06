import json
import os
import sys

import pytest
from report import build_report

_STATE = {"on": False, "opened": []}


def _hook(event, args):
    if _STATE["on"] and event == "open" and args:
        p = args[0]
        if isinstance(p, (str, bytes, os.PathLike)):
            _STATE["opened"].append(os.path.realpath(os.fsdecode(p)))


sys.addaudithook(_hook)


def original_build_report(orders_path, customers_dir):
    def load_customer(cid):
        with open(os.path.join(customers_dir, f"{cid}.json"), encoding="utf-8") as f:
            return json.load(f)

    with open(orders_path, encoding="utf-8") as f:
        orders = json.load(f)
    lines = []
    for order in orders:
        c = load_customer(order["customer_id"])
        lines.append(f'{order["id"]}: {c["name"]} ({c["tier"]}) {order["amount"]:.2f}')
    totals = {}
    for order in orders:
        c = load_customer(order["customer_id"])
        totals[c["tier"]] = totals.get(c["tier"], 0) + order["amount"]
    for tier in sorted(totals):
        lines.append(f"TOTAL {tier}: {totals[tier]:.2f}")
    return "\n".join(lines)


CUSTOMERS = {
    1: {"name": "Ann", "tier": "gold"},
    2: {"name": "Bo", "tier": "silver"},
    3: {"name": "Cy", "tier": "gold"},
    4: {"name": "Dee", "tier": "bronze"},
    "x9": {"name": "Ev", "tier": "silver"},
}
ORDERS = [
    {"id": "o1", "customer_id": 1, "amount": 10},
    {"id": "o2", "customer_id": 2, "amount": 5.5},
    {"id": "o3", "customer_id": 1, "amount": 0.125},
    {"id": "o4", "customer_id": 3, "amount": 99.995},
    {"id": "o5", "customer_id": "x9", "amount": 1},
    {"id": "o6", "customer_id": 2, "amount": 2},
    {"id": "o7", "customer_id": 1, "amount": 3},
]


def make(tmp_path, orders=ORDERS, customers=CUSTOMERS):
    cdir = tmp_path / "customers"
    cdir.mkdir(exist_ok=True)
    for cid, data in customers.items():
        (cdir / f"{cid}.json").write_text(json.dumps(data), encoding="utf-8")
    op = tmp_path / "orders.json"
    op.write_text(json.dumps(orders), encoding="utf-8")
    return str(op), str(cdir)


def counted(fn, *a):
    _STATE["opened"].clear()
    _STATE["on"] = True
    try:
        return fn(*a)
    finally:
        _STATE["on"] = False


def test_output_identical(tmp_path):
    op, cdir = make(tmp_path)
    assert build_report(op, cdir) == original_build_report(op, cdir)


def test_empty_orders(tmp_path):
    op, cdir = make(tmp_path, orders=[])
    assert build_report(op, cdir) == original_build_report(op, cdir) == ""


def test_each_customer_opened_at_most_once(tmp_path):
    op, cdir = make(tmp_path)
    counted(build_report, op, cdir)
    cust = [p for p in _STATE["opened"] if p.startswith(os.path.realpath(cdir) + os.sep)]
    assert sorted(cust) == sorted(set(cust)), cust
    assert len(set(cust)) == 4


def test_unreferenced_customers_not_opened(tmp_path):
    op, cdir = make(tmp_path)
    counted(build_report, op, cdir)
    assert os.path.realpath(os.path.join(cdir, "4.json")) not in _STATE["opened"]


def test_no_cache_between_calls(tmp_path):
    op, cdir = make(tmp_path)
    first = build_report(op, cdir)
    with open(os.path.join(cdir, "1.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "Annie", "tier": "platinum"}, f)
    second = build_report(op, cdir)
    assert first != second
    assert second == original_build_report(op, cdir)
    assert "Annie (platinum)" in second


def test_missing_customer_raises(tmp_path):
    orders = ORDERS + [{"id": "o8", "customer_id": 42, "amount": 1}]
    op, cdir = make(tmp_path, orders=orders)
    with pytest.raises(FileNotFoundError):
        build_report(op, cdir)


def test_many_orders_identical_and_single_reads(tmp_path):
    orders = [{"id": f"n{i}", "customer_id": (i % 3) + 1, "amount": i * 1.01} for i in range(300)]
    op, cdir = make(tmp_path, orders=orders)
    out = counted(build_report, op, cdir)
    assert out == original_build_report(op, cdir)
    cust = [p for p in _STATE["opened"] if p.startswith(os.path.realpath(cdir) + os.sep)]
    assert len(cust) == 3
