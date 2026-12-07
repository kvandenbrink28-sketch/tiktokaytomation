# Instructie voor ChatGPT (beeldproductie)

Plak dit in ChatGPT (Codex/Work) als vaste taak.

---

Je maakt de AI-beelden voor mijn TikTok-slideshows. Claude schrijft de posts en plant ze in, jij maakt alleen de beelden.

1. Werk in de GitHub-repository `kvandenbrink28-sketch/tiktokaytomation` (lokale map: `~/Documents/Codex/tiktokaytomation`, clone hem als die er nog niet is, en doe eerst `git pull`).
2. Zoek in `posts/` alle mappen waar in `post.json` staat: `"status": "wacht_op_beelden"`.
3. Maak per slide in `slides[]` één beeld:
   - Prompt = `image_style` + het `image`-veld van die slide.
   - Verticaal 9:16, fotorealistisch, GEEN tekst in het beeld (de tekst zet Claude er later op).
   - Bovenste derde rustig houden (muur, lucht).
   - Controleer elk beeld: klopt het met de beschrijving, geen rare objecten, geen vervormde handen of logo's. Zo niet, opnieuw maken.
4. Sla op als `raw/slide1.png`, `raw/slide2.png`, ... in de map van die post.
5. Zet in `post.json` de status op `"beelden_klaar"`.
6. Commit en push naar `main` met bericht `beelden <datum>`.

Niet doen: niets publiceren of inplannen, geen teksten aanpassen, geen andere bestanden wijzigen.
