#!/usr/bin/env python3
"""Productcheck: wat levert een TikTok Shop-product op, en hoe sterk is het?

Twee delen:
  1. Opbrengst per 1.000 views in drie scenario's (laag / midden / hoog) voor
       klikratio = % van de kijkers dat op het productmandje tikt
       conversie = % van de klikkers dat koopt
     De standaardwaarden zijn schattingen. Vervang ze door eigen cijfers zodra
     TikTok Shop-analytics die laten zien (--klik en --conversie).
  2. Een score op de NL-selectiecriteria, met marktsignalen uit Kalodata,
     FastMoss en EchoTik.

Commissie: TikTok rekent de commissie over een lager bedrag dan de winkelprijs.
Gebruik daarom bij voorkeur het echte "Verdien €"-bedrag uit de Affiliate
Marketplace (--verdien of CSV-kolom verdien). Prijs × commissie% is dan alleen
een bovengrens.

Eén product:
  python3 scripts/productcheck.py --naam "Strips" --prijs 15,99 --commissie 10 --verdien 1,21 --affiliates 28

Meerdere producten (CSV met ; of ,). Verplicht: naam, prijs, en commissie of verdien.
Optioneel: affiliates, land, verdien, stuks_7d, groei_stuks_pct, groei_omzet_pct,
video_pct, rating, bron, link
  python3 scripts/productcheck.py --csv producten.csv --uit ranglijst.csv

Eigen aannames:
  python3 scripts/productcheck.py --prijs 16,60 --commissie 20 --klik 0.5 1 2 --conversie 2 4 6
"""
import argparse, csv, math, sys

SCENARIOS = ("laag", "midden", "hoog")
DEFAULT_KLIK = (0.5, 1.0, 2.0)       # % van de views dat op het product tikt
DEFAULT_CONVERSIE = (2.0, 3.0, 5.0)  # % van de klikkers dat koopt
MIN_COMMISSIE = 2.00  # euro, volgens de NL-selectiecriteria
MIN_VIDEO_PCT = 50    # minstens de helft van de verkoop via video's
MIN_RATING = 4.3
MIN_STUKS_7D = 50
SIGNALEN = ("stuks_7d", "groei_stuks_pct", "groei_omzet_pct", "video_pct", "rating")


def number(raw):
    value = float(str(raw).strip().replace("€", "").replace("£", "").replace(",", ".").rstrip("%"))
    if not math.isfinite(value):
        raise ValueError("gebruik een eindig getal")
    return value


def bereken(prijs, commissie_pct, klik, conversie, verdien=None):
    """Geeft (commissie per verkoop, rijen per scenario).

    verdien = het echte bedrag per verkoop uit de Affiliate Marketplace. Als dat er
    is, gaat het voor op prijs × commissie%.
    """
    if not math.isfinite(prijs) or prijs <= 0:
        raise ValueError("prijs moet positief zijn")
    if len(klik) != 3 or len(conversie) != 3:
        raise ValueError("drie scenario's nodig")
    pcts = [*klik, *conversie] + ([commissie_pct] if commissie_pct is not None else [])
    if not all(0 <= x <= 100 for x in pcts):
        raise ValueError("percentages moeten tussen 0 en 100 liggen")
    if verdien is not None:
        if not math.isfinite(verdien) or not 0 <= verdien <= prijs:
            raise ValueError("verdien moet tussen 0 en de prijs liggen")
        per_sale = verdien
    elif commissie_pct is None:
        raise ValueError("geef commissie of verdien")
    else:
        per_sale = prijs * commissie_pct / 100
    rows = []
    for k, c in zip(klik, conversie):
        sales_1k = 1000 * (k / 100) * (c / 100)
        per_1k = sales_1k * per_sale
        views_voor_10 = 10 / per_1k * 1000 if per_1k else float("inf")
        rows.append((sales_1k, per_1k, views_voor_10))
    return per_sale, rows


def oordeel(per_sale, midden_per_1k, affiliates, prijs=None, valuta="€"):
    punten = []
    if affiliates is not None and affiliates < 0:
        raise ValueError("negatief aantal creators")
    if affiliates is not None and not 5 <= affiliates <= 50:
        punten.append(f"{affiliates} creators (voorkeur 5 tot 50)")
    if valuta != "€":
        return "KOERS CONTROLEREN", punten
    if prijs is not None and not 10 <= prijs <= 40:
        punten.append("prijs buiten €10 tot €40")
    if per_sale < MIN_COMMISSIE:
        punten.append("minder dan €2 per verkoop")
    if per_sale < MIN_COMMISSIE or (prijs is not None and not 10 <= prijs <= 40):
        return "VALT AF", punten
    return "PRODUCT NOG CONTROLEREN", punten


def score(per_sale, prijs, affiliates, signalen):
    """Telt de gehaalde criteria. Ontbrekende gegevens tellen niet mee.

    Geeft (behaald, gemeten, uitleg). Alleen groei in stuks telt; omzetgroei kan
    door een prijsverhoging komen en wordt apart gemeld.
    """
    checks = [("≥ €2 per verkoop", per_sale >= MIN_COMMISSIE), ("prijs €10-€40", 10 <= prijs <= 40)]
    if affiliates is not None:
        checks.append(("5-50 creators", 5 <= affiliates <= 50))
    if signalen.get("groei_stuks_pct") is not None:
        checks.append(("groei in stuks", signalen["groei_stuks_pct"] > 0))
    if signalen.get("video_pct") is not None:
        checks.append((f"≥ {MIN_VIDEO_PCT}% via video", signalen["video_pct"] >= MIN_VIDEO_PCT))
    if signalen.get("rating") is not None:
        checks.append((f"rating ≥ {MIN_RATING}", signalen["rating"] >= MIN_RATING))
    if signalen.get("stuks_7d") is not None:
        checks.append((f"≥ {MIN_STUKS_7D} stuks/7d", signalen["stuks_7d"] >= MIN_STUKS_7D))
    behaald = sum(ok for _, ok in checks)
    uitleg = [("+ " if ok else "- ") + naam for naam, ok in checks]
    go, gs = signalen.get("groei_omzet_pct"), signalen.get("groei_stuks_pct")
    if go is not None and gs is not None and go > 0 >= gs:
        uitleg.append("! omzet groeit maar stuks niet (prijsverhoging?)")
    return behaald, len(checks), uitleg


def toon(naam, prijs, commissie, affiliates, klik, conversie, valuta, verdien=None, signalen=None, bron=""):
    signalen = signalen or {}
    per_sale, rows = bereken(prijs, commissie, klik, conversie, verdien)
    oord, punten = oordeel(per_sale, rows[1][1], affiliates, prijs, valuta)
    if verdien is not None:
        uitleg_comm = f"Verdien {valuta}{per_sale:.2f} per verkoop (echt bedrag)"
        if commissie is not None and prijs * commissie / 100 - per_sale > 0.005:
            uitleg_comm += f", prijs × {commissie:g}% zou {valuta}{prijs * commissie / 100:.2f} zijn"
    else:
        uitleg_comm = f"{commissie:g}% commissie ≈ {valuta}{per_sale:.2f} per verkoop (bovengrens, check 'Verdien')"
        punten.append("Verdien-bedrag niet gecontroleerd")
    print(f"\n{naam or 'Product'}: {valuta}{prijs:.2f}. {uitleg_comm}")
    print(f"  {'scenario':<8} {'klik%':>6} {'conv%':>6} {'verkopen/1K':>12} {'per 1K views':>13} {'views voor 10':>14}")
    for s, k, c, (sales, per1k, v10) in zip(SCENARIOS, klik, conversie, rows):
        print(f"  {s:<8} {k:>6g} {c:>6g} {sales:>12.2f} {valuta + format(per1k, '.2f'):>13} {(format(math.ceil(v10), ',') if math.isfinite(v10) else 'n.v.t.'):>14}")
    behaald, gemeten, uitleg = score(per_sale, prijs, affiliates, signalen)
    print(f"  Oordeel: {oord}" + (f" | let op: {', '.join(punten)}" if punten else ""))
    print(f"  Score: {behaald}/{gemeten}  ({'; '.join(uitleg)})" + (f"  bron: {bron}" if bron else ""))
    return {"naam": naam, "prijs": prijs, "valuta": valuta, "verdien": round(per_sale, 2),
            "verdien_gecheckt": verdien is not None, "per_1k_midden": round(rows[1][1], 2),
            "score": f"{behaald}/{gemeten}", "score_pct": behaald / gemeten if gemeten else 0,
            "oordeel": oord, "let_op": "; ".join(punten), "bron": bron}


def lees_rijen(pad):
    """Leest de CSV als dicts, met alle kolommen en getallen al omgezet."""
    with open(pad, newline="", encoding="utf-8-sig") as f:
        header = f.readline()
        f.seek(0)
        sep = ";" if header.count(";") > header.count(",") else ","
        reader = csv.DictReader(f, delimiter=sep)
        velden = {h.strip().lower() for h in reader.fieldnames or []}
        if not {"naam", "prijs"} <= velden or not velden & {"commissie", "verdien"}:
            raise ValueError("CSV mist kolommen naam, prijs, of commissie/verdien")
        for r in reader:
            if None in r:
                raise ValueError(f"CSV-regel {reader.line_num} heeft te veel kolommen")
            r = {k.strip().lower(): (v or "").strip() for k, v in r.items()}
            try:
                out = {"naam": r["naam"], "land": r.get("land", ""), "bron": r.get("bron", ""), "link": r.get("link", "")}
                for k in ("prijs", "commissie", "verdien", *SIGNALEN):
                    out[k] = number(r[k]) if r.get(k) else None
                out["affiliates"] = int(r["affiliates"]) if r.get("affiliates") else None
            except ValueError as exc:
                raise ValueError(f"CSV-regel {reader.line_num}: {exc}") from exc
            yield out


def lees_csv(pad):
    """Oude vorm: (naam, prijs, commissie, affiliates, land)."""
    for r in lees_rijen(pad):
        yield r["naam"], r["prijs"], r["commissie"], r["affiliates"], r["land"]


UIT_VELDEN = ["rang", "naam", "oordeel", "score", "valuta", "prijs", "verdien", "verdien_gecheckt",
              "per_1k_midden", "let_op", "bron", "link"]
VOLGORDE = {"PRODUCT NOG CONTROLEREN": 0, "KOERS CONTROLEREN": 1, "VALT AF": 2}


def rangschik(res):
    res.sort(key=lambda u: (VOLGORDE[u["oordeel"]], -u["score_pct"], -u["per_1k_midden"]))
    for i, u in enumerate(res, 1):
        u["rang"] = i
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--naam", default="")
    ap.add_argument("--prijs", type=number, help="verkoopprijs")
    ap.add_argument("--commissie", type=number, help="commissie in procenten, bv. 15")
    ap.add_argument("--verdien", type=number, help="echt 'Verdien €'-bedrag per verkoop uit de Affiliate Marketplace")
    ap.add_argument("--affiliates", type=int, help="aantal affiliates (uit FastMoss/Kalodata)")
    for s in SIGNALEN:
        ap.add_argument("--" + s.replace("_", "-"), dest=s, type=number)
    ap.add_argument("--klik", type=number, nargs=3, default=DEFAULT_KLIK, metavar=("LAAG", "MIDDEN", "HOOG"))
    ap.add_argument("--conversie", type=number, nargs=3, default=DEFAULT_CONVERSIE, metavar=("LAAG", "MIDDEN", "HOOG"))
    ap.add_argument("--valuta", default="€")
    ap.add_argument("--csv", help="CSV met producten, zie boven")
    ap.add_argument("--uit", help="schrijf de ranglijst als CSV (bv. om in de ProductFinder-sheet te plakken)")
    a = ap.parse_args()

    print("Schatting van bruto commissie. Controleer beschikbaarheid, commissie, groei in stuks en reviews apart.")
    if a.csv:
        res = []
        for r in lees_rijen(a.csv):
            if r["prijs"] is None or (r["commissie"] is None and r["verdien"] is None):
                print(f"\n?? {r['naam']}: {'prijs' if r['prijs'] is None else 'commissie of verdien'} ontbreekt (check in de app), overgeslagen")
                continue
            valuta = "£" if r["land"].upper() in ("UK", "GB") else a.valuta
            uit = toon(r["naam"], r["prijs"], r["commissie"], r["affiliates"], a.klik, a.conversie, valuta,
                       r["verdien"], {k: r[k] for k in SIGNALEN}, r["bron"])
            uit["link"] = r["link"]
            res.append(uit)
        if res:
            print("\nRanglijst (eerst kansrijk, dan score, dan opbrengst per 1.000 views):")
            for u in rangschik(res):
                print(f"  {u['rang']:>2}. {u['naam']:<38} {u['score']:>5}  {u['valuta']}{u['per_1k_midden']:.2f}/1K  {u['oordeel']}"
                      + ("" if u["verdien_gecheckt"] else "  (Verdien niet gecheckt)"))
        if a.uit:
            with open(a.uit, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, UIT_VELDEN, delimiter=";", extrasaction="ignore")
                w.writeheader()
                w.writerows(res)
            print(f"\nRanglijst opgeslagen: {a.uit}")
        return
    if a.prijs is None or (a.commissie is None and a.verdien is None):
        ap.error("geef --prijs en --commissie of --verdien, of --csv")
    toon(a.naam, a.prijs, a.commissie, a.affiliates, a.klik, a.conversie, a.valuta, a.verdien,
         {k: getattr(a, k) for k in SIGNALEN})


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, csv.Error) as e:
        sys.exit(f"Productcheck gestopt: {e}")
