# dab++ Claude skill

> 🚧 **Beta verze.** Na skillu se stále pracuje. Postup, skripty i výsledky se můžou měnit a něco nemusí fungovat. Do vydání finální verze se Claude jednou denně, když skill používáš, podívá na novinky a nabídne ti aktualizaci.

Český AI dabing anime a videí s více postavami, emocemi, efekty a mixem do původní hudby. Řídí ho Claude, mluví za tebe [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice) na tvém stroji a emoce hraje Gemini nebo [S2 Pro](https://huggingface.co/fishaudio/s2-pro), podle toho, co vybereš poslechem.

> **Upozornění:** Postup vznikl a zkouší se na scénách z 1. epizody anime Bleach. Žádné video, zvuk, překlad ani hlasy z něj tu nejsou, příklad ve složce `priklad/` je vymyšlený. Dabing cizího díla je bez souhlasu držitele práv jen pro soukromé použití.

## Instalace
```sh
git clone https://github.com/filipbazant98-droid/dab-claudeskill ~/.claude/skills/dab
```
Pak v Claude Code napiš třeba „nadabuj mi tohle video do češtiny“. Claude si řekne o **tvůj vlastní** klíč Gemini, je zdarma v [Google AI Studiu](https://aistudio.google.com/apikey). Do chatu ho nikdy nepiš, Claude ti ukáže, kam patří.

## Jak to funguje
| Věta | Kdo ji řekne |
|---|---|
| Hlavní cesta | Gemini zahraje repliky postavy po skupinách v jedné náladě a skript je rozstříhá do scény |
| Klidný rozhovor, když limit Gemini nestačí | OmniVoice hlasem postavy, podle šesti až deseti vět, které Gemini předem zahraje v jedné nahrávce a jedné náladě podle profilu postavy |
| Emoce | Gemini, nebo S2 Pro. U každé emoce každé postavy si naslepo pustíš obě verze a skill si zapamatuje, která vyhrála |
| Křik, bojový pokřik | Původní křik převlečený do hlasu postavy |

Hudba a efekty zůstávají z originálu, odstraní se jen původní hlasy. Celý postup je v [SKILL.md](SKILL.md).

## Co čekat
- **Dvacetiminutový díl trvá několik dní, hlavně kvůli bezplatnému limitu Gemini.** Lepší hlasový model dovolí zdarma jen kolem deseti nahrávek denně, a dokud nejsou nahrané a schválené hlasy a nálady postav, zbylé věty čekají. Samotné namluvení dílu (asi 250 vět) zabere bez grafické karty ještě zhruba 15 hodin čistého času.
- Potřebuješ aspoň 16 GB RAM, desítky GB na disku a `git`, `curl`, `ffmpeg`, `uv`, `cmake`, `g++`.
- Zkoušeno na Linuxu.

## Licence
Kód a návod v tomhle repozitáři: [GPL-3.0](LICENSE). Můžeš je používat, upravovat i šířit, upravené verze ale zase pod GPL-3.0.

## Licence cizích částí
Nejsou součástí repozitáře, stahují se při instalaci. Před jiným než soukromým použitím si je ověř:
- model OmniVoice: CC-BY-NC, jen nekomerčně,
- [Fish Audio S2 Pro](https://huggingface.co/fishaudio/s2-pro) a program [s2.cpp](https://github.com/rodrigomatta/s2.cpp): Fish Audio Research License, zdarma jen pro výzkum a nekomerční použití,
- [Seed-VC](https://github.com/Plachtaa/seed-vc) a Parselmouth: GPL-3.0,
- [Mel-Band RoFormer](https://github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model): MIT,
- Gemini API: podmínky Googlu.
