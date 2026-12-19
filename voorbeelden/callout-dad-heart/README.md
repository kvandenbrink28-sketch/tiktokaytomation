# Callout-format (zoals de Hismile-ad)

Zwevend product op een lichte achtergrond, daarna springen er 3-4 callouts uit
(stip op het product, lijntje, korte tekst in hoofdletters, beeldtegel).
Werkt omdat er vanaf seconde 0 beweging is en elke 1,5 sec iets nieuws verschijnt.

Maken: `python3 scripts/callout_ad.py voorbeelden/callout-dad-heart/spec.json`

Taakverdeling per product:
- **ChatGPT**: hook + 3-4 callout-teksten (max 4 woorden, alleen wat de productfoto's of listing echt laten zien), captions, voice-over-script, en waar nodig sfeertegels (geen nagemaakte resultaten).
- **Claude**: officiele productfoto (Kalodata/FastMoss), achtergrond weghalen (rembg), tegels uitsnijden uit de productfoto's, spec.json invullen, video renderen, klaarzetten.

Let op bij doorzichtige producten (acryl, glas): de achtergrond-verwijderaar haalt de binnenkant weg. Het script vult dat niet zelf op; zie hoe `product.png` hier gemaakt is (gaten in het masker opgevuld).
