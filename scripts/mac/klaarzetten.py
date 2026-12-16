#!/usr/bin/env python3
"""Zet klare TikTok-posts klaar volgens de vaste werkwijze (alleen op de Mac).

Per post:
  1. video of slides -> eigen album in Foto's met de naam van de post
  2. caption (.txt)  -> iCloud Drive > TikTok > "<naam>.txt"
  3. controle dat het album precies evenveel items heeft en dat de .txt er staat

Verwachte opbouw (zoals in de projectmap):
  <map>/TT 15-12 #1 EN XXL bottle price/video.mp4      (of slide-1.jpg, slide-2.jpg, ...)
  <map>/TT 15-12 #1 EN XXL bottle price.txt           (caption-bestand ernaast)

Gebruik:
  python3 scripts/mac/klaarzetten.py "<pad>/TT 15-12 #1 EN XXL bottle price"
  python3 scripts/mac/klaarzetten.py <map-met-meerdere-TT-mappen>     # alles in één keer
  python3 scripts/mac/klaarzetten.py --check <...>                    # alleen controleren
  python3 scripts/mac/klaarzetten.py --dry-run <...>                  # laten zien, niets doen

Er wordt niets gepost of verwijderd. Bestaat het album al met de juiste
aantal items, dan wordt het overgeslagen (geen dubbele imports).
"""
import argparse, re, shutil, subprocess, sys, time
from pathlib import Path

ICLOUD_TIKTOK = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/TikTok"
MEDIA_EXT = {".mp4", ".mov", ".m4v", ".jpg", ".jpeg", ".png", ".heic"}
NAME_RE = re.compile(r"^TT \d{2}-\d{2} #\d+ .+")

# Alle waarden gaan via argv naar AppleScript, dus geen problemen met quotes in namen.
AS_COUNT = """
on run argv
  tell application "Photos"
    if not (exists album (item 1 of argv)) then return -1
    return count of media items of album (item 1 of argv)
  end tell
end run
"""
AS_NAMES = """
on run argv
  set out to ""
  tell application "Photos"
    repeat with n in (get name of every album whose name starts with (item 1 of argv))
      set out to out & n & linefeed
    end repeat
  end tell
  return out
end run
"""
AS_IMPORT = """
on run argv
  set albumName to item 1 of argv
  set files_ to {}
  repeat with p in (rest of argv)
    set end of files_ to (POSIX file (p as text)) as alias
  end repeat
  tell application "Photos"
    if not (exists album albumName) then make new album named albumName
    import files_ into album albumName skip check duplicates true
  end tell
end run
"""


def natural_key(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def osa(script: str, *args: str) -> str:
    r = subprocess.run(["osascript", "-e", script, *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "osascript faalde")
    return r.stdout.strip()


def album_count(name: str) -> int:
    return int(osa(AS_COUNT, name) or -1)


def album_names(prefix: str):
    return [n for n in osa(AS_NAMES, prefix).splitlines() if n]


def find_posts(paths):
    """Geeft (naam, mediabestanden, captionbestand) voor elke TT-map."""
    dirs = []
    for p in map(Path, paths):
        p = p.expanduser()
        if p.suffix == ".txt":
            p = p.with_suffix("")
        if p.is_dir() and NAME_RE.match(p.name):
            dirs.append(p)
        elif p.is_dir():
            dirs += sorted((d for d in p.iterdir() if d.is_dir() and NAME_RE.match(d.name)), key=natural_key)
        else:
            print(f"!! Niet gevonden of geen TT-map: {p}")
    posts = []
    for d in dirs:
        media = sorted((f for f in d.iterdir() if f.suffix.lower() in MEDIA_EXT and not f.name.startswith(".")), key=natural_key)
        posts.append((d.name, media, d.parent / f"{d.name}.txt"))
    return posts


def check(name, n_media, caption: Path):
    """True als album en caption allebei goed staan."""
    ok = True
    n = album_count(name)
    if n == n_media:
        print(f"   OK  Foto's: album '{name}' heeft {n} item(s)")
    else:
        print(f"   !!  Foto's: album heeft {'niet' if n < 0 else n} item(s), verwacht {n_media}")
        ok = False
    dest = ICLOUD_TIKTOK / f"{name}.txt"
    if dest.exists() and (not caption.exists() or dest.read_bytes() == caption.read_bytes()):
        print(f"   OK  iCloud Drive: TikTok/{dest.name}")
    else:
        print(f"   !!  iCloud Drive: TikTok/{dest.name} {'ontbreekt' if not dest.exists() else 'wijkt af van het origineel'}")
        ok = False
    return ok


def klaarzetten(name, media, caption, dry_run=False):
    if not media:
        print("   !!  geen video of slides in de map, overgeslagen")
        return False
    if not caption.exists():
        print(f"   !!  caption ontbreekt: {caption}")
        return False
    if dry_run:
        print(f"   zou importeren: {', '.join(m.name for m in media)}")
        print(f"   zou kopiëren:  {caption.name} -> iCloud Drive/TikTok/")
        return True

    ICLOUD_TIKTOK.mkdir(parents=True, exist_ok=True)
    shutil.copy2(caption, ICLOUD_TIKTOK / f"{name}.txt")

    existing = album_count(name)
    if existing == len(media):
        print("   album bestaat al met het juiste aantal items, import overgeslagen")
    elif existing > 0:
        print(f"   !!  album bestaat al met {existing} item(s) i.p.v. {len(media)}. Niet aangeraakt, kijk even zelf.")
        return False
    else:
        osa(AS_IMPORT, name, *[str(m.resolve()) for m in media])
        for _ in range(30):  # Foto's importeert soms met vertraging
            if album_count(name) >= len(media):
                break
            time.sleep(2)
    return check(name, len(media), caption)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paden", nargs="+", help="TT-map(pen), hun .txt, of een map die TT-mappen bevat")
    ap.add_argument("--check", action="store_true", help="alleen controleren, niets importeren")
    ap.add_argument("--dry-run", action="store_true", help="laten zien wat er zou gebeuren")
    a = ap.parse_args()

    if sys.platform != "darwin" and not a.dry_run:
        sys.exit("Dit script werkt alleen op de Mac (Foto's + iCloud Drive). Gebruik --dry-run om te testen.")

    posts = find_posts(a.paden)
    if not posts:
        sys.exit("Geen TT-mappen gevonden (naam moet beginnen met 'TT dd-mm #n ').")
    good = 0
    for name, media, caption in posts:
        print(f"\n== {name}  ({len(media)} bestand(en))")
        try:
            ok = check(name, len(media), caption) if a.check else klaarzetten(name, media, caption, a.dry_run)
        except RuntimeError as e:
            print(f"   !!  Foto's gaf een fout: {e}")
            ok = False
        good += ok
    print(f"\n{good}/{len(posts)} post(s) staan klaar." if not a.dry_run else f"\n{len(posts)} post(s) gevonden (dry-run).")
    sys.exit(0 if good == len(posts) else 1)


if __name__ == "__main__":
    main()
