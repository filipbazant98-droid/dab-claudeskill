---
name: dab
description: Český AI dabing anime a videí s více postavami a emocemi. Použij, když uživatel chce nadabovat video, seriál nebo scénu do češtiny vlastními navrženými hlasy, včetně emocí, křiku, efektů a mixu do původní hudby. Klidné věty mluví místně OmniVoice, emoce hraje Gemini nebo místní S2 Pro podle toho, co uživatel vybere poslechem. Celý díl trvá několik dní, hlavně kvůli bezplatnému dennímu limitu Gemini.
---
# dab++: český AI dabing s emocemi

**Beta verze:** na skillu se stále pracuje, na začátku to uživateli jednou větou řekni.

**Denní kontrola novinek.** Dokud je tu poznámka o beta verzi, jednou za den, kdy skill používáš, se před prací podívej, jestli nevyšla novější verze: `cd <složka skillu> && git fetch -q && git log --oneline HEAD..@{u}`.
- Nic se nevypíše: máš poslední verzi, pokračuj a uživatele tím nezdržuj.
- Vypíšou se změny: krátce řekni, co je nového, a zeptej se, jestli aktualizovat. Po souhlasu `git pull --ff-only` a znovu si přečti tenhle soubor. Rozdělaný díl nejdřív dokonči, nová verze může měnit postup.
- Když složka není git klon, porovnej ji s https://github.com/filipbazant98-droid/dab-claudeskill. Když GitHub neodpovídá, pokračuj bez kontroly.

Mluv s uživatelem česky, stručně a lidsky. Zvuk neslyšíš: měř, ukazuj a nech rozhodnout jeho sluch. Netvrď, že něco zní dobře.

## 1. Než začneš
**Video a práva.** Uživatel dodá vlastní video. Cizí díl je jen pro soukromé použití, na zveřejnění potřebuje souhlas držitele práv, i kdyby šlo jen o zvuk nebo překlad. Video, zvuk, překlad ani nahrávky neukládej do veřejného repozitáře.

**Klíč Gemini.** Gemini předvádí emoce a poslechem vybírá nejlepší pokus. Každý uživatel potřebuje vlastní klíč.
1. Ověř, jestli už funguje (nic nestojí): `curl -s -o /dev/null -w "%{http_code}" ${GEMINI_API_KEY:+-H "x-goog-api-key: $GEMINI_API_KEY"} https://generativelanguage.googleapis.com/v1beta/models`. 200 = funguje, 403 = chybí, 400 = neplatný.
2. Když chybí, **hned vyzvi uživatele**, ať si ho zdarma vytvoří na https://aistudio.google.com/apikey a zadá ho takhle:
   - **Cloud (claude.ai/code):** máš-li nástroj `request_credential`, zavolej ho s `host` = `generativelanguage.googleapis.com` a `header_name` = `x-goog-api-key`. Jinak ho uživatel přidá v nastavení prostředí mezi Network secrets se stejným hostitelem a hlavičkou.
   - **Vlastní počítač:** uživatel si sám nastaví proměnnou `GEMINI_API_KEY` v terminálu, než spustí Claude.
3. **Klíč nikdy nechtěj do chatu** a nezapisuj ho do souboru, logu, commitu ani paměti. Když ho tam uživatel přesto vloží, nepoužij ho, neopakuj a poraď mu ho v AI Studiu smazat a vytvořit nový.
4. Bez klíče funguje vše kromě emocí od Gemini a výběru poslechem. Emoce pak nech celé na S2 Pro: `dab <id> volba-zapis zbytek`.

Bezplatné denní limity jsou malé (kolem deseti nahrávek denně na lepší hlasový model), dvacetiminutový díl proto trvá několik dní. Řekni to uživateli hned na začátku. HTTP 429 = vyčerpáno, skripty zkusí další modely, jinak počkej na další den. Bezpečnostní filtry Googlu neobcházej.

**Instalace.** `bash scripts/nainstaluj.sh` připraví prostředí a modely v `~/.dab` (desítky GB, potřebuje `git curl ffmpeg uv cmake g++`). Uživateli předem řekni, že S2 Pro se sestavuje z cizího raného projektu s2.cpp a že je i OmniVoice jen pro nekomerční použití. Pak `bash scripts/test.sh`. Bez grafické karty počítej u dvacetiminutového dílu s dny práce, 16 GB RAM je minimum a běžet smí jen jedna těžká úloha najednou.

## 2. Projekt
Založ složku projektu mimo tenhle repozitář, zkopíruj do ní `priklad/` a uprav:
- `serial.json`: `postavy` (popis hlasu anglicky pro návrh, zkušební věta, případně stálý `efekt`: `televize`, `vysílačka`, `monstrum`, `duch`, `plna_pusa`), `nalady` („postava|nálada“ → název hlasu), `emoce` (jak má Gemini větu zahrát), `vzory6` (šest vět pro živý hlas), `kriky_predlohy`, `vyslovnost`.
- `work/<id>/dil.json`: `prostory` (od které sekundy je scéna v `pokoj`, `chodba`, `venku`; vlastní jméno, třeba `štáb`, potřebuje `dab <id> prostor`) a `pisnicky` (nedabují se).

Všechny příkazy se spouští ze složky projektu. `dab` = `bash <cesta ke skillu>/scripts/dab.sh`. Dlouhé kroky navazují tam, kde skončily.

## 3. Hlasy (jednou na seriál)
Hlas postavy vzniká ze **živého vzoru**: Gemini ji zahraje jako herec a OmniVoice i S2 Pro pak mluví podle něj. Hlasy skutečných lidí ani dabérů nekopíruj.
1. **Zjisti, kdo postava je.** Dohledej na internetu všechno, co hlas ovlivní: věk (i na kolik vypadá), povahu, původ, vztahy, jak mluví a oslovuje ostatní, jaká je v klidu, ve vzteku a ve strachu. Fakta zapiš do `postavy.md` v projektu i se zdrojem. Co jsi nenašel, odvoď ze scény a označ jako odhad. Když síť web nepustí, stačí výsledky vyhledávače.
   - **Postavu jsi nenašel nebo u ní chybí věk:** `dab <id> vek <postava>` ho odhadne z původního hlasu a ze záběrů, kde mluví (potřebuje `oddel` a `scenar`). Záběry si nejdřív prohlédni. Když je při jejích větách v obraze někdo jiný, zadej vteřiny, kdy je vidět ona: `dab <id> vek Eliška 46 28`. Věk a `popis` pak přenes do `styl` a do `postavy.md` jako odhad.
   - Samotnému hlasu nevěř, děti i mladíky v anime hrají dospělí: podle něj vyšla desetiletá dívka na 30 až 50 let. Výsledek „NEJISTÉ“ (došel limit lepšího modelu Gemini, nebo zbyla jen výška hlasu) nepoužívej: počkej na obnovení limitu, nebo se zeptej uživatele. Na čtyřech známých postavách slabší model se záběry trefil tři. Známý věk má vždycky přednost.
   - **Podle důležitosti rozhodni, kdo dostane vlastní nahrávky od Gemini.** Dohledej, v kolika dílech celého seriálu postava mluví, a zapiš to do `postavy.md`. **Hlavní a vedlejší postavy**, které se vracejí, dostanou vlastní hlas a celou banku nálad (body 2 až 6). **Epizodní a bezejmenné**, které párkrát promluví a už se neukážou, Gemini nestojí nic: vezmi z banky jiné postavy náladu nejbližší scéně a jen změň barvu hlasu. Novou barvu navrhne OmniVoice podle popisu (`dab hlasy`) a zahranou větu do ní převleče `prevod.py`. Samotný pokyn k jinému věku nebo výšce nad hotovým vzorem nestačí, zní to pořád jako tentýž člověk. Když si nejsi jistý, zda se postava vrátí, zeptej se uživatele.
2. **Zadání napiš do `serial.json` do `vzory6`**: `hlas` (hlas Gemini, u jedné postavy pořád stejný), `styl` (věk, povaha a situace z bodu 1 a nakonec „Nálada po celou dobu jediná: …“), `text` a případně `rychlost`. Když uživatel schválí hlas z určitého modelu Gemini, připni ho přes `model` (třeba `gemini-2.5-flash-preview-tts`), protože týž hlas zní u každého modelu jinak.
   - **6 až 10 vět v jedné nahrávce a v jedné náladě** (kolem 20-30 s, jeden dotaz z denního limitu). Smíchané nálady dělají z hlasu průměr.
   - Základ `Eliška` je klid. **Nálady mají stejný hlas, mění se hra a věty**, takže je nezapisuj zvlášť: `Eliška-g-vztek` si hlas vezme ze základu a věty z `scripts/nalady.py`. Je tam 22 nálad a ke každé 5 až 8 vět, které k ní sedí a projdou všemi českými hláskami, jinak se OmniVoice zadrhává třeba na č nebo ř. Do `styl` základu piš před „Nálada po celou dobu jediná“ jen věk a barvu hlasu; povaha („mluví klidně“) by přešla i do křiku. Další náladu přidej do `nalady_hry` („nálada“ → pokyn herci).
   - **Herci popiš situaci, ne jen emoci** („Stojí půl metru od bratra, který ho zradil. Drží se, aby nekřičel.“), z pouhého „vztek“ vyjde předčítání. Skript ji ke každé náladě přidá sám ze `SITUACE` v `nalady.py`; když má scéna v díle svou, napiš ji do vlastního zápisu ve `vzory6`. Nádechy, zaváhání a nestejné pauzy ve vzoru jsou žádoucí, nevystřihuj je. Dvě vteřiny ticha patří jen mezi nálady.
   - **Jeden soubor vzoru = jedna nálada**, smíchané se zprůměrují. V `nalady` pak `"Eliška|krik": "g-krik"`.
   - Věty proto vol tak, aby dávaly smysl klidně, naštvaně, smutně i se strachem („Přišli až k nám domů. Řekni mi, co mám dělat.“). Piš je, jak by je postava řekla, a jména tak, jak se čtou.
   - Věk dělá hlavně `styl` („hlas osmileté holčičky, vysoký a drobný, ale ne pisklavý“), jemně doladí `rychlost` (1.06 = o 6 % výš a mladší). Filtry na výšku a barvu nepoužívej, zní kovově. Základní hlasy Gemini zní u dětí různě staře, i když je věk ve `styl`: u jedenáctileté dívky dal Aoede 177 Hz (dospělá žena) a Achernar 285 Hz. U dětí proto zkus víc hlasů, změř výšku proti originálu a dej je uživateli vybrat.
3. `dab vzor6 Eliška` nahraje vzor do `ukazky-hlasu/Eliška-g6.wav`.
4. **Pohlídej přízvuk, než cokoli namluvíš.** Přízvuk ze vzoru se přenese do každé věty. `dab prizvuk ukazky-hlasu/Eliška-g6.wav` ukáže slova, která přepis slyšel jinak, a nechá Gemini vypsat cizí výslovnost. Je to jen síto a slabší model (`flash-lite`) dal desítku i nahrávce, které přepis zčásti nerozuměl. Nahrávku kvůli přepisu sám nezahazuj, přepis se mýlí a dotazů je málo: pošli ji uživateli i s tím, co nesedí (u `NEJISTÝ STŘIH` celou společnou nahrávku), a rozhodne on. Teprve když ji odmítne, smaž `gemini/vzor6/Eliška.wav` a nahraj znovu, případně s jiným hlasem Gemini nebo bez slova, které mu nejde.
   - **Doslovný přepis:** `dab hlasky ukazky-hlasu/Eliška-g6.wav` píše písmeno, jen když ho slyší, nic nedoplňuje z kontextu a vypíše, které hlásky chybí. Schválené nahrávky vyšly na 95-100 % (nejníž šepot), věta se špatně řečeným jménem na 79 %. Pusť ho na každý vzor a výsledek pošli uživateli spolu s nahrávkou.
5. Vzor pusť uživateli a výslovně se zeptej na přízvuk. Po schválení `dab uloz-hlas Eliška g6`.
6. **Až pak nálady**, ať se nenahrávají ke hlasu, který neprojde: Každou emoci i šepot nejdřív zrežíruj podle originálu: `dab <id> rezie Eliška-g-vztek` pošle Gemini původní věty herce, schválený hlas postavy a naše přání a uloží přesný pokyn do `rezie` v `serial.json` (potřebuje `oddel` a `scenar`; víc nálad jedné postavy zadej najednou, stojí to jeden dotaz). **Nahraj rovnou celou banku nálad**, ať se v dalších dílech nemusí ke Gemini vracet a hlas zůstane jednotný: `dab vzor6 Eliška-g` udělá 22 nálad v pěti společných nahrávkách (pět dotazů), `dab vzor6 Eliška-g-hlasite` jednu sadu (dál `bolest`, `chlad`, `vlidne`, `tiche`). První nahrávku zkontroluj, než pustíš další. **Nejlíp drží hlas všechny nálady v jedné nahrávce:** `dab vzor6 Eliška-g-vztek+krik+sepot` nechá Gemini zahrát klid a hned za ním nálady, po rozstříhání je z každé samostatný vzor (jeden dotaz; shoda hlasu mezi náladami 0,83-0,94 proti 0,69-0,75 u nahraných zvlášť). Křik patří hned za klid a po nahrání ověř, že křik je opravdu křik: v dlouhé nahrávce slábne. Když nálada potřebuje jiné věty (šepot nad bojovými povely se změní v křik), dej jí vlastní zápis ve `vzory6` s `text`. Když limit nestačí, jdou první ty, které díl potřebuje. `dab stejny-hlas Eliška` porovná otisk hlasu se základem i s ostatními postavami, je to ale jen síto. `dab <id> rezie kontrola Eliška-g-vztek` nechá Gemini porovnat novou náladu se schváleným hlasem a s originálem. Zkontroluj i přízvuk, pusť je uživateli za sebou se základem a zeptej se, jestli je to pořád tentýž člověk. Pak `dab uloz-hlas Eliška-g-vztek g6`.

Nové uložení přepíše dosavadní hlas postavy, nahrávky se starým hlasem smaž z `omni/` a namluv znovu.

Hlas od Gemini nepřevlékej přes Seed-VC, převod srazí živost zhruba na polovinu. **Bez klíče Gemini** navrhne dvě ukázky místní model: `dab hlasy Tomáš` a `dab uloz-hlas Tomáš 1`, takový hlas ale zní spíš jako předčítání. Emoce pro něj umí dodat `dab emoce-vzory` (Gemini zahraje, Seed-VC převlékne do hlasu postavy).

## 4. Jeden díl
1. Video do `clips/<id>.mp4`, zvuk: `mkdir -p work/<id>/sep && ffmpeg -i clips/<id>.mp4 -vn -ar 44100 -ac 2 work/<id>/sep/orig.wav`.
2. `dab <id> oddel` odstraní hlasy, hudba a efekty zůstanou.
3. Napiš `work/<id>/preklad.txt`, řádky `od|do|kdo|nálada|text|efekt|hlasitost|pod`. Překládej volně, jak se mluví, s délkou podle originálu. Časy vezmi z titulků.
4. `dab <id> scenar` sestaví scénář a doladí časy podle skutečné řeči. Když titulky celého dílu předbíhají (jeden díl měl všechny věty o 0,7 s dřív, než se otevřela pusa), posune ho celý. Teprve potom porovnej délky: kde je v obraze vidět pusa a čeština vychází pod 0,8 nebo nad 1,15 délky řeči v originále, přepiš větu ve stejném významu na podobný počet slabik.
5. **Role nech zahrát rovnou Gemini**, jde to i zdarma. Kopie od OmniVoice podle takové nahrávky je blízko: ze čtyř slepých testů vyhrála jeden, Gemini tři. U hlavních postav proto dej uživateli naslepo tutéž větu od obou a zbytek dělej tím, co vyhraje. Kopie nestojí nic z limitu, trvá ale minuty na větu. `dab <id> hraj` spojí věty po nejvýš deseti od jedné postavy v jedné náladě, Gemini je zahraje v jednom kuse a skript je rozstříhá na repliky. Dvacetiminutový díl má kolem čtyřiceti nahrávek, tedy asi dva dny limitu zdarma, po obnovení ho pusť znovu. Potřebuje zadání postavy ve `vzory6`.
   - Nejdřív jen první klidnou skupinu každé postavy (`dab <id> hraj Eliška_1 Tomáš_1`), zkontroluj `dab prizvuk work/<id>/hra/Eliška_1.wav` a pusť uživateli. Zbytek až po schválení, ať se neplýtvá limitem.
   - **Každá emoce a šepot potřebuje režii podle originálu.** `dab <id> rezie Eliška-g-vztek` pustí Gemini původní věty i schválený hlas a jeho pokyn uloží do `rezie` v `serial.json`, teprve pak `hraj`. Zadání si přečti: popis se šepotem uprostřed křiku srazil řvoucího tátu ze 400 Hz na 140 Hz a pomohlo až „ŘEV, každou větu z plných plic“. Po nahrání proto změř výšku proti originálu, a když je emoce slabá, pokyn tam zesil. Slovenský nebo cizí nádech odhalí jazyk, který ve vyděšené nahrávce slyší `dab prizvuk`.
   - `dab stejny-hlas Eliška` hlídá, že další nahrávky zní jako tentýž člověk. Větu „moc dlouhá“ zkrať v překladu, „NEJISTÝ STŘIH“ poslechni a nahraj znovu.
   - Druhý účet kvůli limitu nepoužívej, Google obcházení limitů zakazuje.
6. Co Gemini nezahraje (limit, bezpečnostní filtr, slabý křik), udělají místní modely. Zbylé věty rozděl na tři druhy, příkaz `emoce` by přepsal i věty z `hraj`, proto ho pouštěj jen když je nepoužíváš:
   - **krátké repliky za sebou napřed společně**: `dab <id> spolu` najde sousední nenamluvené věty stejné postavy a nálady (do 4 s, mezera do 1 s, nejvýš tři), řekne je jedním dechem a rozstřihne v tichu. Osamocená krátká věta zní čteně a hlas mezi sousedy skáče. Už hotové věty takhle předělá `dab <id> spolu 63,64`. Skupiny bez vzoru nálady ohlásí a přeskočí, zbytek vět namluv dalšími kroky,
   - **klid** (bez nálady): `dab <id> klid`, slabé znovu `dab <id> oprav` (další kolo s jiným číslem: `oprav 200`),
   - **emoce** (nálada vedoucí na hlas `g-…`): nejdřív volba podle kapitoly 5, pak `dab <id> emoce` a `dab <id> vyber`,
   - **křik a bojové pokřiky**: `dab <id> kriky-hledej`, křiky s postavami zapiš do `work/<id>/kriky.json` a spusť `dab <id> kriky`. Původní křik se převlékne do hlasu naší postavy. Úseky označené `podezrely` do `kriky.json` rovnou nedávej: bývá to zbytek výbuchu a převod z něj udělá falešné slovo. Pusť uživateli `kriky-podezrele.wav` (zazní v pořadí výpisu) a zeptej se, kde někdo opravdu křičí. Vynechané místo zůstane jako v originále.
   - **projev podle originálu**: `dab <id> herectvi` pustí Gemini původní hlasy větu po větě a vypíše, kde herec hraje jinak než naše nálada (křik, šepot, zděšení). Spusť ho po `oddel` a `scenar`, před namlouváním. Vysílačku občas hlásí falešně, ověř ji podle obrazu.
   - **ozvěna podle originálu**: `dab <id> prostor` změří, jak dlouho v každém prostředí doznívá původní řeč, a stejnou ozvěnu dá dabingu. Spusť ho po namluvení, před mícháním. Hranice prostředí ověř podle obrazu, stejné místo pojmenuj stejně.
   - **efekty podle originálu**: `dab <id> efekty` změří, komu hlas v originále doznívá déle než běžným postavám (duch, jeskyně, příšera), a odhadne sílu. Takové postavě přidej efekt v `serial.json`. `dab <id> efekty <postava> [půltóny]` vypíše profil barvy a dozvuku, který se dá vložit jako `"efekt": {...}`; příšeře hlas i sniž (půltóny záporně). Televizi ani telefon měření nepozná, sílu odhaduje jen zhruba a potřebuje aspoň tři věty. Výsledek vždy pusť uživateli.
7. `dab <id> ukazka clips/<id>.mp4 60 90 ukazka.mp4` smíchá jen kus. Ukaž ho uživateli dřív než celý díl.
8. `dab <id> mix clips/<id>.mp4 vystup/<id>.mp4` a `dab <id> kontrola vystup/<id>.mp4`. Věty na předělání smaž z `work/<id>/omni/` a namluv znovu.
9. **Nápisy v obraze** (místo, rok, jména a hodnosti, dopisy): projdi video po scénách, nápisy přelož a zapiš do `work/<id>/napisy.txt` jako `od|do|text|x|y|šířka` (střed a šířka podkladu v procentech obrazu, šířka je nepovinná a zakryje delší původní nápis, `\n` = nový řádek). Dej je přes původní nápis, když ho mají nahradit, nebo těsně pod něj. `dab <id> napisy vystup/<id>.mp4 vystup/<id>-napisy.mp4` je vloží, zvuk nemění. Jména a místa piš stejně jako v překladu, nečitelný nápis nehádej a zeptej se uživatele. Ukázku každého nápisu mu pošli jako obrázek.

## 5. Kdo zahraje emoci: volba uživatele
Gemini hraje živě, ale umí vnést cizí přízvuk a hlas, který nesedí k postavě. S2 Pro mluví plynule rovnou hlasem postavy, ale křik mívá slabší. Co je lepší, se liší podle emoce, proto **rozhoduje uživatel, ne ty**:
1. `dab <id> volba` připraví `volba-emoci.mp4`: u každé dosud nezvolené dvojice postava a emoce zazní jedna věta jako X a jako Y. Pořadí je náhodné.
2. Pošli mu video a požádej o odpověď ve tvaru „1X 2Y 3=“ (= je nastejno). **Neříkej mu, co je co**, dokud nevybere, a nesnaž se ho ovlivnit měřením.
3. `dab <id> volba-zapis 1X 2Y 3=` výběr uloží do `volby.json`. Pak mu prozraď, kdo vyhrál. Když se mu nelíbí ani jedna verze, dvojici nezapisuj a zkus jiný text (věta končící „...“ zní klidně), značku nebo vzor.
4. `dab <id> emoce` každou větu pošle modelu, který u té postavy a emoce vyhrál. V dalších dílech se ptej jen na nové dvojice. Když uživatel rozhodovat nechce, `volba-zapis zbytek` doplní podle toho, co u stejné emoce zatím vyhrává.

Když se mu výsledek přestane líbit, smaž dvojici z `volby.json` a nech ho vybrat znovu. Pro nový seriál `volby.json` zkopíruj, ať se zkušenost neztratí.

**Text pro S2 se píše tak, jak se říká.** Scénář nech spisovný, převod dělá skript (sedm → sedum, jsem → sem). Další slova, která uživateli zní divně, přidej do `serial.json` jako `"mluvene": {"slovo": "jak se řekne"}`. **Délku S2 nedodrží**, mluví rychle, kolem 6 slabik za vteřinu. Spočítej, jak dlouho herec v originále opravdu mluví, a je-li text kratší než asi tři čtvrtiny, napiš delší přirozenou větu. Hotovou řeč nenatahuj. Text pak uprav v `preklad.txt` a pusť znovu `dab <id> scenar`.

**Silný křik** zesílí hlavně vzor, ne delší příkaz v textu. Ulož k postavě i hlas `<postava>-krik` (`hlasy-postav/<postava>-krik.wav` a jeho text v `postavy.json`) a bojovou větu napiš s „!!“, S2 pak dostane oba vzory. Nech uživatele poslechem potvrdit, že je síly dost.

Značky emocí jdou změnit v `"s2_znacky": {"g-vztek": "[angry] [shouting]", "Eliška|g-lek": "[amazed] [soft voice]"}`, i jen pro jednu postavu. Než emoci zavrhneš, ujasni si, co věta opravdu je: udivená otázka a leknutí potřebují jinou značku i jinou interpunkci.

## 6. Pravidla kvality
- Laťka: jako od profesionálních dabérů. Přirozenost má přednost před přesnou kopií melodie, nahrávky neohýbej ve výšce, zní to pak roboticky.
- Každá postava má jeden uložený hlas ve všech scénách. Schválený hlas neměň.
- Evropské hlasy jsou hlubší než japonské. Dívky a děti nedělej pisklavé.
- Otázky na konci stoupají. Pauzy jen tam, kde se hodí.
- Větu, kterou originál řekne v kuse, nahraj vcelku, i když ji titulky dělí.
- Mluvení s plnou pusou nestačí udělat efektem `plna_pusa`. Zkomol i text pro model (z „To je kousek odtud.“ bude „Fo je koufek ofut.“) a dej uživateli na výběr pár stupňů.
- Věty musí být dořečené. K textu se přidává „ Dobře.“ a pak se odstřihne, protože model polyká konec. Zbytky a špatné konce najde `scripts/ocasy.py work/<id>/omni/*.wav` (pythonem `~/.dab/venv-omni/bin/python`).
- Pod dabingem nesmí být slyšet původní herec, hudba a efekty mají mít stálou hlasitost.
- Když se věta nevejde, zkrať text, nezrychluj řeč.

## 7. Na co pozor
- Číslo nahrávky je pořadí věty ve scénáři. Po přidání nebo smazání věty se posunou, přejmenuj soubory.
- Soubor, který čte běžící skript, nahrazuj přes nový soubor a přejmenování.
