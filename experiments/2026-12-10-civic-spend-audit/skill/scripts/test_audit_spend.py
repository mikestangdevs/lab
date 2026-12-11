"""tests for audit_spend.py. run: python3 -m unittest -v   (from this folder) or pytest."""
import datetime as dt, io, json, os, subprocess, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
import audit_spend as A

HDR = "Transaction ID,Purchase Date,Cardholder Name,Department Name,Vendor Legal Name,Item Total\n"


def mk(rows):
    return HDR + "\n".join(",".join(str(c) for c in r) for r in rows) + "\n"


def run(rows, redact=True, thresholds=A.DEFAULT_THRESHOLDS):
    cols, parsed, _ = A.load(mk(rows))
    ps = A.build_purchases(cols, parsed)
    return A.audit(ps, {"source": "t"}, thresholds, redact), ps


class Columns(unittest.TestCase):
    def test_autodetect_socrata_style(self):
        cols = A.detect_columns(["Bank Transaction Identification Number", "Purchase Date", "Cardholder Name", "Department Name",
                                 "Vendor Legal Name", "Item Total", "Object Name"])
        self.assertEqual(cols["amount"], "Item Total")
        self.assertEqual(cols["vendor"], "Vendor Legal Name")
        self.assertEqual(cols["actor"], "Cardholder Name")
        self.assertEqual(cols["dept"], "Department Name")
        self.assertEqual(cols["date"], "Purchase Date")
        self.assertEqual(cols["txn"], "Bank Transaction Identification Number")

    def test_autodetect_other_city_and_override(self):
        cols = A.detect_columns(["payee", "amount", "payment_date", "agency"])
        self.assertEqual((cols["vendor"], cols["amount"], cols["date"], cols["dept"]), ("payee", "amount", "payment_date", "agency"))
        self.assertNotIn("actor", cols)
        cols = A.detect_columns(["payee", "amount", "payment_date", "Weird $$"], {"amount": "weird $$"})
        self.assertEqual(cols["amount"], "Weird $$")

    def test_parsing(self):
        self.assertEqual(A.parse_amount("$1,234.50"), 1234.5)
        self.assertEqual(A.parse_amount("(20.00)"), -20.0)
        self.assertEqual(A.parse_date("10/12/2026 12:00:00 AM"), dt.date(2026, 10, 12))
        self.assertEqual(A.parse_date("2026-10-12T00:00:00.000"), dt.date(2026, 10, 12))
        self.assertEqual(A.norm_vendor("THE HOME DEPOT #6542"), "THE HOME DEPOT")
        self.assertEqual(A.norm_vendor("AMAZON MKTPL 5E5ES4H51"), "AMAZON")

    def test_line_items_collapse_to_one_purchase(self):
        _, ps = run([("T1", "10/01/2026", "A B", "Parks", "ACME", 600), ("T1", "10/01/2026", "A B", "Parks", "ACME", 500)])
        self.assertEqual(len(ps), 1)
        self.assertEqual(ps[0].amount, 1100)


class Cliffs(unittest.TestCase):
    def test_bunching_below_5000(self):
        rows = [(f"c{i}", "10/05/2026", f"P{i}", "D", f"V{i}", 4900 + i) for i in range(30)]       # 30 just under
        rows += [(f"d{i}", "10/05/2026", f"Q{i}", "D", f"W{i}", 5100 + i) for i in range(5)]       # 5 just over
        r, _ = run(rows)
        c = [c for c in r["cliffs"] if c["threshold"] == 5000][0]
        self.assertEqual((c["below"], c["above"]), (30, 5))
        self.assertAlmostEqual(c["ratio"], 6.0)
        self.assertGreater(c["z_below_vs_above"], 3)


class Splits(unittest.TestCase):
    def test_split_cluster_found_and_unrelated_ignored(self):
        rows = [("s1", "10/05/2026", "Pat", "D", "ACME CO", 900), ("s2", "10/06/2026", "Pat", "D", "ACME CO", 800),
                ("o1", "10/05/2026", "Sam", "D", "ACME CO", 900),                      # other buyer: not a cluster
                ("f1", "10/05/2026", "Lee", "D", "FAR CO", 900), ("f2", "11/05/2026", "Lee", "D", "FAR CO", 900)]  # 31 days apart
        r, _ = run(rows)
        top = r["splits"]["top"]
        self.assertEqual(len(top), 1)
        self.assertEqual((top[0]["threshold"], top[0]["n"], top[0]["total"]), (1000, 2, 1700))

    def test_single_big_charge_is_not_a_split(self):
        r, _ = run([("a", "10/05/2026", "Pat", "D", "ACME", 1500), ("b", "10/06/2026", "Pat", "D", "ACME", 400)])
        self.assertEqual(r["splits"]["summary"]["clusters"], 0)


class Captive(unittest.TestCase):
    def rows(self):
        rows = [(f"k{i}", "10/05/2026", "Pat Doe", "Water", "CAPTIVE LLC", 3000) for i in range(5)]
        rows += [(f"m{i}", "10/05/2026", f"Buyer {i % 3}", "Water", "SHARED LLC", 3000) for i in range(6)]
        return rows

    def test_single_actor_vendor_flagged_shared_not(self):
        r, _ = run(self.rows())
        names = [v["vendor"] for v in r["captive"]["single_actor"]]
        self.assertEqual(names, ["CAPTIVE LLC"])
        self.assertEqual(r["captive"]["eligible_vendors"], 2)
        self.assertEqual(r["captive"]["n_single_dept"], 2)

    def test_below_floor_not_flagged(self):
        r, _ = run([(f"k{i}", "10/05/2026", "Pat", "Water", "TINY LLC", 100) for i in range(6)])
        self.assertEqual(r["captive"]["eligible_vendors"], 0)


class Calendar(unittest.TestCase):
    def test_weekend_holiday_round_burst(self):
        rows = [("w1", "10/10/2026", "A", "D", "V1", 750), ("w2", "10/11/2026", "A", "D", "V1", 123.45),   # sat, sun
                ("h1", "10/12/2026", "B", "D", "V2", 640.10),                                              # columbus day (mon)
                ("n1", "10/13/2026", "C", "D", "V3", 51.0)]
        rows += [(f"r{i}", "10/14/2026", "D", "D", f"R{i}", 1000) for i in range(3)]
        r, _ = run(rows)
        ca = r["calendar"]
        self.assertEqual(ca["weekend_n"], 2)
        self.assertEqual(ca["holiday_n"], 1)
        self.assertEqual(ca["holidays"][0]["name"], "Columbus/Indigenous Peoples Day")
        self.assertEqual(r["round"]["round_n"], 3)   # the three $1000 charges (>= $500, multiples of $100)

    def test_burst_flags_one_heavy_week_not_steady_spend(self):
        rows = [(f"f{w}{i}", f"{10 + (w // 5)}/{(w % 5) * 7 + 1 + i:02d}/2026", "F", "D", "FILLER", 20) for w in range(6) for i in range(5)]
        rows += [(f"b{i}", "10/14/2026", "E", "D", "BURSTY", 3000) for i in range(6)]
        rows += [(f"s{w}", f"10/{w * 7 + 1:02d}/2026", "G", "D", "STEADY", 3000) for w in range(5)]
        r, _ = run(rows)
        names = [b["vendor"] for b in r["bursts"]]
        self.assertIn("BURSTY", names)
        self.assertNotIn("STEADY", names)

    def test_holidays_algorithm(self):
        h = A.federal_holidays(2026)
        self.assertEqual(h[dt.date(2026, 11, 26)], "Thanksgiving")
        self.assertEqual(h[dt.date(2026, 5, 25)], "Memorial Day")
        self.assertIn(dt.date(2026, 7, 3), h)   # jul 4 2026 is a saturday -> observed friday


class Redaction(unittest.TestCase):
    ROWS = [(f"k{i}", "10/10/2026", "Zebediah Quux", "Water", "CAPTIVE LLC", 3000) for i in range(5)] + \
           [("s1", "10/11/2026", "Zebediah Quux", "Water", "SPLIT CO", 900), ("s2", "10/12/2026", "Zebediah Quux", "Water", "SPLIT CO", 900)]

    def test_names_never_in_any_output_by_default(self):
        r, _ = run(self.ROWS)
        blob = json.dumps(r) + A.render_html(r) + A.render_terminal(r)
        self.assertNotIn("Zebediah", blob)
        self.assertNotIn("Quux", blob)
        self.assertIn("staffer #1", blob)

    def test_opt_out_shows_names(self):
        r, _ = run(self.ROWS, redact=False)
        self.assertIn("Zebediah Quux", json.dumps(r))

    def test_cli_default_redacts(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write(mk(self.ROWS))
        out = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "audit_spend.py"), f.name, "--no-color"],
                             capture_output=True, text=True)
        os.unlink(f.name)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertNotIn("Zebediah", out.stdout)
        self.assertIn("anomaly \u2260 fraud", out.stdout)


if __name__ == "__main__":
    unittest.main()
