#!/usr/bin/env python3
"""Productcheck: wat levert een TikTok Shop-product op per 1.000 views?

Rekent met drie scenario's (laag / midden / hoog) voor:
  klikratio   = % van de kijkers dat op het productmandje tikt
  conversie   = % van de klikkers dat koopt
De standaardwaarden zijn schattingen. Vervang ze door je eigen cijfers zodra
TikTok Shop-analytics die laten zien (--klik en --conversie).

Eén product:
  python3 scripts/productcheck.py --naam "XXL bottle" --prijs 2.99 --commissie 15 --affiliates 110

Meerdere producten vergelijken (CSV met kolommen naam,prijs,commissie[,affiliates][,land]):
  python3 scripts/productcheck.py --csv producten.csv

Eigen aannames:
  python3 scripts/productcheck.py --prijs 16.60 --commissie 20 --klik 0.5 1 2 --conversie 2 4 6
"""
import argparse, csv, sys

SCENARIOS = ("laag", "midden", "hoog")
DEFAULT_KLIK = (0.5, 1.0, 2.0)       # % van de views dat op het product tikt
DEFAULT_CONVERSIE = (2.0, 3.0, 5.0)  # % van de klikkers dat koopt
MIN_COMMISSIE = 0.50                 # onder dit bedrag per verkoop is het nauwelijks de moeite
DRUK_AFFILIATES = 100                # boven dit aantal is het product al druk


def bereken(prijs, commissie_pct, klik, conversie):
    per_sale = prijs * commissie_pct / 100
    rows = []
    for k, c in zip(klik, conversie):
        sales_1k = 1000 * (k / 100) * (c / 100)
        per_1k = sales_1k * per_sale
        views_voor_10 = 10 / per_1k * 1000 if per_1k else float("inf")
        rows.append((sales_1k, per_1k, views_voor_10))
    return per_sale, rows


def oordeel(per_sale, midden_per_1k, affiliates):
    punten = []
    if per_sale < MIN_COMMISSIE:
        punten.append(f"lage commissie per verkoop ({per_sale:.2f})")
    if affiliates is not None and affiliates > DRUK_AFFILIATES:
        punten.append(f"druk ({affiliates} affiliates)")
    if midden_per_1k >= 1:
        score = "STERK"
    elif midden_per_1k >= 0.30:
        score = "OK"
    else:
        score = "ZWAK"
    return score, punten


def toon(naam, prijs, commissie, affiliates, klik, conversie, valuta):
    per_sale, rows = bereken(prijs, commissie, klik, conversie)
    score, punten = oordeel(per_sale, rows[1][1], affiliates)
    print(f"\n{naam or 'Product'}: {valuta}{prijs:.2f}, {commissie:g}% commissie = {valuta}{per_sale:.2f} per verkoop")
    print(f"  {'scenario':<8} {'klik%':>6} {'conv%':>6} {'verkopen/1K':>12} {'per 1K views':>13} {'views voor 10':>14}")
    for s, k, c, (sales, per1k, v10) in zip(SCENARIOS, klik, conversie, rows):
        print(f"  {s:<8} {k:>6g} {c:>6g} {sales:>12.2f} {valuta + format(per1k, '.2f'):>13} {format(v10, ',.0f'):>14}")
    print(f"  Oordeel: {score}" + (f" | let op: {', '.join(punten)}" if punten else ""))
    return per_sale, rows[1][1], score


def lees_csv(pad):
    with open(pad, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
            num = lambda x: float(x.replace("€", "").replace("£", "").replace(",", ".")) if x else None
            yield (r.get("naam", ""), num(r.get("prijs", "")), num(r.get("commissie", "").rstrip("%")),
                   int(num(r["affiliates"])) if r.get("affiliates") else None, r.get("land", ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--naam", default="")
    ap.add_argument("--prijs", type=float, help="verkoopprijs")
    ap.add_argument("--commissie", type=float, help="commissie in procenten, bv. 15")
    ap.add_argument("--affiliates", type=int, help="aantal affiliates (uit FastMoss/Kalodata)")
    ap.add_argument("--klik", type=float, nargs=3, default=DEFAULT_KLIK, metavar=("LAAG", "MIDDEN", "HOOG"))
    ap.add_argument("--conversie", type=float, nargs=3, default=DEFAULT_CONVERSIE, metavar=("LAAG", "MIDDEN", "HOOG"))
    ap.add_argument("--valuta", default="€")
    ap.add_argument("--csv", help="CSV met naam,prijs,commissie[,affiliates][,land]")
    a = ap.parse_args()

    if a.csv:
        res = []
        for naam, prijs, comm, aff, land in lees_csv(a.csv):
            if prijs is None or comm is None:
                print(f"\n?? {naam}: {'prijs' if prijs is None else 'commissie'} ontbreekt (check in de app), overgeslagen")
                continue
            valuta = "£" if land.upper() in ("UK", "GB") else a.valuta
            per_sale, mid, score = toon(naam, prijs, comm, aff, a.klik, a.conversie, valuta)
            res.append((mid, naam, valuta, score))
        if res:
            print("\nRanglijst (midden-scenario, opbrengst per 1.000 views):")
            for i, (mid, naam, valuta, score) in enumerate(sorted(res, reverse=True), 1):
                print(f"  {i}. {naam:<40} {valuta}{mid:.2f}  {score}")
        return
    if a.prijs is None or a.commissie is None:
        ap.error("geef --prijs en --commissie, of --csv")
    toon(a.naam, a.prijs, a.commissie, a.affiliates, a.klik, a.conversie, a.valuta)


if __name__ == "__main__":
    sys.exit(main())
