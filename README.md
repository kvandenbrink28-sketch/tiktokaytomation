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
