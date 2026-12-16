#!/usr/bin/env python3
"""Verwerkt de TikTok-inbox: van losse ChatGPT-bestanden naar een klaargezette post.

Zet per post een map in ~/Downloads/TikTok/inbox/ met:
  - video.mp4  (of slide-1.jpg, slide-2.jpg, ...)
  - caption.txt   alleen de caption + hashtags (Engels)
  - notities.txt  optioneel: product koppelen, geluid, prijscheck, enz.
De mapnaam wordt de titel, bv. "EN XXL bottle price".

Het script:
  1. kiest het volgende vrije nummer voor vandaag ("TT 16-12 #4 EN XXL bottle price")
  2. maakt de vaste structuur in ~/Downloads/TikTok/<dd-mm>/ (map + .txt ernaast)
  3. zet hem in Foto's en iCloud Drive > TikTok via klaarzetten.py, met controle
  4. verplaatst de inbox-map naar inbox/_verwerkt/

Gebruik:
  python3 scripts/mac/inbox.py               # verwerk alles in de inbox
  python3 scripts/mac/inbox.py --datum 17-12 # voor een andere dag
  python3 scripts/mac/inbox.py --dry-run     # laten zien wat er zou gebeuren
"""
import argparse, re, shutil, subprocess, sys, time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import klaarzetten as kz  # noqa: E402

BASE = Path.home() / "Downloads/TikTok"
INBOX = BASE / "inbox"
# Woorden die vrijwel alleen in Nederlandse tekst voorkomen (content hoort Engels te zijn).
NL_WOORDEN = {"de", "het", "een", "en", "jij", "je", "niet", "voor", "met", "wat", "dit", "ook", "maar", "nu", "deze", "mijn"}


def gebruikte_nummers(datum: str) -> set:
    """Nummers die vandaag al in gebruik zijn (Foto's, iCloud, Downloads)."""
    pat = re.compile(rf"^TT {re.escape(datum)} #(\d+)\b")
    namen = []
    if kz.ICLOUD_TIKTOK.exists():
        namen += [p.stem for p in kz.ICLOUD_TIKTOK.glob("TT *.txt")]
    if BASE.exists():
        namen += [p.name for p in BASE.rglob("TT *") if "_verwerkt" not in p.parts]
    if sys.platform == "darwin":
        try:
            namen += kz.album_names(f"TT {datum} #")
        except RuntimeError as e:
            print(f"!! kon albums in Foto's niet lezen: {e}")
    return {int(m.group(1)) for n in namen if (m := pat.match(n))}


def klinkt_nederlands(tekst: str) -> bool:
    woorden = re.findall(r"[a-zà-ÿ]+", tekst.lower())
    return len(woorden) >= 5 and sum(w in NL_WOORDEN for w in woorden) / len(woorden) > 0.12


def caption_bestand(naam, media, caption, notities):
    soort = "video" if any(m.suffix.lower() in {".mp4", ".mov", ".m4v"} for m in media) else "slides"
    delen = [notities.strip()] if notities.strip() else []
    delen += [f"ALBUM: {naam} ({len(media)} {soort})", "CAPTION (kopieer alles hieronder):\n" + caption.strip()]
    return "\n\n".join(delen) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datum", default=date.today().strftime("%d-%m"), help="dd-mm, standaard vandaag")
    ap.add_argument("--inbox", default=str(INBOX))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--auto", action="store_true",
                    help="voor de automatische run: sla mappen over die net nog veranderd zijn en meld het resultaat")
    a = ap.parse_args()
    if not re.fullmatch(r"\d{2}-\d{2}", a.datum):
        sys.exit("--datum moet dd-mm zijn, bv. 17-12")

    inbox = Path(a.inbox).expanduser()
    inbox.mkdir(parents=True, exist_ok=True)
    mappen = sorted((d for d in inbox.iterdir() if d.is_dir() and not d.name.startswith(("_", "."))), key=kz.natural_key)
    if not mappen:
        if not a.auto:
            print(f"Inbox is leeg: {inbox}")
        return 0

    if a.auto:
        print(f"\n==== {time.strftime('%d-%m %H:%M')}")
    bezet = gebruikte_nummers(a.datum)
    doel = BASE / a.datum
    fouten = 0
    gelukt = []
    for src in mappen:
        media = sorted((f for f in src.iterdir() if f.suffix.lower() in kz.MEDIA_EXT and not f.name.startswith(".")), key=kz.natural_key)
        cap = src / "caption.txt"
        if a.auto and time.time() - max(f.stat().st_mtime for f in [src, *src.iterdir()]) < 60:
            print(f"\n## inbox/{src.name}: wordt nog geschreven, volgende ronde")
            mappen = [m for m in mappen if m != src]
            continue
        print(f"\n## inbox/{src.name}")
        if not media or not cap.exists():
            print("   !!  overgeslagen: " + ("geen video/slides" if not media else "caption.txt ontbreekt"))
            fouten += 1
            continue
        caption = cap.read_text(encoding="utf-8")
        if klinkt_nederlands(caption):
            print("   !!  overgeslagen: caption lijkt Nederlands, de afspraak is Engels")
            fouten += 1
            continue
        n = 1
        while n in bezet:
            n += 1
        bezet.add(n)
        naam = f"TT {a.datum} #{n} {src.name}"
        notities = (src / "notities.txt").read_text(encoding="utf-8") if (src / "notities.txt").exists() else ""
        print(f"   -> {naam}")
        if a.dry_run:
            print(f"   zou maken: {doel}/{naam}/ ({len(media)} bestand(en)) + {naam}.txt")
            continue

        map_ = doel / naam
        map_.mkdir(parents=True, exist_ok=False)
        for i, m in enumerate(media, 1):
            nieuw = "video" + m.suffix.lower() if len(media) == 1 and m.suffix.lower() in {".mp4", ".mov", ".m4v"} else f"slide-{i}{m.suffix.lower()}"
            shutil.copy2(m, map_ / nieuw)
        txt = doel / f"{naam}.txt"
        txt.write_text(caption_bestand(naam, media, caption, notities), encoding="utf-8")

        media_nieuw = sorted(map_.iterdir(), key=kz.natural_key)
        try:
            ok = kz.klaarzetten(naam, media_nieuw, txt)
        except RuntimeError as e:
            print(f"   !!  Foto's gaf een fout: {e}")
            ok = False
        if ok:
            gelukt.append(naam)
            klaar = inbox / "_verwerkt"
            klaar.mkdir(exist_ok=True)
            shutil.move(str(src), str(klaar / naam))
        else:
            fouten += 1
    print(f"\n{len(mappen) - fouten}/{len(mappen)} inbox-map(pen) verwerkt.")
    if a.auto and (gelukt or fouten):
        tekst = (f"{len(gelukt)} post(s) klaar in Foto's" if gelukt else "") + (f", {fouten} met probleem" if fouten else "")
        subprocess.run(["osascript", "-e", "on run argv\ndisplay notification (item 1 of argv) with title \"TikTok inbox\"\nend run",
                        tekst.lstrip(", ")], capture_output=True)
    return 1 if fouten else 0


if __name__ == "__main__":
    sys.exit(main())
