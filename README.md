# TikTok automation (@ideas_andstuff)

Flow per dag:
1. **Claude** schrijft posts als `posts/<datum>/<id>/post.json` (status `wacht_op_beelden`).
2. **ChatGPT** maakt de ruwe beelden in `raw/` en zet status op `beelden_klaar` (zie `INSTRUCTIES_CHATGPT.md`).
3. **Claude** zet de tekst erop met `scripts/render.py` (resultaat in `final/`), controleert en plant in via Buffer (status `ingepland`).

De map is publiek zodat Buffer de beelden kan ophalen. Er staat alleen content in die toch op TikTok komt.

## Analyse en ideeën
- `analyse/performance.csv`: prestaties per post (uit Buffer), aangevuld door de analyse-routine.
- `analyse/playbook.md`: wat werkt en wat niet, plus de regels voor nieuwe posts. **Lees dit voordat je een post schrijft.**
- `ideeen/backlog.md`: ideeën op volgorde van prioriteit. Pak van boven, markeer als gebruikt.

## Hulpscripts
- `scripts/mac/klaarzetten.py` (Mac): zet klare posts klaar volgens de vaste werkwijze. Video of slides gaan als album `TT dd-mm #n ...` in Foto's, de caption als `.txt` met dezelfde naam in iCloud Drive > TikTok, en daarna controleert het dat beide er staan.
  `python3 scripts/mac/klaarzetten.py ~/Downloads/TikTok/xxl-waterfles` (hele map) of één TT-map. `--check` controleert alleen, `--dry-run` laat zien wat er zou gebeuren. Bestaande albums worden niet dubbel gevuld.
- `scripts/mac/inbox.py` (Mac): verwerkt `~/Downloads/TikTok/inbox/`. Elke map met video/slides + `caption.txt` krijgt automatisch het volgende vrije nummer van vandaag, wordt opgeslagen in `~/Downloads/TikTok/<dd-mm>/` en gaat via klaarzetten.py naar Foto's en iCloud. Een Nederlandse caption wordt tegengehouden. Zie `INSTRUCTIES_CHATGPT.md` voor wat ChatGPT in de inbox zet.
- `scripts/productcheck.py`: rekent uit wat een product oplevert per 1.000 views (prijs × commissie × klik- en conversieschatting, drie scenario's) en geeft een oordeel. Vergelijk meerdere producten met `--csv analyse/producten.csv`. De klik- en conversiepercentages zijn schattingen: vervang ze door echte cijfers uit TikTok Shop zodra die er zijn.
