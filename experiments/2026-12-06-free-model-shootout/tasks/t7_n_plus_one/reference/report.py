import json
import os


def load_customer(customers_dir, customer_id):
    path = os.path.join(customers_dir, f"{customer_id}.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_report(orders_path, customers_dir):
    with open(orders_path, encoding="utf-8") as f:
        orders = json.load(f)

    cache = {}

    def customer_for(cid):
        if cid not in cache:
            cache[cid] = load_customer(customers_dir, cid)
        return cache[cid]

    lines = []
    for order in orders:
        customer = customer_for(order["customer_id"])
        lines.append(
            f'{order["id"]}: {customer["name"]} ({customer["tier"]}) {order["amount"]:.2f}'
        )

    totals = {}
    for order in orders:
        customer = customer_for(order["customer_id"])
        totals[customer["tier"]] = totals.get(customer["tier"], 0) + order["amount"]

    for tier in sorted(totals):
        lines.append(f"TOTAL {tier}: {totals[tier]:.2f}")
    return "\n".join(lines)
