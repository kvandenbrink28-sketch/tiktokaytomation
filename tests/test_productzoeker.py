"""Tests voor de uitbreidingen van productcheck.py (Verdien-bedrag, score, ranglijst)."""
from pathlib import Path
import contextlib, io, sys, tempfile, unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import productcheck as pc


class ProductzoekerTest(unittest.TestCase):
    def test_verdien_gaat_voor(self):
        per_sale, rows = pc.bereken(15.99, 10, pc.DEFAULT_KLIK, pc.DEFAULT_CONVERSIE, verdien=1.21)
        self.assertEqual(per_sale, 1.21)
        self.assertAlmostEqual(rows[1][1], 0.363)

    def test_alleen_verdien(self):
        self.assertEqual(pc.bereken(20, None, pc.DEFAULT_KLIK, pc.DEFAULT_CONVERSIE, verdien=2.5)[0], 2.5)
        with self.assertRaises(ValueError):
            pc.bereken(20, None, pc.DEFAULT_KLIK, pc.DEFAULT_CONVERSIE)
        with self.assertRaises(ValueError):
            pc.bereken(20, 10, pc.DEFAULT_KLIK, pc.DEFAULT_CONVERSIE, verdien=25)

    def test_score_stuks_niet_omzet(self):
        b, n, uitleg = pc.score(2.5, 20, 20, {"groei_stuks_pct": -5, "groei_omzet_pct": 30})
        self.assertEqual((b, n), (3, 4))
        self.assertTrue(any("prijsverhoging" in u for u in uitleg))
        self.assertEqual(pc.score(2.5, 20, None, {})[:2], (2, 2))

    def test_csv_ranglijst_en_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            f, uit = Path(tmp) / "p.csv", Path(tmp) / "uit.csv"
            f.write_text("naam;prijs;commissie;verdien;affiliates;groei_stuks_pct;video_pct;rating\n"
                         "Laag;€15,99;10%;1,21;28;20;70;4,6\n"
                         "Goed;€24,99;15%;3,10;30;40;80;4,7\n"
                         "Onbekend;€19,99;;;12;;;\n", encoding="utf-8")
            rows = list(pc.lees_rijen(f))
            self.assertEqual(rows[1]["verdien"], 3.10)
            self.assertEqual(list(pc.lees_csv(f))[0], ("Laag", 15.99, 10, 28, ""))
            sys.argv = ["productcheck", "--csv", str(f), "--uit", str(uit)]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                pc.main()
            self.assertIn("Onbekend: commissie of verdien ontbreekt", out.getvalue())
            regels = uit.read_text(encoding="utf-8").splitlines()
            self.assertTrue(regels[1].startswith("1;Goed;PRODUCT NOG CONTROLEREN;6/6"))
            self.assertTrue(regels[2].startswith("2;Laag;VALT AF"))


if __name__ == "__main__":
    unittest.main()
