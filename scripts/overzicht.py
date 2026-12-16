#!/usr/bin/env python3
"""Postwachtrij: welke TikTok-posts staan klaar en wat moet er nog geplaatst worden?

Leest (alleen lezen) de albums "TT dd-mm #n ..." in Foto's en de tekstbestanden in
iCloud Drive > TikTok, en schrijft een overzicht naar iCloud Drive > TikTok >
_WACHTRIJ.txt. Dat bestand kun je op je telefoon openen: bovenaan staat wat je
als eerste kunt posten, met productlink en instellingen.

Een post telt als geplaatst als het .txt-bestand in iCloud Drive > TikTok > Geplaatst
staat. Met --geplaatst "<naam>" verplaatst het script dat bestand daarheen.

Gebruik (vanuit de projectmap):
  python3 -B scripts/overzicht.py                 # overzicht tonen en _WACHTRIJ.txt bijwerken
  python3 -B scripts/overzicht.py --alleen-tonen  # niets schrijven
  python3 -B scripts/overzicht.py --geplaatst "TT 16-12 #1 EN Whitening strips coffee"
"""
import argparse, re, subprocess, sys
from datetime import datetime
from pathlib import Path

ICLOUD = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/TikTok"
NAAM = re.compile(r"^TT (\d{2})-(\d{2}) #(\d+) (.+)$")
AS_ALBUMS = """
set out to ""
tell application "Photos"
  repeat with a in (every album whose name starts with "TT ")
    set out to out & (name of a) & tab & (count of media items of a) & linefeed
  end repeat
end tell
return out
"""


def albums():
    if sys.platform != "darwin":
        return {}
    r = subprocess.run(["osascript", "-e", AS_ALBUMS], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "Foto's niet leesbaar")
    out = {}
    for regel in r.stdout.splitlines():
        if "\t" in regel:
            n, c = regel.rsplit("\t", 1)
            out[n] = int(c)
    return out


def sorteer(naam):
    m = NAAM.match(naam)
    if not m:
        return (99, 99, 999, naam)
    dag, maand, nr, _ = m.groups()
    return (int(maand), int(dag), int(nr), naam)


def details(txt: Path):
    """Productlink, instellingen en de eerste regel van de caption uit het tekstbestand."""
    try:
        tekst = txt.read_text(encoding="utf-8")
    except OSError:
        return {}
    regels = [r.strip() for r in tekst.splitlines()]
    link = next((re.search(r"https?://\S+", r).group(0) for r in regels if re.search(r"https?://\S+", r)), "")
    product = ""
    for i, r in enumerate(regels):
        if r.lower().startswith(("product koppelen", "geen product")):
            product = r
            if r.lower().rstrip(":") == "product koppelen" and i + 1 < len(regels):
                product = f"PRODUCT KOPPELEN: {regels[i + 1]}"
            break
    instel = [r for r in regels if r.lower().startswith(("instellingen", "zet aan"))]
    caption = ""
    if "CAPTION" in tekst:
        na = tekst.split("CAPTION", 1)[1].splitlines()[1:]
        caption = next((r.strip() for r in na if r.strip()), "")
    return {"link": link, "product": product, "instellingen": instel, "caption": caption}


def is_engels(naam):
    m = NAAM.match(naam)
    return bool(m) and m.group(4).startswith("EN ")


def verzamel():
    alb = albums()
    teksten = {p.stem: p for p in ICLOUD.glob("TT *.txt")} if ICLOUD.exists() else {}
    geplaatst = {p.stem for p in (ICLOUD / "Geplaatst").glob("TT *.txt")} if (ICLOUD / "Geplaatst").exists() else set()
    namen = sorted(set(alb) | set(teksten) | geplaatst, key=sorteer)
    posts = []
    for n in namen:
        if n in geplaatst:
            status = "geplaatst"
        elif n in teksten and alb.get(n, 0) > 0:
            status = "klaar"
        elif n in teksten:
            status = "album ontbreekt"
        else:
            status = "tekst ontbreekt"
        posts.append({"naam": n, "status": status, "items": alb.get(n, 0), "engels": is_engels(n),
                      **(details(teksten[n]) if n in teksten else {})})
    return posts


def maak_overzicht(posts):
    klaar = [p for p in posts if p["status"] == "klaar"]
    wachtrij = [p for p in klaar if p["engels"]] + [p for p in klaar if not p["engels"]]
    regels = [f"TikTok-wachtrij, bijgewerkt {datetime.now():%d-%m %H:%M}", ""]
    regels.append(f"KLAAR OM TE POSTEN ({len(klaar)}), Engelse eerst, oudste eerst:")
    for i, p in enumerate(wachtrij, 1):
        regels.append(f"{i}. {p['naam']}  ({p['items']} in album)" + ("" if p["engels"] else "  [Nederlands, liever de EN-versie]"))
        if p.get("product"):
            regels.append(f"   {p['product']}")
        elif p.get("link"):
            regels.append(f"   Product: {p['link']}")
        for r in p.get("instellingen", []):
            regels.append(f"   {r}")
        if p.get("caption"):
            regels.append(f"   Caption: {p['caption'][:90]}")
    problemen = [p for p in posts if p["status"] in ("album ontbreekt", "tekst ontbreekt")]
    if problemen:
        regels += ["", f"NIET COMPLEET ({len(problemen)}), nog niet posten:"]
        regels += [f"- {p['naam']}: {p['status']}" for p in problemen]
    n_gepl = sum(p["status"] == "geplaatst" for p in posts)
    regels += ["", f"Al geplaatst: {n_gepl}. Na het posten: verplaats het .txt-bestand naar de map Geplaatst."]
    return "\n".join(regels) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--alleen-tonen", action="store_true", help="niets schrijven")
    ap.add_argument("--geplaatst", metavar="NAAM", help="markeer een post als geplaatst (verplaatst het .txt-bestand)")
    a = ap.parse_args()

    if a.geplaatst:
        bron = ICLOUD / f"{a.geplaatst}.txt"
        if not bron.is_file():
            sys.exit(f"Niet gevonden: {bron}")
        (ICLOUD / "Geplaatst").mkdir(exist_ok=True)
        doel = ICLOUD / "Geplaatst" / bron.name
        if doel.exists():
            sys.exit(f"Staat al in Geplaatst: {doel.name}")
        bron.rename(doel)
        print(f"Als geplaatst gemarkeerd: {a.geplaatst}")

    tekst = maak_overzicht(verzamel())
    print(tekst)
    if not a.alleen_tonen:
        doel = ICLOUD / "_WACHTRIJ.txt"
        tmp = doel.with_suffix(".tmp")
        tmp.write_text(tekst, encoding="utf-8")
        tmp.replace(doel)
        if doel.read_text(encoding="utf-8") != tekst:
            sys.exit("!! _WACHTRIJ.txt kon niet worden bevestigd")
        print(f"Opgeslagen en teruggelezen: iCloud Drive/TikTok/{doel.name}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as e:
        sys.exit(f"Overzicht gestopt: {e}")
