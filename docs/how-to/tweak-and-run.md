# Zelf tweaken en lokaal spelen

Voor Mark (zijn mail van 7 december 2026: "kan ik ergens in de repo de onelines aanpassen en game
balance variabelen aanzetten? zoals damage doen on both sides? En lokaal draaien."). Twee
bestanden, geen code nodig:

| Wat | Bestand |
|---|---|
| De balance: levens, schade (beide kanten), vuursnelheid, snelheid, bereik, levenspunten per vijand en per verdieping, drops, zeldzaamheid van items, grootte van de golf, bazen, debug-knoppen | [`themes/b_helpdesk/balance.cfg`](../../themes/b_helpdesk/balance.cfg) |
| Alle teksten in NL en EN: de oneliners van elke vijand en baas, de ruzies tussen rivalen, namen, notities, computerschermen, omroepberichten, achievements, items | [`themes/b_helpdesk/text.json`](../../themes/b_helpdesk/text.json) |

Elke knop in `balance.cfg` heeft er een regel uitleg boven met de eenheid, de standaard en het
bereik. "Standaard" is de waarde in de code, waarmee de tests spelen (dezelfde seeds geven dezelfde
floors en dezelfde bot-uitkomsten). Sinds v0.6 staan er in `balance.cfg` een paar waarden bewust
anders dan de standaard: de moeilijkheid per verdieping volgens een Isaac-achtige curve (`[floor_hp]`
en `[floor_damage]`, uitleg en metingen in `docs/reference/tuning.md`). Terug naar v0.5: zet die
regels op 1.0. Sinds v0.7 (je mail van 11 dec: "tempo ligt nog te laag ... vanaf floor 2 in
principe overpowered") ook het tempo per verdieping (`[floor_speed]`, `[floor_shot_speed]`,
`[floor_fire_rate]`, `[floor_wave]`) en hoe vaak een kamer een hartje geeft (`[floor_heal]`); alles
op 1.0 is het tempo van v0.6.

## 1. Godot installeren (eenmalig)

De game draait op Godot **4.7.2-stable** (staat in [`.godot-version`](../../.godot-version)). Neem
de gewone versie, niet ".NET".

**Linux**

```bash
cd ~/Downloads
curl -LO https://github.com/godotengine/godot/releases/download/4.7.2-stable/Godot_v4.7.2-stable_linux.x86_64.zip
unzip Godot_v4.7.2-stable_linux.x86_64.zip
mkdir -p ~/.local/bin
mv Godot_v4.7.2-stable_linux.x86_64 ~/.local/bin/godot
godot --version
```

De laatste regel moet `4.7.2.stable.official.ed1daf0bf` geven. (Staat `~/.local/bin` niet in je
PATH, gebruik dan overal `~/.local/bin/godot` in plaats van `godot`.)

**Mac**

1. Download <https://github.com/godotengine/godot/releases/download/4.7.2-stable/Godot_v4.7.2-stable_macos.universal.zip>.
2. Pak uit en sleep `Godot.app` naar Programma's (Applications).
3. De eerste keer: rechtsklik op `Godot.app`, kies **Open** en dan nog eens **Open** (de app is niet
   uit de App Store, macOS vraagt het één keer).
4. Voor de terminal, eenmalig:

   ```bash
   echo 'alias godot=/Applications/Godot.app/Contents/MacOS/Godot' >> ~/.zshrc
   source ~/.zshrc
   godot --version
   ```

**Windows**

1. Download <https://github.com/godotengine/godot/releases/download/4.7.2-stable/Godot_v4.7.2-stable_win64.exe.zip>.
2. Pak uit naar `C:\Godot`. Daarin staan `Godot_v4.7.2-stable_win64.exe` (de editor) en
   `Godot_v4.7.2-stable_win64_console.exe` (voor de terminal).
3. In PowerShell, eenmalig:

   ```powershell
   Set-Alias godot C:\Godot\Godot_v4.7.2-stable_win64_console.exe
   godot --version
   ```

   (De alias geldt voor dat ene venster; voor altijd: zet de regel `Set-Alias ...` in het bestand
   dat `notepad $PROFILE` opent.)

## 2. De repo clonen (eenmalig)

```bash
gh repo clone MWest2020/roguelite
cd roguelite
godot --headless --path . --import
```

De laatste regel zet de plaatjes en lettertypes één keer klaar (een minuut). Daarna hoeft dat
niet meer, tenzij er nieuwe art bij komt (dan doet de editor het zelf, of draai de regel nog eens).
Bijwerken met de laatste stand: `git pull`.

## 3. Spelen

**In de editor (aanrader om te tweaken):**

1. Start Godot (de editor). Kies **Import**, blader naar de map `roguelite` en kies `project.godot`,
   dan **Import & Edit**. Daarna staat het project in de lijst: dubbelklik om het te openen.
2. Druk op **F5** (Mac: **Cmd+B**) of de ▶-knop rechtsboven. De game start in een eigen venster.
3. Onderin de editor staat het paneel **Output**: daar komen meldingen, bijvoorbeeld als een waarde
   in `balance.cfg` niet klopt.

**Vanaf de command line:**

```bash
godot --path .
```

Handige extra's (na `--`):

```bash
godot --path . -- --seed=TWEAKAAA
godot --path . -- --floor=8 --god
```

`--seed` speelt een vaste seed (8 tekens, handig om dezelfde run na een tweak te vergelijken),
`--floor` begint op een verdieping, `--god` maakt je onsterfelijk. In de game: **R** nieuwe seed,
**I** een willekeurig item, **F3** de debugregel, **F9** herlaadt je tweaks (zie hieronder).

## 4. Tweaken

1. Open `themes/b_helpdesk/balance.cfg` in een teksteditor (VS Code, Kladblok, TextEdit, of in Godot:
   dubbelklik het bestand in het FileSystem-paneel linksonder).
2. Verander het getal achter het `=`-teken. Een kommagetal mag met een punt (`0.5`) of een komma
   (`0,5`).
3. Sla op.
4. In de draaiende game: druk **F9**. Die leest `balance.cfg`, `text.json` en `enemies.json` opnieuw
   en begint de run opnieuw met dezelfde seed, zodat je het verschil meteen ziet. Je ziet
   "Balance en teksten herladen" in beeld. (Of: sluit de game en druk weer F5; dat werkt altijd.)
5. Klopt een waarde niet (tekst, of buiten het bereik), dan neemt de game voor die ene regel de
   standaard en meldt dat in beeld en in het Output-paneel, met het regelnummer. De rest van het
   bestand telt gewoon. De game crasht er niet van.

F9 en de `[debug]`-knoppen werken alleen lokaal (editor of `godot --path .`), nooit in de web- en
download-builds voor de testers: een vergeten `god_mode=true` komt dus niet bij hen terecht.

### Voorbeelden

**Vijanden doen de helft van de schade** (een treffer kost dan een kwart hartje). In het blok
`[damage]`:

```ini
enemy_damage_mult=0.5
```

**Jij doet dubbele schade** (op alles: schoten, explosies, familiars). Ook in `[damage]`:

```ini
player_damage_mult=2.0
```

**Bazen half zo taai.** In het blok `[enemies]`:

```ini
boss_hp_mult=0.5
```

**Eén vijand aanpakken**, bijvoorbeeld De Programmeur (`de_programmeur`) twee keer zo taai en
half zo gevaarlijk. In `[enemy_hp]` en `[enemy_damage]`:

```ini
de_programmeur=2.0
```

```ini
de_programmeur=0.5
```

**Verdieping 9 en verder zwaarder** (kwartaal 2). In `[floor_hp]`:

```ini
floor_9=1.5
```

**Verdieping 2 tot en met 8 nog sneller** (v0.7). In `[floor_speed]` de looppas van de collega's,
in `[floor_shot_speed]` en `[floor_fire_rate]` hun schoten, in `[floor_wave]` hoeveel er per kamer
komen, in `[floor_heal]` hoe vaak een kamer een hartje achterlaat (0.5 = half zo vaak):

```ini
floor_4=1.3
```

**De items om sneller te worden** (v0.7: skeelers, het bureaustoel-skateboard, het hoverboard,
deploysap, de winkelwagen). Elk item heeft een eigen blok `[item.<id>]` met zijn getallen;
`move_speed` is de snelheid (x), `inertia` hoe lang je doorglijdt (0 = meteen stil, 0.95 = lang),
`bounce` hoe hard je van een muur terugkaatst, `ram` en `knockback` hoe hard je collega's
omverrijdt en hoe ver ze vliegen, `wall_stun` hoe lang je suf bent na een muur, `alarm` na hoeveel
seconden racen het brandalarm afgaat; de deploysap en de winkelwagen hebben `seconds`, `speed`,
`fire`, `crash`, `crash_mult`, `damage`, `charges` en `rooms`. Bijvoorbeeld skeelers die minder
glijden:

```ini
[item.b_rollerblades]
inertia=0.9
```

**Testen op een diepe verdieping zonder dood te gaan, met de hitboxes in beeld.** In `[debug]`:

```ini
god_mode=true
start_floor=10
show_hitboxes=true
```

Geel is waar jouw schoten een vijand raken, rood is het lijf dat jou raakt bij aanraking
([zo ziet dat eruit](../images/tweak/show-hitboxes.png): verdieping 3, `start_floor=3`).
`one_hit_kills=true` laat elke vijand bij de eerste treffer vallen.
Deze `[debug]`-knoppen werken alleen in een debug-build (de editor, `godot --path .`), nooit in
een geëxporteerde build. Voor een preview in de browser die hoger moet beginnen: `?floor=16` achter
het adres, of `preview.cfg` (zie [polish-previews](polish-previews.md), stap 5).

**Een oneliner veranderen of toevoegen.** Open `themes/b_helpdesk/text.json` en zoek de vijand
(Ctrl+F op de naam, bijvoorbeeld `De Klant`). De oneliners staan in de lijst `BARK_DE_KLANT`, elke
regel in beide talen:

```json
{"nl": "Ik heb hier nul verstand van, los het op!", "en": "I know nothing about computers, just fix it!"},
```

- Veranderen: pas de tekst tussen de aanhalingstekens aan.
- Toevoegen: kopieer een regel en zet hem eronder. Tussen twee regels staat een komma, na de
  laatste regel van de lijst niet.
- Alleen `"nl"` schrijven werkt lokaal: een Engelse speler ziet dan de Nederlandse tekst. Voor een
  PR wil CI beide talen (een regel van de repo: NL en EN); zet er een Engelse versie bij, of
  laat het mij doen.
- Een aanhalingsteken in de tekst zelf: schrijf `\"` of gebruik `‘ ’`.
- `%d` en `%s` zijn plekken voor een getal of een naam: laat ze staan.
- Een oneliner van een vijand of baas is hoogstens 56 tekens (dan past hij in de tekstballon) en
  komt niet twee keer voor; CI controleert dat.
- Regels veranderen en oneliners toevoegen is altijd veilig. Regels **toevoegen** aan notities,
  schermen, omroepberichten of lore (wat een computer of notitie op een verdieping toont)
  verandert welke tekst een seed kiest: de seed-test in CI wordt dan rood. Dat is geen fout van
  jou; ik werk die test bij.

Een fout in `text.json` (een komma te veel of te weinig) meldt de game met het regelnummer in
het Output-paneel. Na F9 blijven dan de vorige teksten staan; start je de game met de fout erin,
dan tonen de teksten hun sleutel (`BARK_DE_KLANT_3`) tot het is opgelost. Herstel, sla op, F9.

Waar staat wat in `text.json`: per vijand (`Vijanden`), per baas (`Bazen`), de champion-groepen,
wat alle collega's roepen, per verdieping (afdeling, eigenschap, notities, schermen,
omroepberichten), de computers en notities, de kantine en NPC's, de beoordeling, de kisten, de
achievements, de items, het einde, en de spelteksten.

### Wat er niet in `balance.cfg` staat

Die getallen staan al als data in de themamap en mag je net zo goed aanpassen (F9 leest
`enemies.json` mee, de rest geldt bij een nieuwe run):

- [`enemies.json`](../../themes/b_helpdesk/enemies.json): per vijand de basis-levenspunten (`hp`),
  snelheid (`speed`), aanvallen; sinds v0.11 per aanval ook de `windup` (hoe lang de waarschuwing
  duurt voordat hij aanvalt), `interval` (hoe vaak) en per vijand een `shield` (`arc`: hoe breed,
  `turn`: hoe snel hij draait) of `behaviour` `flank` (`docs/explanation/v0.11-plan.md`);
- [`floors.json`](../../themes/b_helpdesk/floors.json) `scale`: de groei per verdieping en per
  kwartaal; per verdieping de vijanden, bazen en eigenschappen, en sinds v0.11 de `squads` (de
  vaste groepjes waar een kamer omheen gebouwd wordt);
- [`levels.json`](../../themes/b_helpdesk/levels.json): de start van een run, de xp-curve, de perks.

Wat elk getal doet en de metingen erachter: [`docs/reference/tuning.md`](../reference/tuning.md).

### Grappen live aanpassen: het tekstpaneel (F10, v0.9)

Mark, 14 dec 2026 (#66): "Misschien een developer optie maken, dat we in-game gelijk kunnen
aanpassen?" Alleen lokaal (editor of `godot --path .`), net als F9; de web- en downloadbuilds
hebben het paneel niet.

1. Druk **F10**. Het spel pauzeert en het paneel **TEKSTEN AANPASSEN** opent.
2. Typ een stuk van de tekst of de sleutel (`mulder`, `koelkast`, `BARK_DE_ZWAM`). Je ziet tot 14
   regels in de taal waarin je speelt.
3. Klik een regel (of Enter voor de bovenste). De tekst staat nu in het onderste veld.
4. Pas hem aan en druk **Enter**. Je ziet hem meteen in de game. Hij blijft bewaard in
   `text_overrides.json` in de gebruikersmap van Godot (Linux:
   `~/.local/share/godot/app_userdata/Roguelite/`, Windows: `%APPDATA%\Godot\app_userdata\Roguelite\`)
   en geldt bij de volgende start weer.
5. Klaar? **Ctrl+E** schrijft al je wijzigingen als patch naar `text_patch.json` in dezelfde map.
   Zet ze in de repo met:

   ```sh
   python3 tools/text/apply_overrides.py ~/.local/share/godot/app_userdata/Roguelite/text_patch.json
   git diff themes/b_helpdesk/text.json
   ```

   Het script verandert alleen de regels die je aanpaste (oude tekst → nieuwe tekst) en slaat een
   regel over als die in het bestand intussen anders is. **F10** sluit het paneel.

### HR-kaartjes (v0.9)

Op de HR-verdieping verschijnt in ongeveer de helft van de kamers (hooguit één per 20 s) een
HR-memo als kaartje: eerst de aanloop, een tel later de clou (#69). De teksten staan in
`text.json` onder **HR-afdeling (hr)**: `HRCARD_SETUP` en `HRCARD_PUNCH`, regel voor regel bij
elkaar (de derde aanloop hoort bij de derde clou). Uitzetten: `[humour] hr_card=false` in
`balance.cfg`.

### Personage kiezen (v0.9)

Op het eerste scherm: **1**, **2** of **3** (of tik op een naam). De keuze blijft bewaard. Lokaal
kan ook `godot --path . -- --character=3`. Wat elk personage kan staat in
`themes/b_helpdesk/theme.json` onder `characters` (stats als bij een item, `start`: de items
waarmee je begint, `random_active`: een willekeurig actief item erbij).

### Meten met de bot (optioneel)

De bot speelt de verdiepingen met jouw `balance.cfg` en zegt per verdieping hoe lang een kamer,
een champion en de baas duren:

```bash
godot --headless --path . --script res://tools/floor_probe.gd -- --seeds=3 --floors=6 --human
```

## 5. Je wijziging delen

**Als pull request (aanrader):**

```bash
git switch -c tweak/minder-schade
git add themes/b_helpdesk/balance.cfg themes/b_helpdesk/text.json
git commit -m "Balance: vijanden halve schade"
git push -u origin tweak/minder-schade
gh pr create --fill
```

CI controleert je bestanden: een typfout of een waarde buiten het bereik maakt de test
`test_balance` rood, met het regelnummer erbij. De andere tests spelen altijd de standaard-balance,
dus een tweak maakt ze niet rood. Groen? Dan:

```bash
gh pr merge --squash --delete-branch
```

**Of alleen een branch pushen** (de eerste vier regels hierboven) en mij mailen: dan maak ik de
PR en zet ik hem live.

**Of in de browser**, zonder iets te installeren: open het bestand op GitHub, klik het potlood,
pas aan, en kies onderaan **Create a new branch for this commit and start a pull request**.

**Naar de web-build voor testers.** Een gemergede tweak staat pas op
<https://roguelite-playtest.pages.dev/> na een nieuwe export en deploy. De export start je met:

```bash
gh workflow run export.yml -R MWest2020/roguelite
```

Het deployen zelf loopt vanaf de agent-host (`tools/export/deploy-web.sh`, de Cloudflare-sleutel
staat bewust niet in GitHub): mail "deploy" en ik zet hem live.

## Voor agents

- `balance.cfg` en `text.json` zijn Marks bestanden: verander er niets in zonder dat het bij zijn
  vraag hoort. Verander je een standaard in de code (`Balance.KNOBS` in `game/balance.gd`, de
  constanten in `core/`), zet dan dezelfde waarde in `balance.cfg`, anders speelt de game iets anders
  dan de tests.
- De tests spelen de standaard (`Balance.force_defaults`, `tests/run_tests.gd`);
  `--use-balance-file` laat ze `balance.cfg` spelen (met de standaardwaarden in het bestand slaagt
  alles hetzelfde). `test_balance.gd` controleert het bestand zelf.
- Hoe het werkt: `game/balance.gd` leest het bestand regel voor regel, schaalt de vijanden in
  `ThemePack` en geeft de rest aan de Core via `core/tuning.gd`. `game/string_tables.gd`
  (`install_json`) zet `text.json` om in vertaalsleutels: een lijst `KEY` wordt `KEY_0`, `KEY_1`, ...,
  een `antwoord` wordt `KEY_R0`, ...
