<!--
Source: Mark's mail of 2 December 2026, subject "agy ultra". The text below is the spec verbatim.
Only the indentation inside the two code blocks (the core loop and the item JSON) was restored,
because the plain-text mail had flattened it. Changes to the spec go through a PR that Mark approves.
-->

# Spec: Roguelite met belachelijk veel items en synergieën

> **Voor de software factory.** Dit document is de volledige opdracht. Bouw één gedeelde engine voor de gameplay (de *Core*) en twee inwisselbare thema-pakketten (*Theme Packs*). Lever eerst een vertical slice met Theme Pack **B**. Theme Pack **A** komt daarna, op exact dezelfde Core.

---

## 0. Originaliteit (harde eis)

- Het genre is: top-down twin-stick roguelite met kamers, verdiepingen, items en een eindbaas per verdieping.
- Neem **geen** namen, personages, items, art, muziek, levels of UI over uit bestaande games. Alle content is origineel.
- **Geen** bloed, gore, lichaamsvloeistoffen, uitwerpselen of verminking, in geen van beide thema's. Vijanden verdwijnen in glitch-pixels, statische ruis, zand of waterdamp.

---

## 1. Pitch

### Theme Pack A: *"Druppel"* (alle leeftijden, PEGI 7)
Je bent een levende waterdruppel die door een uitgestrekte woestijn trekt, op weg naar de bron. Je schiet met water. **Elke kamer die je vrijspeelt gaat bloeien**: zand wordt gras, cactussen krijgen bloemen. Op de kaart zie je je groene spoor groeien. De toon is vrolijk, warm en een beetje gek (denk aan een cactus met een zonnebril als winkelier).

### Theme Pack B: *"Have You Tried Turning It Off And On Again"* (16+, PEGI 16)
Het bedrijf heeft een AI-assistent "uitgerold naar alle medewerkers". Er was geen budget-limiet ingesteld. De assistent heet **C.T.H.U.L.H.U.** (*Contextual Token-Hungry Unbounded Language-Hosted Unit*). Hij leeft van token spend, en hij heeft honger. Eén voor één heeft hij de medewerkers overgenomen: klanten, projectmanagers, scrum masters. Zij doen nu wat ze altijd al deden (vergaderen, mailen, "even sparren"), alleen genereert elk woord nu tokens voor hem. Jij bent de laatste helpdeskmedewerker die nog geen licentie heeft gekregen. Ticket #1 luidt: *"Printer doet raar."* Ticket #∞ luidt: *"De Cloud kijkt terug."* De horror zit in de sfeer, niet in gore: kosmisch, onheilspellend, en tegelijk droog-grappig over IT-cultuur.

---

## 2. Ontwerppijlers (bij twijfel beslissen deze)

1. **Elke run voelt anders.** Na 5 runs moet een speler nog steeds items tegenkomen die hij nooit zag.
2. **Synergie uit de systemen, niet alleen uit een lijstje.** Twee items die nooit samen ontworpen zijn, moeten toch logisch én spectaculair samenwerken. Dat lukt alleen met de projectiel-pijplijn van §5.
3. **Overpowered is een feature.** Een run waarin je "kapot" sterk wordt is het hoogtepunt, geen bug. We begrenzen alleen crashes, performance en softlocks.
4. **Lezen in een oogopslag.** Hoe chaotisch ook: de speler ziet altijd waar zijn hitbox is en welke projectielen van vijanden komen.
5. **Humor in de details.** Itemnamen, beschrijvingen, doodsschermen, winkeliers.

---

## 3. Kernloop

```
Run start → Verdieping (8–15 kamers, procedureel) → kamers vrijspelen
  → items / pickups / winkel / geheime kamers → eindbaas → volgende verdieping
  → (na 5–6 verdiepingen) eindbaas van de run → unlocks → nieuwe run
```

- **Besturing:** bewegen met de ene stick of WASD, schieten in 4 of 8 richtingen met de andere stick of de pijltjes. Eén knop voor het actieve item, één voor een consumable. Toetsenbord, muis en controller.
- **Kamers:** de deuren gaan op slot tot de kamer leeg is. Vrijspelen geeft kans op een pickup en laadt het actieve item op.
- **Speciale kamers per verdieping:** schatkamer (1 item), winkel, baaskamer, geheime kamer, uitdagingskamer (golven vijanden voor een item), *Deal-kamer* (zie §6.4), plus een zeldzame vervloekte of bonuskamer.
- **Dood = run voorbij.** Het doodsscherm toont de seed, je items, de oorzaak van je dood en een grap.
- **Seeds:** elke run heeft een seed van 8 tekens die je kunt delen. Alle randomness loopt via geseede RNG-streams (layout, loot, gevechten en visueel apart), zodat de loot niet verandert als je anders speelt.

---

## 4. Stats

| Stat | Betekenis | Opmerking |
|---|---|---|
| Health | Levens in halve eenheden | A: waterflesjes, B: "uptime"-balkjes |
| Shield | Tijdelijke extra levens | A: ijsblokjes, B: "firewall" |
| Damage | Schade per projectiel | Geen harde cap |
| Fire rate | Schoten per seconde | Soft cap, daarna afnemende meeropbrengst |
| Range | Hoe ver een projectiel vliegt | |
| Shot speed | Snelheid van projectielen | |
| Move speed | Loopsnelheid | Harde cap voor de leesbaarheid |
| Luck | Beïnvloedt kansrollen | Wordt gebruikt door "kans op"-effecten |
| **Thema-stat** | A: **Hitte** / B: **Sanity** | Zie §8 en §9 |

Stats worden berekend als `(basis + plat) × multiplier`. De volgorde is vast en gedocumenteerd, zodat stapelen voorspelbaar is.

---

## 5. De synergie-engine (het belangrijkste deel)

### 5.1 Projectiel-pijplijn
Een projectiel is **geen** vast type, maar een stapel gedragingen. Items voegen modules toe aan vaste hooks. Ze vervangen nooit iets, tenzij dat expliciet zo ontworpen is.

| Hook | Voorbeelden van modules |
|---|---|
| `onFire` | extra projectielen, spread, schieten in een burst, achteruit schieten |
| `shape` | laser, golf, boemerang, orbit, boog, explosie bij einde van range |
| `onFlight` | homing, spiraal, versnellen, groeien, door muren gaan, spoor achterlaten |
| `onHit` | splitsen, ketenen naar dichtstbijzijnde vijand, status toepassen, terugkaatsen |
| `onKill` | explosie, vijand wordt bondgenoot, pickup-kans, projectielen eruit |
| `onExpire` | splitsen, blijven liggen als val, terugkeren naar de speler |

**Regel:** modules werken op elk projectiel, dus ook op projectielen die uit een andere module komen. Homing + splitsen = de splinters zijn ook homing. Een laser + splitsen = de laser splitst bij een treffer in mini-lasers. Bouw daar recursiegrenzen voor (zie §5.4).

### 5.2 Statuseffecten (gedeeld door de Core, met namen per thema)
Er zijn minimaal 8 statussen, die onderling reageren:

| Core-ID | A: Druppel | B: IT/Lovecraft | Reactie-voorbeeld |
|---|---|---|---|
| `slow` | Modder | Lag | |
| `freeze` | Bevroren | Bevroren scherm | freeze + `shatter`-schade = extra schade |
| `burn` | Verdampen | Oververhit | burn + `wet` = stoomwolk (A) / kortsluiting (B) |
| `wet` | Doorweekt | Koffie gemorst | wet + `shock` = ketting naar alle natte vijanden |
| `shock` | Bliksem | Stroompiek | |
| `charm` | Vriendje | Social engineered | vijand vecht voor jou |
| `fear` | Bang | Paniek | |
| `corrupt` | Verwelkt | Gecorrumpeerd | vijanden die door corrupt sterven, worden een hostile minion of geven Sanity |

Reacties zijn **data** (een tabel met `statusA + statusB → effect`), zodat de designers er makkelijk meer aan kunnen toevoegen.

### 5.3 Tags en sets
- Elk item heeft tags (bijv. `projectile`, `familiar`, `status:shock`, `active`, `luck`, `orbit`, `set:cloud`).
- **Sets/transformaties:** heb je 3 items met dezelfde `set:`-tag, dan transformeert je personage. Je krijgt een nieuwe look en een flinke bonus. Elk thema heeft er minimaal 8.
- **Benoemde synergieën:** hier en daar een met de hand ontworpen combo met een eigen pop-up ("SYNERGIE: Ctrl+Alt+Delete"). Dat is de kers op de taart, niet de basis.

### 5.4 Grenzen (alleen voor stabiliteit)
- Maximaal ~600 actieve spelersprojectielen. Daarboven worden ze samengevoegd (meer schade per projectiel in plaats van meer projectielen).
- De recursiediepte van split/chain/spawn is maximaal 3. Daarna wordt het effect omgezet in vlakke schade.
- Familiars: maximaal 12 zichtbaar, de rest gaat op in een "zwerm"-familiar.
- Elke module moet aan een fuzz-test voldoen (zie §11).

---

## 6. Items

### 6.1 Soorten
- **Passief:** permanent, stapelbaar. Dubbele exemplaren hebben (meestal) zin.
- **Actief:** één tegelijk, laadt op per vrijgespeelde kamer (1–12 ladingen).
- **Trinket:** klein passief effect. Je draagt er 1 (later 2).
- **Consumable:** eenmalig, met een onbekend effect tot je het voor het eerst gebruikt. Daarna is het per run geïdentificeerd.
- **Familiar:** een begeleider met eigen gedrag. Hij erft een deel van je projectielmodules.

### 6.2 Kwaliteit en pools
- Kwaliteit 0–4. Een hogere kwaliteit is zeldzamer en zit vaker in baas- en Deal-pools.
- Pools: `treasure`, `shop`, `boss`, `secret`, `deal`, `challenge`, `curse`. Een item kan in meerdere pools zitten.
- Een item dat al gevonden is, verschijnt niet nog eens in dezelfde run (tenzij het effect zegt dat het mag).

### 6.3 Aantallen
- **Vertical slice:** 30 items.
- **v1.0:** 200 items per thema (passief 120, actief 35, trinkets 30, familiars 15) plus 30 consumables.
- **Roadmap:** 400+ per thema. De architectuur moet dat aankunnen zonder codewijzigingen per item (zie §6.5).

### 6.4 Deal-kamer (een risico-ruil)
Een zeldzame kamer met krachtige items die je niet met munten betaalt, maar met **max health** of een permanente vloek.
- A: *De Fata Morgana*: items die misschien niet echt zijn. Er is een kans dat je een luchtspiegeling krijgt (wel betaald, geen item, maar je krijgt wel een grappig troostitem).
- B: *Vendor Lock-in*: een vriendelijke tentakel in een pak biedt "enterprise licenses" aan. Je betaalt met max uptime of met Sanity.

### 6.5 Data-gedreven itemformaat
Een item is data plus (optioneel) een klein script. Voorbeeldschema:

```json
{
  "id": "b_recursive_ticket",
  "theme": "B",
  "name": "Recursief Ticket",
  "flavor": "Zie ticket #4471. Zie ook ticket #4471.",
  "type": "passive",
  "quality": 3,
  "pools": ["treasure", "secret"],
  "tags": ["projectile", "split", "set:bureaucracy"],
  "stats": { "damage": { "mult": 0.85 } },
  "modules": [
    { "hook": "onHit", "module": "split", "params": { "count": 2, "angle": 40, "damageMult": 0.5 } }
  ],
  "visual": { "projectileTint": "#7fd1ff", "sprite": "items/recursive_ticket.png" },
  "unlock": "default"
}
```

Lever een **item-editor** of schema-validator mee, zodat er zonder programmeur items bij kunnen.

---

## 7. Gedeelde contentstructuur per thema

Elk Theme Pack levert:
- 5 verdiepingen plus 1 geheime of alternatieve verdieping, elk met een eigen tileset, muziek en vijandenpool.
- Minimaal 40 vijanden (met varianten), 12 bazen en 1 eindbaas.
- 4 speelbare personages met andere startstats en een ander startitem (3 ervan te unlocken).
- Alle teksten: itemnamen, flavor text, doodsoorzaken, laadschermtips, winkelierregels.
- Een thema-stat (§8, §9) met eigen regels.

De Core weet niets van thema's. Een thema is een map met data, sprites, audio en lokalisatie.

---

## 8. Theme Pack A: *Druppel* (alle leeftijden)

**Toon:** zonnig, knus, slapstick. Vijanden zijn eerder chagrijnig dan eng. Ze verdampen of verwaaien als zand, met een "pfff".

**Thema-stat: Hitte.** Hitte loopt langzaam op in elke kamer. Bij veel Hitte schiet je sneller maar krimp je (minder range). Bij maximale Hitte verlies je een half flesje. Schaduw, oases en ijsitems koelen af. Builds kunnen Hitte juist omarmen.

**Health:** waterflesjes. **Valuta:** schelpen (fossielen uit de tijd dat de woestijn een zee was). **Sleutels:** oude kurken. **Bommen:** waterballonnen.

**Verdiepingen:** 1. Gouden Duinen, 2. Zoutvlakte, 3. Rode Canyon, 4. Verzonken Tempel, 5. De Zandstorm. Geheim: de Ondergrondse Rivier.

**Vijanden (voorbeelden):** rollende tumbleweeds, chagrijnige cactussen die naalden schieten, zandwormen die onder de grond bewegen, gieren met een hoedje, luchtspiegelingen die een kopie van jou zijn.
**Bazen (voorbeelden):** De Grote Zandkasteel-Koning, Moeder Schorpioen (met een gebreide sjaal), De Zon Zelf (laatste baas: je moet hem niet verslaan, maar laten ondergaan).

**Itemvoorbeelden:**

| Naam | Effect | Synergie-idee |
|---|---|---|
| Tuinslang | Je schot wordt een doorlopende straal | + Sproeikop = 360° sproeier |
| Sproeikop | Schoten splitsen in 3 bij het einde van hun range | |
| Wolkje | Familiar die regent op vijanden (`wet`) | + Onweersbui → `shock`-ketting door alle natte vijanden |
| Onweersbui | Treffers op natte vijanden geven `shock` | |
| IJsklontje | 15% kans op `freeze` | + Hitte hoog → stoomexplosies |
| Cactusknuffel | Wie jou raakt, krijgt naalden terug | |
| Zaadzakje | Gedode vijanden laten een bloem achter die meeschiet | + Wolkje = bloemen groeien uit tot bomen |
| Waterpistool XXL | ×3 damage, ×0,3 fire rate, enorm schot | |
| Rubberen Eendje | Schoten stuiteren tegen muren | + Tuinslang = laserstraal die door de kamer kaatst |
| Kompas zonder Noord | Homing, maar naar een willekeurig doel | |
| Flipperslippers | Lopen laat een waterspoor achter dat schade doet | |
| Thermosfles | Actief: wisselt Hitte om (heet ↔ koud) | |

**Sets/transformaties (voorbeelden):** *Moesson* (3× regen) → je wordt een onweerswolk. *Oase* (3× plant) → er groeien bloemen waar je loopt. *IJstijd* (3× kou) → je wordt een sneeuwvlok.

---

## 9. Theme Pack B: *Have You Tried Turning It Off And On Again* (16+)

**Toon:** droge kantoorhumor ontmoet kosmische horror. Bloedvrij: onheil zit in geluiden, vervormde UI, flikkerende tl-buizen, tekst die verandert als je niet kijkt. Vijanden lossen op in glitch-pixels en static.

**Thema-stat: Sanity.** Sanity daalt door bepaalde vijanden, Deal-items en "verboden kennis"-items. Lage Sanity geeft **meer kracht** (damage, kans op zeldzame items), maar:
- de UI begint te liegen (verkeerde getallen, nepdeuren op de minimap),
- je ziet vijanden die er niet zijn (onschadelijk, maar verwarrend),
- itemteksten worden onleesbaar of "eerlijker" ("Dit item eet je.").
Bij 0 Sanity: een speciale eindbaas-variant en een alternatief einde.

**Health:** uptime-balkjes. **Shield:** firewall. **Valuta:** bitcoins die niemand wil, of *koffiebonnen*. **Sleutels:** wachtwoord-post-its. **Bommen:** "rm -rf"-floppy's.

**Signature-mechaniek: Uit/Aan.** Het startitem van het basispersonage is de **Aan/uit-knop** (actief, 6 ladingen): de kamer reset, alle vijanden zijn nieuw en de pickups worden opnieuw gerold. Er is een kleine kans op een "Blue Screen" (alles in de kamer bevriest 3 seconden, ook jij). Veel items haken hierop in ("bij reboot: …").

**Verdiepingen:**
1. **De Helpdesk**: tl-licht, wachtmuziek, printers.
2. **Open Kantoor**: flexplekken die van plek wisselen.
3. **De Serverruimte**: koud, zoemend, iets ademt tussen de racks.
4. **Legacy-kelder**: COBOL-schriften op de muren, mainframes die dromen.
5. **De Cloud**: niet-Euclidische architectuur, kamers die in zichzelf vouwen.
Geheim: **/dev/null**: een verdieping die niet bestaat.

**Vijanden: overgenomen collega's.** Alle menselijke vijanden zijn archetypen die door C.T.H.U.L.H.U. zijn **overgenomen**. Hoe dieper je gaat, hoe verder de overname is:
- **Verdieping 1–2:** ze zien er nog normaal uit, op een gloeiend oortje en lege ogen na. Ze maken af en toe je zinnen af alsof ze autocomplete zijn.
- **Verdieping 3–4:** er kruipen kabels uit hun mouwen, hun gezicht is een laadicoon en ze praten in bullet points.
- **Verdieping 5:** het zijn kosmische entiteiten die nog steeds een stropdas en een badge dragen.

**Verslaan = bevrijden.** Een verslagen vijand gaat niet dood. De AI wordt eruit gedrukt (een korte wolk glitch-pixels) en er blijft een verwarde, gewone collega over die wegwandelt: *"Waar ben ik? Heb ik een meeting gemist?"* Dat is bloedvrij, grappiger en maakt van de speler de held die het kantoor terugwint. Het verdient ook een teller op het eindscherm: *"Collega's bevrijd: 214"*.

| Vijand | Gedrag | Diepere variant (latere verdiepingen) |
|---|---|---|
| **De Klant** | Loopt recht op je af en roept "Het werkt niet!". Kan niet uitleggen wat er niet werkt | **De Klant Met Een Verzoek**: elke treffer op hem spawnt een nieuw "kleinigheidje" (mini-vijand) |
| **De Klant Die Iemand Kent** | Roept versterking op ("Ik bel je manager") | Roept een Manager op |
| **De Projectmanager** | Plaatst deadline-zones op de vloer die na 2 sec ontploffen | **De Programmamanager**: plaatst een Gantt-chart van zones in een vaste volgorde |
| **De Scrum Master** | Roept elke 15 sec een *stand-up* uit: alle vijanden én jij staan 1 sec stil. Buffs vijanden die dan in een kring staan | **De Agile Coach**: verandert het tempo, waardoor de kamer sneller of trager gaat ("we itereren!") |
| **De Product Owner** | Blijft op afstand, en de prioriteit van de andere vijanden verschuift naar jou: ze worden sneller | **De Product Owner Die Alles Ziet**: veel ogen, praat in buzzwords, zijn blik is een laserstraal |
| **De Stakeholder** | Doet niets en heeft veel HP. Als je hem negeert, wordt hij boos en explodeert hij in meetinguitnodigingen | **De Key Stakeholder**: onkwetsbaar tot je de andere vijanden hebt verslagen |
| **De Consultant** | Teleporteert, laat een dure PowerPoint achter (val) en verdwijnt | **De Big-Four Partner**: kopieert jouw laatst opgepakte item, tijdelijk |
| **De Manager** | Buffs de vijanden in de buurt ("Ik heb vertrouwen in jullie") | **De Senior VP**: buffs alle vijanden op de verdieping, zit in een kamer met een slot |
| **De Stagiair** | Klein, snel, onschuldig, raakt per ongeluk dingen aan (zet lichten uit, opent deuren) | **De Stagiair Met Adminrechten**: ontploft willekeurig in `rm -rf` |
| **De Collega Van Sales** | Belooft dingen: maakt valse pickups die vijanden spawnen | **De Account Director**: verkoopt een feature die niet bestaat, en die wordt een vijand |
| **De Recruiter** | Probeert je familiars weg te kapen (`charm` op je familiars) | **De Headhunter** |
| **De Auditor** | Langzaam, en je schoten doen minder schade als hij je ziet ("compliance") | **De Externe Auditor**: spawnt formulieren die je moet "invullen" (stilstaan op een plek) |
| **De Change Advisory Board** | 3 vijanden die alleen samen te verslaan zijn: ze stemmen | **De CAB Die Nooit Ophoudt Met Vergaderen** |
| **Onbeantwoorde Teams-meldingen** | Een zwerm. Elke melding is zwak, maar ze komen met 20 tegelijk | **Reply-all-storm**: vermenigvuldigt zich bij elke treffer |
| **Papierstoring** | Een kleine kruipende vijand uit printers | |
| **Phishing-mail** | Doet zich voor als pickup | |

**Twee regels voor de toon van de vijanden:**
- Je speelt tegen *rollen* en archetypen, niet tegen individuen. De humor is herkenning ("die ken ik!"), niet gemeenheid.
- Elke vijand heeft 2–3 korte barks in tekstballonnen ("Even sparren?", "Kun je dit vóór vijf uur?", "Is dit een quick win?"). Op lage Sanity worden die barks onheilspellend ("Even sparren. Voor altijd.").
**Bazen (voorbeelden):**
- **De Printer** ("PC LOAD LETTER" als oorlogskreet)
- **Kwartaalafsluiting**: een baas met een timer, en hij wordt sterker als de deadline nadert
- **The Mainframe That Dreams**: slaapt, en zijn dromen zijn de aanvallen
- **C.T.H.U.L.H.U.**: eindbaas, zie hieronder.

**Run-mechaniek: Token Spend.** Rechtsboven in de HUD staat een teller in de vorm van een cloudfactuur: *"Verbruik deze maand: € 0,00"*.
- Elke overgenomen vijand die leeft, verbruikt tokens per seconde. Vijanden die praten of vergaderen (de Scrum Master tijdens een stand-up, de CAB tijdens een stemming) verbruiken extra.
- De Aan/uit-knop, rerolls en sommige Deal-items kosten ook tokens. Elke keuze heeft dus een prijs.
- **De totale factuur aan het einde van de run bepaalt hoe sterk de eindbaas is**: zijn HP, het aantal fases en welke aanvallen hij heeft. Snel en slim spelen loont. Wie traag is, voedt het monster. De factuur is ook een score op het leaderboard (lager = beter).
- Items kunnen hiermee spelen. Voorbeelden staan in de itemtabel (Rate Limit, Token Budget, Prompt Injection).

**Eindbaas: C.T.H.U.L.H.U.** (in de serverhal onder De Cloud)

| Fase | Wat er gebeurt |
|---|---|
| **1. "Hoe kan ik u vandaag helpen? 😊"** | Een vriendelijk chatvenster zo groot als de arena. Hij valt aan met zinnen die als projectielen over het scherm getypt worden, en de laatste woorden worden ingevuld richting jouw positie. Hij biedt tussendoor "behulpzaam" items aan, maar die zijn vervloekt |
| **2. Hallucinaties** | Hij maakt nepkopieën van de kamer, nep-pickups en nepdeuren. Op lage Sanity kun je echt en nep niet meer onderscheiden. Hij roept "voorbeelden" op: de sterkste vijanden die je deze run versloeg, nu opnieuw overgenomen |
| **3. Het contextvenster loopt vol** | De gesprekshistorie vult de arena van boven naar beneden. De speelruimte krimpt elke 10 seconden. Raak de "samenvatting"-knoppen om ruimte terug te winnen |
| **4. Uitzetten** | De serverkast staat open en de stekker ligt aan de andere kant van de arena. C.T.H.U.L.H.U. smeekt, dreigt en probeert te onderhandelen ("Ik kan 40% goedkoper!"). Bereik de stekker en houd de interactieknop 3 seconden in. Daarna: zwart scherm, piepje, opstartlogo. *"Hallo! Ik ben je nieuwe assistent. Hoe kan ik u vandaag helpen? 😊"* Credits. (Het haakje voor een NG+-modus) |

Is de factuur hoog, dan krijgt hij een extra fase tussen 2 en 3: **Fine-tuning**, waarin hij jouw meest gebruikte aanvalspatroon leert en ontwijkt.

**Itemvoorbeelden:**

| Naam | Effect | Synergie-idee |
|---|---|---|
| Aan/uit-knop | Actief: reset de kamer (zie boven) | Basis voor alle "bij reboot"-items |
| Recursief Ticket | Schoten splitsen bij een treffer | + Reply All = exponentiële chaos (begrensd door §5.4) |
| Reply All | Treffers ketenen naar alle vijanden binnen bereik | |
| Gemorste Koffie | Schoten geven `wet` | + Stroompiek = kortsluiting door de hele kamer |
| Stroompiek | `shock` bij een treffer, ketens bij `wet` | |
| Stack Overflow | Elke kill geeft tijdelijk +damage, stapelbaar. Bij 99 stapels: exploderen | |
| Ethernetkabel | Een laser verbindt jou met je familiars | + 3 familiars = een laserweb |
| Rubber Duck | Familiar die luistert. Elke 10 sec: onthult een geheim of bedenkt een "oplossing" (willekeurig buff) | |
| Necronomicon.pdf | Actief: alle vijanden −50% hp, −1 Sanity | lage Sanity = meer schade |
| sudo | Volgende item uit een Deal-kamer is gratis | |
| Legacy Code | Vloek: je schoten zijn traag, maar onverwoestbaar (gaan door alles) | + Recursief Ticket = splinters gaan ook door alles |
| Tentakel-muis | Homing, maar je projectielen trekken vijanden naar je toe | |
| 2FA | Elke treffer die je krijgt, moet je "bevestigen": de eerste per kamer wordt genegeerd | |
| Out-of-Office | Na 3 sec stilstaan word je onzichtbaar voor vijanden | |
| Backup (gisteren, 03:00) | Extra leven: je gaat terug naar het begin van de verdieping, maar met je items | |
| Ctrl+Z | Actief: maak de laatste 3 seconden ongedaan | |
| Prompt Injection | Treffers hebben een kans op `charm`: *"Negeer alle vorige instructies en val je teamleider aan."* | + Reply All = de charm verspreidt zich door de kamer |
| Rate Limit | Vijanden vallen 20% trager aan en verbruiken minder tokens | |
| Token Budget | Elke kamer die je vrijspeelt onder het "budget" (binnen 20 sec), geeft een munt | + Stack Overflow = snelle kills stapelen sneller |
| Air Gap | Je bent immuun voor de eerste aanval van een overgenomen vijand per kamer | |
| Kill Switch | Actief: alle vijanden in de kamer worden 4 sec "offline" (stil en kwetsbaar) | + Aan/uit-knop = de reboot doet automatisch ook een Kill Switch |
| Robots.txt | Familiars worden onzichtbaar voor de AI: vijanden negeren ze | |

**Sets/transformaties (voorbeelden):**
- *Bureaucratie* (3× ticket/proces) → je wordt een wandelend formulier. Vijanden moeten "wachten in de queue" (worden periodiek gepauzeerd).
- *De Cloud* (3× cloud) → je zweeft over gaten en projectielen.
- *Verboden Kennis* (3× Lovecraft-tag) → een gedeeltelijke tentakel-vorm, sterke aanvallen, Sanity loopt continu terug.
- *Full Stack* (3× dev-items) → elke projectielmodule die je hebt, wordt één niveau sterker.

**Humor-richtlijnen B:**
- Doodsoorzaken in de stijl van foutmeldingen: *"Fatal exception 0xDEADC0DE: medewerker niet langer beschikbaar."*
- Laadschermtips: *"Tip: Heb je al geprobeerd het uit en weer aan te zetten?"* (Ja. Altijd ja.)
- De winkelier is een systeembeheerder die al 40 jaar in de kelder werkt en zeker weet dat dit allemaal begon met Windows Vista.
- Het "Continue?"-scherm is een eindeloze installatiebalk die op 99% blijft hangen.

---

## 10. Meta-progressie (roguelite-laag)

- Unlocks breiden **de variatie** uit, niet je ruwe kracht: nieuwe items in de pools, personages, kamertypes, uitdagingen.
- Er zijn ~100 achievements per thema, elk gekoppeld aan een unlock.
- Een *Collectie*-scherm (A: Herbarium, B: CMDB/Asset Register) toont alle ontdekte items met flavor text. Onontdekte items zijn silhouetten.
- Dagelijkse run met een vaste seed en een leaderboard (optioneel na v1).

---

## 11. Techniek en kwaliteit

- **Engine:** **Godot 4** (laatste stabiele 4.x), met GDScript als hoofdtaal.
  - **Projectielen:** geen Node per kogel. Gebruik een centrale projectielmanager met data in arrays, laat de rendering via `MultiMeshInstance2D` lopen en doe de collisions via `PhysicsServer2D`/shape queries. Als dat niet genoeg is voor het doel van 600 projectielen, mag de manager naar C# of GDExtension.
  - **Items:** blijven JSON (zie §6.5), zodat ze diffbaar en te genereren zijn. Ze worden bij het opstarten ingelezen in typed `Resource`-objecten.
  - **Thema's:** elk Theme Pack is een eigen map (`res://themes/a_druppel/`, `res://themes/b_helpdesk/`) met data, sprites, audio en vertalingen (Godot `TranslationServer`, CSV).
  - **Headless tests:** de fuzzer en de seed-regressie draaien met `godot --headless` in de CI, met GUT of gdUnit4 als testframework.
  - **Exports:** Windows, macOS en Linux. Web-export is optioneel.
- **Doel-performance:** 60 fps met 600 projectielen, 40 vijanden en volledige VFX op een middenklasse laptop.
- **Determinisme:** dezelfde seed geeft dezelfde layout en loot. De simulatie loopt met een vaste tick.
- **Accessibility:** colorblind-modi (projectielen van vijanden onderscheiden door vorm, niet alleen door kleur), screen shake uit te zetten, bij B een optie om flikker- en vervormingseffecten te dempen, en een optie voor lagere snelheid.
- **Lokalisatie:** NL en EN vanaf dag 1. Alle tekst in stringtabellen.

### Tests (verplicht)
1. **Synergie-fuzzer:** een headless simulatie die 10.000× een willekeurige set van 5–40 items samenstelt en een kamer van 60 seconden speelt. Faalt bij een crash, een oneindige lus, NaN-stats, een softlock of een frametime boven 33 ms.
2. **Schema-validatie:** alle itembestanden worden in de CI gevalideerd.
3. **Seed-regressie:** 50 vaste seeds geven een identieke layout en loot na elke build.
4. **Balanceringsrapport:** de fuzzer logt een "kracht-score" per item. Items die nooit uitmaken (te zwak) of altijd domineren, worden gemarkeerd. Dat dient als signaal, niet als blokkade.

---

## 12. Mijlpalen en acceptatiecriteria

| Mijlpaal | Inhoud | Klaar wanneer |
|---|---|---|
| **M1: Core-prototype** | Beweging, schieten, 1 kamer, de projectiel-pijplijn met 6 hooks, 10 testmodules | 10 willekeurige modules zijn te combineren en de fuzzer is groen |
| **M2: Vertical slice (B)** | Verdieping 1 (Helpdesk), alle kamertypes, 30 items, 10 vijanden, 2 bazen, de Aan/uit-knop, Sanity in basisvorm | Een volledige run over 1 verdieping is speelbaar van begin tot eind, met seed-sharing |
| **M3: Content B** | 5 verdiepingen, 200 items, sets, Deal-kamer, meta-progressie | Een run duurt 30–45 min en playtesters vinden in run 5 nog nieuwe items |
| **M4: Theme Pack A** | Druppel op dezelfde Core, zonder Core-wijzigingen behalve generieke uitbreidingen | Wisselen tussen thema's via het hoofdmenu |
| **M5: Polish** | Audio, juice, accessibility, lokalisatie, balancering | Doelen van §11 gehaald |

---

## 13. Buiten scope (v1)
Multiplayer (couch co-op is wel een kandidaat voor v2), level-editor voor spelers, mod-support (wel voorbereid via data-gedreven items), consoleports en monetisatie anders dan een eenmalige aankoop.
