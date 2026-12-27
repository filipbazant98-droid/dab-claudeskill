"""Banka nálad: co má Gemini hrát, jakými větami a které nálady nahrát spolu. Každý text má 5 až 8 vět, sedí ke své náladě, neprozrazuje rod mluvčího a projde všemi českými hláskami, aby je OmniVoice měl odkud vzít. Kontrola: python nalady.py."""
import re
NALADY = {"vztek": "opravdový vztek a zvýšený hlas, ale ne ječení.",
    "agrese": "útočná výhrůžka, mluví přes zuby, tvrdě a zblízka, každou chvíli by se popral.",
    "smutek": "smutek, má knedlík v krku a drží pláč, mluví tišeji a pomaleji.",
    "strach": "strach, zrychlený dech, hlas se mu chvěje, chce rychle pryč.",
    "lek": "ohromený údiv, nevěří vlastním očím.",
    "radost": "upřímná radost, v hlase je slyšet úsměv.",
    "krik": "křik z plných plic přes celou ulici, ze všech sil.",
    "slabe": "zranění a vyčerpání, hlas jde z posledních sil, tiše, ale srozumitelně.",
    "sepot": "naléhavý šepot, nikdo cizí ho nesmí slyšet.",
    "ironie": "suchá ironie, otráveně si dobírá toho druhého.",
    "znechuceni": "silné znechucení, ohrnuje nos, zvedá se mu žaludek.",
    "unava": "únava, nevyspalost, mluví pomalu a bez síly, hlas klesá.",
    "rozkaz": "ostrý, úsečný rozkaz, hlas zvýšený, ale pevný a pod kontrolou.",
    "panika": "hysterická panika, řve z plných plic, hlas se mu láme.",
    "zoufalstvi": "zoufalství, prosí o pomoc na pokraji pláče, naléhavě a nahlas.",
    "odhodlani": "pevné odhodlání, i když se bojí, mluví nahlas a bez váhání.",
    "hruza": "tiché zděšení, hlas se mu svírá, sotva to dokáže vyslovit.",
    "smich": "nezadržitelné pobavení, směje se a mluví přes smích, slova zůstávají srozumitelná.",
    "neha": "něha a útěcha, měkce, zblízka a vřele.",
    "nevinne": "roztomilá nevinnost, měkce, sladce a zvědavě, s úsměvem v hlase, ale nepiští a nešišlá.",
    "nesmele": "nesmělá rozpačitost, mluví opatrně, hlas trochu zadrhne.",
    "zlomyslne": "zlomyslné uspokojení, vychutnává si cizí průšvih, v hlase je křivý úsměv."}
# Kdy se nálada nejčastěji objeví: herec hraje situaci, z pouhého názvu emoce vyjde předčítání.
SITUACE = {
"vztek": "Stojí půl metru od bratra, který ho zradil. Drží se, aby nekřičel, ale s každou větou mu to jde hůř.",
"agrese": "Zahnal do kouta člověka, který ublížil jeho rodině. Jde pomalu k němu a ví, že ten druhý nemá kam utéct.",
"smutek": "Sedí večer sám v prázdném bytě vedle kamaráda, týden po pohřbu. Dívá se na věci, které po zemřelém zbyly.",
"strach": "Schovává se s kamarádem ve tmě ve sklepě a nad hlavou jim někdo cizí chodí po domě.",
"lek": "Vyjde s kamarádem na kopec a poprvé v životě uvidí na nebi něco, co podle všech nemůže existovat.",
"radost": "Po letech se otevřou dveře a stojí v nich člověk, o kterém si všichni mysleli, že se nevrátí. Běží mu naproti.",
"krik": "Stojí na druhém břehu rozbouřené řeky a lidé naproti nevidí, že za nimi hoří dům. Musí je překřičet.",
"slabe": "Leží zraněný na zemi, kamarád ho drží za ruku a on ví, že na dlouhé řeči už nemá sílu.",
"sepot": "Krčí se s kamarádem za skříní, stráž stojí dva metry od nich. Mluví mu přímo do ucha.",
"ironie": "Kamarád už potřetí pokazil tutéž věc a čeká pochvalu. Opře se o zeď a dívá se na tu spoušť.",
"znechuceni": "Otevře cizí ledničku po měsíci bez proudu a hostitel mu z ní s úsměvem nabídne večeři.",
"unava": "Je pět ráno, druhou noc nespí a kolega po něm chce, aby prošel ještě jeden papír.",
"rozkaz": "Stojí před nastoupenou četou, za minutu se vyráží a každé nejasné slovo by někoho stálo život.",
"panika": "Je uvnitř hořícího domu, nevidí na krok a nemůže najít dveře. Volá na každého, kdo by ho mohl slyšet.",
"zoufalstvi": "Klečí na chodbě nemocnice vedle své malé sestry a prosí lékaře, který už odchází.",
"odhodlani": "Všichni mu to rozmlouvají, i jeho velitel. Stojí mu tváří v tvář, kolena se mu třesou, ale neustoupí.",
"hruza": "Přijde domů a místo vesnice najde jen popel. Mluví sotva slyšitelně k tomu, kdo stojí vedle něj.",
"smich": "Sedí s kamarády u stolu a vypráví jim, co se dnes stalo. Pokaždé, když se nadechne, rozesměje se znovu.",
"neha": "Sedí v noci na posteli u dítěte, které se probudilo ze zlého snu, a hladí ho po vlasech.",
"nevinne": "Stojí před cizím hodným strýčkem, houpe se na špičkách, dívá se na něj velkýma očima a moc chce, aby ho měl rád.",
"nesmele": "Poprvé zaklepe na dveře přísného šéfa, stojí na prahu a neví, kam s rukama.",
"zlomyslne": "Soupeř, který se mu roky smál, právě o všechno přišel. Přijde za ním a každé slovo si užívá."}
# Silné nálady jdou hned po klidu, na konci dlouhé nahrávky křik slábne.
SADY = {"hlasite": ["krik", "panika", "rozkaz", "vztek"], "bolest": ["zoufalstvi", "odhodlani", "strach", "slabe"], "chlad": ["agrese", "znechuceni", "ironie", "zlomyslne"],
    "vlidne": ["nevinne", "radost", "smich", "lek", "neha"], "tiche": ["sepot", "hruza", "nesmele", "smutek", "unava"]}
TEXTY = {
"klid": "Dobrý den, posaďte se s námi ke stolu a pijte, dokud je to teplé. Řeknu vám přesně, co se tady v říjnu stalo. Auto přijede až v půl čtvrté, takže zůstaneme ještě hodinu. Existuje jednoduchý plán, chce to jen klidný tón a trochu fantazie. V garáži na vás čeká teplá káva. Buďte prosím u telefonu, brzy se ozvou.",
"krik": "Šéfe, slyšíte mě tam nahoře? Všichni pryč od domů, přes ten starý most! Buďte v klidu, už k vám běžím! Celé auto hoří a garáž za chvíli exploduje! Chyťte to lano, ať vás proud nestrhne! Haló, proč nikdo neodpovídá? Řvěte, ať vás najdou!",
"panika": "Pomoc, všechno hoří! Dělejte, utíkejte, padá celý strop! Kde jsou ty dveře, já nemůžu najít dveře! Auto exploduje, běžte od něj pryč! Celé patro i garáž je v plamenech, fouká sem kouř! Haló, proč nikdo nejde? Chyťte mě někdo za ruku, já nechci umřít!",
"rozkaz": "Seřadit se a ticho! První četa půjde přímo zleva, druhá zůstane u řeky. Auta nechte v garáži, jdeme pěšky. Telefony vypnout, žádné zbytečné řeči. Až uslyšíte dlouhý tón, okamžitě vyrazíte. Existuje jediný cíl a ten nesmíme minout. Hlaste každou změnu! Rozchod!",
"vztek": "To přece nemůžeš myslet vážně! Kolikrát ti mám říkat, ty hlupáku, ať na to nesaháš? Zničíš úplně všechno, čeho se dotkneš! Auto je v háji, garáž taky, a ty se ještě usmíváš? Nemluv se mnou tímhle tónem! Žádné hloupé fňukání, mám toho plný zuby! Buď to hned napravíš, nebo exploduju!",
"zoufalstvi": "Prosím vás, pomozte jí někdo! Nemůže dýchat, já nevím, co mám dělat! Celé hodiny volám pořád dokola, ale telefon mlčí. Proč nikdo nepřijede, vždyť auto stojí v garáži? Haló, slyšíte mě tam? Bože, jestli existuješ, tak jí pomoz! Už nemám žádnou sílu, tohle je konec.",
"odhodlani": "Půjdu tam a nikdo mě nezastaví! Vím, že je to nebezpečné, ale někdo to přece udělat musí. Auto nechám v garáži, poběžím pěšky přes řeku. Ať si klidně znějí ty monotónní sirény, mě neděsí. Dokud existuje aspoň malý kousek naděje, budu bojovat s čistou hlavou. Šéfe, všechno je připravené, věřte mi!",
"strach": "Slyšíš to? Něco je za dveřmi, něco obrovského a hýbe se to. Prosím tě, nezhasínej, ať nás nenajdou. Ten divný tón, ty kroky na půdě, kdo to tam chodí? Auto zůstalo daleko a telefon je úplně hluchý. Řekni, že existuje cesta ven, třeba garáží. Pojďme pryč, honem, já tu nechci být!",
"slabe": "Nech mě tady, točí se mi hlava a už nemůžu dál. Prošlo to skrz, cítím to při každém nádechu. Auto je moc daleko a do toho kopce už nemám sílu. V garáži je krabice, v ní fotky a dopis. Řekni jí, že mě to mrzí. Slyšíš ten tichý tón, jako když doma zvoní telefon? Ještě existuje šance, tak běž, buď tak hodný a běž rovnou domů.",
"agrese": "Ještě krok a bude s tebou zlé pořízení. Slyšíš mě dobře? Nech ten telefon ležet a couvni ke zdi. Auto ti nepomůže, žádná pomoc nepřijede. Existuje jen jedna cesta ven a ta vede přese mě. Tak co, gaunere, už ti došla řeč? Ještě jeden drzý tón a poletíš z okna. No tak, řekni to znovu!",
"znechuceni": "Fuj, co to tady tak páchne? Vždyť je to celé shnilé a žluté. Buď tu věc přikryj, nebo ji dej pryč, dělá se mi špatně! Tomuhle blátu říkáš poctivý guláš? Ó ne, radši budu hladovět s prázdnou pusou. Extra porci si klidně nech a otevři okno, ať je tu aspoň vzduch. Už jen z toho pohledu mi naskakuje husí kůže, i to auto je nechutné.",
"ironie": "No ne, to je ale překvapení. Další geniální plán, přesně ten jsme potřebovali. Určitě to dopadne stejně skvěle jako minulý týden, že? Auto v příkopě, šéf v nemocnici a všichni šťastní. Řekni, existuje vůbec něco, co umíš? Ó, promiň, asi tě ruším. Klidně běž dál hlavou proti zdi, já si zatím dojdu pro kávu.",
"zlomyslne": "Ale, copak se nám to stalo? Šéf se zlobí a ty máš najednou úplně bílý obličej, příteli. Existuje taková stará poučka: kdo jinému jámu kopá, ten do ní spadne. Tvoje auto právě odtáhli z garáže, slyšíš ten tón? Ó, jak je mi tě líto, vážně, div nepláču. Řekni mi, jaké to je? Počkej, ještě chvíli, ať si to můžu vychutnat.",
"nevinne": "Dobrý den, jé, vy máte ale krásný šátek! Můžu si prosím vzít ještě tři perníky? Vaše auto umí houkat, že jo, to chci slyšet! Řekněte mi pohádku o princezně a žábě. Existuje doopravdy Ježíšek? A proč má žirafa tak dlouhý krk? Haló, tady jsem, hledejte mě v garáži! Budu hodné dítě, čestné slovo.",
"radost": "Dokázali jsme to, jsme doma! Pojď sem, ať tě můžu obejmout! Přijeli úplně všichni, i dědeček s tetou Žofií. Auto je plné dárků a v garáži čeká překvapení. Slyšíš ten tón, to hrají naši písničku! Je to extra krásný den, nejkrásnější ze všech. Řekni, že s námi zůstaneš až do večera!",
"smich": "Ne, přestaň, já už nemůžu! Viděli jste, jak se tvářil, když spadl do té louže? Čepice mu uletěla na střechu a žába mu skočila do kalhot! Auto houká, gauneři utíkají a on pořád hledá botu! Takový fór snad ani neexistuje. Ó, to je krása, bolí mě z toho břicho! Řekni to ještě jednou, prosím tě!",
"lek": "Páni, to přece není možné! Podívej se na tu záři, celé údolí svítí. Tak krásný pohled snad ani neexistuje. Ono to létá, vážně to létá! Auto i garáž odsud vypadají jako hračky, chápeš to? Slyšíš ten tón, jako by někdo foukal na obrovskou flétnu? Řekni, že se mi to jenom nezdá!",
"neha": "Pojď ke mně, no tak, už je dobře. Nikdo ti tady neublíží, to ti slibuju. Otři si ty slzičky, ať vidím tvůj úsměv. Auto počká, v garáži je mu teplo a my máme spoustu času. Řekni mi o všem, co tě trápí. Existuje tisíc důvodů, proč je s tebou svět krásnější. Slyšíš ten tichý tón, to jen vítr hraje na staré flétny.",
"sepot": "Ticho, ať nás neuslyší. Jsou hned za dveřmi, dva, možná tři. Našlapuj opatrně, dřevěná podlaha vrže. Auto čeká v ulici za garáží. Existuje tajná chodba, vchod je za skříní. Až uslyšíš hluboký tón, půjdeme. Foukni do té svíčky a buď úplně zticha.",
"hruza": "Bože můj, co se tady stalo? Všechno je pryč, celé údolí. Ty šaty a ta žlutá čepice, to přece není možné. Auto leží v řece a uvnitř pořád hraje tichý tón rádia. Fotky shořely, zbyla jen gumová panenka. Nedívej se tou stranou, prosím tě. Něco takového nemá existovat.",
"nesmele": "Dobrý den, promiňte, že ruším, máte chviličku? Já jen, totiž, chci se na něco zeptat. Šéf říkal, že můžu přijít, ale asi je to hloupost. Telefon nikdo nebere a auto pořád stojí v garáži. Existuje nějaká možnost, že tu do zítřka zůstanu? Haló, slyšíte mě? Děkuju, to je od vás moc milé.",
"smutek": "Už se nevrátí, viď? Pořád tu mám tu žlutou čepici a fotku z jara. Říkal, že přijde, až pokvete šeřík. Dům je najednou tak prázdný a tichý. Auto stojí před garáží a nikdo v něm nesedí. Proč vůbec existuje takové ticho? Chci ještě jednou slyšet ten známý tón, jen jednou.",
"unava": "Kolik je hodin? Dvě noci beze spánku a pořád není konec. Přečti mi to ještě jednou, já už ta písmena nevidím. Káva došla, topení nefunguje a auto zase nechce chytit. Řekněme, že to zkusíme zítra. Existuje vůbec něco lepšího než měkký polštář? Ten monotónní hluk z garáže mě uspává, šéfe."}
def hlasky(t):
    """Hlásky textu; q, w, dž a dz chybí schválně, první dvě v češtině nemají vlastní zvuk a zbylé jsou vzácné."""
    t = re.sub(r"\s+", " ", re.sub(r"[^\w ]", " ", t.lower())); H = {c for c in t if c.isalpha()}
    for a, b in (("d", "ď"), ("t", "ť"), ("n", "ň")):
        if re.search(a+"[ěií]", t): H.add(b)
    if re.search("m[ě]", t): H.add("ň")
    if H & set("úů"): H |= set("úů")
    if "ch" in t: H.add("ch")
    if "ou" in t: H.add("ou")
    if "au" in t: H.add("au")
    if re.search(r"[ptkcčsšfh]ř|ch?ř|ř[ptkcčsš]|ř ", t): H.add("ř neznělé")
    if re.search(r"(^|[ aeiouyáéíóúůýěbdgvzžj])ř[aeiouyáéíóúůýěblv]", t): H.add("ř znělé")
    return H
VSE = set("abcčdďeěfghjklmnňoprřsštťuvxzžáéíóúůý")|{"ch", "ou", "au", "ř znělé", "ř neznělé"}
def chybi(t): return sorted(VSE-hlasky(t))
def vet(t): return len(re.findall(r"[.?!]+(?: |$)", t))
assert "ch" not in chybi("chleba") and "ř" in chybi("rybník") and vet("Ahoj! Jak je? Dobře.") == 3
for _n, _t in TEXTY.items(): assert not chybi(_t) and 5 <= vet(_t) <= 8, f"{_n}: chybí {chybi(_t)}, vět {vet(_t)}"
assert sorted(sum(SADY.values(), [])) == sorted(NALADY) and set(TEXTY) == {"klid", *NALADY} and not set(SADY) & set(NALADY) and set(SITUACE) == set(NALADY)
if __name__ == "__main__": print(len(TEXTY), "textů v pořádku,", {n: len(t.split()) for n, t in TEXTY.items()})
