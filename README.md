# Command & Conquer: Tiberian Fallout

Fan-Spiel im Browser auf Basis von *Command & Conquer: Tiberian Sun* – Nuxt 4 + Three.js.

Es werden keine Original-Spieldateien mitgeliefert. Auf der Startseite lädt der Browser
die seit 2010 kostenlosen Original-CDs (ZIP-Archive von cnc-comm.com) direkt herunter und
entpackt die Spielarchive noch während des Downloads – ohne Installation, auf jedem
Betriebssystem. Alternativ lässt sich eine vorhandene Installation bzw. ein CD-Image
importieren. Die Dateien landen im Origin Private File System (OPFS) des Browsers.

Weil der Mirror keine CORS-Header sendet, leitet die Server-Route
`server/api/game-data/[disc].get.ts` die Anfragen (inkl. Range-Header) nur durch;
auf dem Server wird nichts gespeichert. Die App braucht deshalb einen Node-Server
(`pnpm build && node .output/server/index.mjs`), ein rein statisches Hosting reicht nicht.

```bash
pnpm install
pnpm dev        # http://localhost:3000
pnpm test       # Unit-Tests der Dateiformate
pnpm typecheck

# optionale Tests mit echten Daten bzw. gegen einen laufenden Dev-Server
TS_DATA=/pfad/zu/mix-dateien pnpm test
E2E_BASE=http://localhost:3000 pnpm test
```

## Aufbau

| Pfad | Inhalt |
| --- | --- |
| `app/lib/formats/` | Westwood-Dateiformate: MIX (inkl. Blowfish/RSA-Header), AUD (IMA ADPCM), INI, ISO 9660 (auch als Stream) |
| `app/lib/download/` | Liest einzelne Einträge aus entfernten ZIP-Dateien per HTTP-Range |
| `shared/game-discs.ts` | Katalog der Freeware-CDs und welche Archive daraus übernommen werden |
| `app/lib/storage/` | Persistenter Speicher für importierte Dateien (OPFS, Fallback im Speicher) |
| `app/lib/game/` | Spiellogik auf Basis der Assets (aktuell: Soundtrack aus `SCORES.MIX`) |
| `app/lib/menu/` | Startanimation vor dem Hauptmenü: lädt das Blender-Modell, ergänzt Hologramm, Lichtblitz und Low-Fi-Look, spielt Original-Sound und Menümusik `INTRO.AUD` |
| `blender/` | `startup_menu.py` baut Modelle, prozedurale Shader und Animation der Startanimation auf, backt die Shader in Texturen und exportiert `public/models/startup-menu.glb`; `startup_menu.blend` ist die Arbeitsdatei |
| `blender/GAPILE.py` | GDI-Kaserne: Modell, Tarnmuster-Shader (gebacken), Fahne mit GDI-Logo, Clips `Build` (Aufbau, einmalig) und `Idle` (Fahne im Wind, Blinklichter) → `public/models/GAPILE.glb`. Neu bauen: `Blender -b --factory-startup --python blender/GAPILE.py` (ca. 10 s) |
| `blender/GAPOWR.py` | GDI-Kraftwerk: Kühlturm im Streben-Kranz mit vier Lichtebenen (blinken von unten nach oben, oben rot), drei runde Turbinenplätze mit je vier Löchern (Knoten `TurbineSlot1…3`), Clips `Build` und `Idle` → `public/models/GAPOWR.glb`. Neu bauen: `Blender -b --factory-startup --python blender/GAPOWR.py` |
| `blender/GAPOWRUP.py` | Turbine (Ausbau des Kraftwerks): drei gestufte Ringe mit angestellten Schaufeln, Messingkern mit leuchtenden Fenstern, wird mit `Battlefield.addUpgrade` auf den nächsten freien Platz montiert; Clips `Build` und `Idle` (die ganze Turbine über dem Fuß dreht sich) → `public/models/GAPOWRUP.glb`. Neu bauen: `Blender -b --factory-startup --python blender/GAPOWRUP.py` |
| `blender/DSHP.py` | GDI-Dropship aus zwei Teilen nach `help/buildings/GDI/DSHP/img_1-3.png` (rund 4,8 × 2,5 Felder): oben das Flugzeug (schlanker Rumpf mit tiefer runder Nase, Kanzel, Scheinwerfer, Emblem, Heckausleger; vier Triebwerksgondeln an langen Tragarmen weit vom Rumpf, vorderes und hinteres Paar mit Abstand), darunter eingeklinkt der Frachtbehälter (flach-sechseckiger Querschnitt, Lamellen-Mittelteil, Emblem und „CP 034“, Heckrampe; fasst Fahrzeuge bis MCV-Größe); Tarnmuster; Clips `Fly`, `Land`, `Landed`, `TakeOff`, `Crash`, `Lights` (Flughöhe in den Clips, Knoten `CargoExit`) → `public/models/DSHP.glb`. Neu bauen: `Blender -b --factory-startup --python blender/DSHP.py` |
| `app/lib/game/dropship.ts` | Dropship im Spiel: fliegt ein, landet, entlädt über die Rampe, startet und fliegt ab; `crash()` lässt es abstürzen (`Battlefield.addDropship`); `onSound` meldet Landen, Starten und Aufschlag (Sounds `DROPDWN1`, `DROPUP1`, `EXPNEW09/10/12` in `BattlefieldView`) |
| `blender/MCV.py` | Mobiles Bauhof-Fahrzeug (MCV): breiter, flacher Rumpf zwischen vier großen Kettenkästen an den Ecken (schräge Enden, Hausfarben-Streifen, Laufrollen), links der gestufte Teleskop-Kranausleger auf Drehkranz und Böcken, vorn rechts die Kabine mit schräger Glaskanzel und Rundumleuchte, dahinter das lange Glasdach des Mannschaftsraums und das Motordeck mit Gittern und Auspuffen; Warnstreifen-Stoßfänger, Gerätekästen an den Flanken; Clips `Idle` und `Walk`, `walkSpeed` als glTF-Extra; `vehicle()` wird vom Bauhof wiederverwendet → `public/models/MCV.glb` |
| `blender/HARV.py` | Sammler (GDI): schweres Kettenfahrzeug mit Seitenschürzen; vorn die gepanzerte Kabine mit Lüftungsgittern, Lampen, Kuppel mit Suchscheinwerfer und Auspuffrohren, davor tief die breite Sammelschaufel in Hausfarbe mit Zahnwalze und Rechen; dahinter der gerippte Tiberiumbehälter, durch dessen Gitterschlitze die grüne Ladung leuchtet; `Harvest`, `Unload` (der Behälter rollt in die Raffinerie und wird getauscht) → `public/models/HARV.glb` |
| `blender/GACNST.py` | Bauhof: Halle, davor das MCV, dessen gestufter Kranausleger sich zum Tor dreht und den Greifer herablässt; Querschnitt nach `help/buildings/GDI/GACNST/Frame 1.svg`: Hülle im Tarnmuster (gebacken) mit Hausfarben-Bändern, links gerundet mit Rippen und Wellblech bis zum First (Lampenreihe), rechts abfallende Schräge mit drei Achtspeichen-Lüftern und dem Lüftungsschacht unter grauer Riffelhaube, darunter zwei Stufen mit grauen Kanten, Schornstein mit Antennen, achteckige Betonplatte (Details nach `img_4.png`); `Build` = Aufklappanimation, `Idle`: Lüfter, Lauflicht, `Deliver` (beim Platzieren eines Gebäudes): Kran nimmt eine Kiste aus der Halle und lässt sie in die Luke → `public/models/GACNST.glb`. Neu bauen: `Blender -b --factory-startup --python blender/GACNST.py` |
| `blender/GASAND.py` | Sandsäcke: Mittelstück und vier Arme (`ArmXP/XN/ZP/ZN`) aus versetzt gestapelten Säcken; das Spiel blendet die Arme zu benachbarten Sandsäcken ein (`Battlefield.connectWalls`), so entstehen gerade Wände, Ecken, T-Stücke und Kreuzungen; Clip `Build` → `public/models/GASAND.glb` |
| `blender/TIB.py` | Tiberium (Riparius) auf einem Feld nach `help/tiberium/`: viele kleine, flache, sternförmige Büschel neongrüner Kristallsplitter (leuchtende Spitzen) über die ganze Zelle, dazwischen grauweiße Keime, aus denen in der nächsten Phase Büschel wachsen; drei Wachstumsphasen in je drei Varianten als Knoten `Stage1A` … `Stage3C` → `public/models/TIB.glb`. Den grünen Boden zeichnet das Spiel. Neu bauen: `Blender -b --factory-startup --python blender/TIB.py` |
| `blender/TIBTRE.py` | Tiberiumbaum (TIBTRE01–03, 1 × 1) nach dem Original im Spiel: dünner, aus drei rostorangen Strängen gedrehter Stamm mit dunkelbraunen Furchen, orange-hellbraunen Graten und rotbraunen Flecken, oben ein hellbrauner Kopf mit dunkelbraunem Knauf, durch dessen Schlitze schwach grün die Glut leuchtet; ein Arm rollt sich seitlich hoch zu einer blassen grau-rosa Knolle, ein kurzer Stummel trägt eine zweite, dazu kahle Zweige, dunkle Wurzeln und kleine Tiberiumkristalle; etwa 0,7–0,8 Felder hoch und ein halbes breit. Drei Varianten `Tree1` … `Tree3` (eine wird gezeigt) mit `PodN` → `GlowN`, `BulbN1/2` und `SporesN` (36 Sporen); Clips `Idle` (4 s: Glut pulsiert schwach, Arme wiegen sich) und `Spread` (1,6 s: Knollen schwellen an, der Knauf platzt, eine schmale Säule winziger weißer, hellblauer und grüner Sporen steigt auf, verteilt sich nach etwa 1 s über die acht Nachbarfelder und verblasst) → `public/models/TIBTRE.glb`. Neu bauen: `Blender -b --factory-startup --python blender/TIBTRE.py` |
| `blender/PROPS.py` | Landschaftsobjekte nach *Tiberian Sun* (Bäume TREE01 … TREE25, Felsen): je Variante ein statisches Low-Poly-Mesh mit dem gemeinsamen Material `Prop`, Farben als Vertexfarben (oben hell, unten und in den Lücken dunkel), damit das Spiel jede Variante als InstancedMesh zeichnen kann. Gemäßigt: Laubbäume `Oak1` … `Oak3` (knorriger Stamm, Krone aus Blattballen, oben khakifarben), Nadelbäume `Pine1`, `Pine2` (großer und kleiner), kahle Herbstbäume `Dead1`, `Dead2` (mit ockerfarbenem Laub), Büsche `Bush1` … `Bush3`, halb eingesunkene Felsbrocken `Rock1` … `Rock3`; Schnee: verschneite Nadelbäume `SnowPine1` … `SnowPine3`, `SnowDead1`, `SnowBush1`, `SnowRock1`, `SnowRock2`. Jeder Knoten steht im Ursprung auf Z = 0, Extras `radius`, `height` (Zellen) und `theater` → `public/models/PROPS.glb`. Neu bauen: `Blender -b --factory-startup --python blender/PROPS.py` (Vorschaubilder: `-- --preview <Ordner>`) |
| `app/lib/game/tiberium.ts` | Tiberium-Felder: `tiberiumField()` erzeugt ein rundliches, lückenhaftes Feld (Mitte reif, Rand jung); `Battlefield.addTiberium` setzt es auf die Karte (je Zelle zufällige Variante und Drehung). Der Boden-Shader färbt den Boden bis 4 Felder um das Feld olivgrün ein (die Bodenstruktur bleibt sichtbar), unter den Kristallen grüner und leicht pulsierend; alle 15 s wächst eine zufällige Zelle eine Phase, Gebäude können nicht auf Tiberium gebaut werden. Tiberium-Bäume (`Battlefield.addTiberiumTrees`, `TIBTRE.glb`) stehen mitten in den grünen Feldern und blockieren ihr Feld; wie im Original (`AnimationProbability=.003` von `[TIBTRE01]` je Frame, also im Schnitt etwa alle 22 s) stoßen sie eine Sporenwolke aus, danach sprießt auf einem der acht Nachbarfelder junges Tiberium oder vorhandenes wächst eine Stufe. Wo die Felder im Gefecht liegen, steht bei `skirmish-map.ts`. `TiberiumStore` lagert das Geerntete wie im Original in Raffinerien und Silos (`Storage=`), Ausgaben gehen zuerst davon ab (was nicht hineinpasst, bleibt normales Geld). Ausgewählt zeigen eigene Objekte ihre Pips (`PipScale=`): Raffinerie und Silo den Füllstand als grüne/blaue Würfel an der unteren linken Kante, Einheiten unten links im Rahmen die Ladung des Sammlers, die Plätze im Transporter und die Munition der Flugzeuge (Hülsen, verschossene dunkel) |
| `app/lib/game/landscape.ts` | Landschaft nach den zwei Theatern des Originals (`TEMPERAT.INI`, `SNOW.INI`): `groundCover()` legt je Zelle Sand, Gras und Geröll (gemäßigt) bzw. Eis und durchscheinenden Fels (Schnee) fest – Geröll an den Klippen und Hängen, Sand und Eis im Tiefland –, der Boden-Shader blendet sie mit ausgefransten Rändern wie die Übergangskacheln (LAT) des Originals; `scatterProps()` streut kleine Baumgruppen, Baumreihen am Fuß der Klippen, einzelne Bäume, Büsche und Felsen (`PROPS.glb`) aus dem Seed der Karte, nur auf ebenen Feldern abseits von Basen, Tiberium und Rampen. Bäume und große Felsen blockieren ihr Feld (wie die 1 × 1-TerrainTypes des Originals), aber nur wo die offenen Felder ringsum verbunden bleiben, so wird nie ein Weg abgeschnitten (`test/landscape.test.ts`). Im Gefecht wählt der Dialog das Gelände (Gemäßigt, Schnee, Zufall); auf Schnee ist das Licht kalt, der Schnee vom Wind gerippelt und die Klippen tragen Schnee. Rampen sind wie im Original ein gleichmäßiger, gefurchter Hang aus brauner Erde und Fels (keine Stufen mehr) |
| `blender/CLIFF.py` | Klippenfels nach dem Original (`Battlefield.placeCliffs` setzt auf jede Felszelle ein Stück, instanziert und senkrecht auf die Stufen der Zelle skaliert): dunkelgraue, stellenweise olivfarbene Felswand aus unregelmäßigen, leicht geneigten Säulen und Platten verschiedener Breite und Höhe mit gefurchter Front und abgebrochenen Kanten, teils in Blöcke gebrochen, dazwischen fast schwarze Klüfte; oben ein zackiger Rand aus Felszähnen und Bruchblöcken mit hellgrauen Kanten und Erde dazwischen, am Fuß Geröll und Felsbrocken. Stücke nach den hochliegenden Ecken der Zelle: `Straight0…3` (zwei nebeneinander: gerade Kante), `Cut0…2` (drei: diagonale Kante), `Foot0…2` (eine: Fuß unter dem Ende einer diagonalen Kante); ein Material `Rock`, die Farben in den Vertexfarben (als sRGB geschrieben, Klüfte per Strahlen abgedunkelt); auf Schnee färbt das Spiel den Fels blaugrau und legt Schnee auf alles, was nach oben zeigt → `public/models/CLIFF.glb`. Neu bauen: `Blender -b --factory-startup --python blender/CLIFF.py` |
| `blender/E1.py` | Leichte GDI-Infanterie: geriggter Soldat mit Gewehr, Clips `Idle` (stehen), `Walk` (laufen), `GoProne` (hinwerfen, rückwärts = aufstehen), `Prone` (liegen), `Crawl` (robben), alle auf der Stelle, Laufgeschwindigkeit als glTF-Extra `walkSpeed` → `public/models/E1.glb`. Neu bauen: `Blender -b --factory-startup --python blender/E1.py` |
| `app/lib/game/unit.ts` | Einheit auf dem Schlachtfeld: läuft zu einem Ziel, dreht sich dorthin, blendet zwischen Stehen und Laufen über, wirft sich unter Beschuss hin und robbt (`Battlefield.addUnit`) |
| `blender/ORCA.py` | Orca-Jäger (GDI): VTOL mit langem, schlankem Rumpf und kantiger Glaskanzel (heller Rahmen) über der Keilnase; seitliche Kastengondeln mit je vier Raketen in der Front, dahinter zwei runde Triebwerke, die im Flug nach unten schwenken; langer Heckausleger mit H-Leitwerk, Wüstentarnung in Hausfarbe. Knoten `Flash` (beide Werfer); Clips `Idle` (gelandet), `TakeOff`, `Fly`, `Land`, `Fire` → `public/models/ORCA.glb`. Gemeinsame Helfer in `blender/aircraft.py`; Rumpf-, Kanzel- und Triebwerkshelfer nutzen auch `ORCAB.py` und `TRNSPORT.py` |
| `blender/APACHE.py` | Harpy (Nod): schlanker, facettierter Kampfhubschrauber mit großer Blasenkanzel über der Nase (Rahmen für zwei Mann), dreiläufiger Kettenkanone im Kinnturm und Sensor mit rotem Auge, zwei Triebwerksgondeln neben dem erhöhten Rotormast, hängenden Stummelflügeln mit Raketen-Pods, Endplatten und Raketen, dünnem Heckausleger mit ummanteltem Heckrotor (Ring mit rotem Rand) unter zwei schrägen Seitenflossen, Höhenleitwerk; Vierblatt-Rotor mit roten Spitzen unter gewölbter Nabenkappe (im Flug mit Unschärfe-Scheibe); Fugen, Luke, Lüftungsgitter, Positionslampen; Nod-Tarnung mit roten Akzenten. Knoten `Rotor`, `Flash`; Clips wie Orca → `public/models/APACHE.glb` |
| `blender/APC.py` | Amphibien-Transporter (GDI): flacher, breiter Rumpf über sechs großen Rädern, bootsartiger Bug mit vier blauen Sichtfenstern, Wasserstrahl-Düsen, große Heckrampe (`Unload`) → `public/models/APC.glb` |
| `blender/LPST.py` | Mobiles Sensor-Array: sechsrädriger Lkw mit wuchtiger Panzerkabine (Lamellengitter, Emblem, drei Dachscheinwerfer), kastigen Radverkleidungen, Pritsche mit Gerätekasten und Bedienersitzen, hinten der Sensorkasten mit Antenne und der Sensorkuppel samt eingeklappter Radarplatte, vier Abstützungen; Clips `Idle`, `Walk`, `Deploy` (Stützen, Teleskopmast hebt den Kopf, Platte klappt auf), `Deployed` (Kopf dreht sich), `Undeploy` → `public/models/LPST.glb` |
| `blender/ART2.py` | Nod-Artillerie: flaches Kettenfahrzeug mit sehr langem Rohr in der Fahrsperre, hochgeklappte Sporne; Nod-Tarnung; Knoten `Turret` (die Halterung des Rohrs, dreht sich aufgebaut rundum zum Ziel, das Rohr bleibt oben), `Cradle`, `Flash`; Clips `Idle`, `Walk`, `Fire`, `Deploy` (Sporne in den Boden, Rohr hebt sich), `Deployed`, `FireDeployed`, `Undeploy` → `public/models/ART2.glb` |
| `blender/MEDIC.py` | GDI-Sanitäter auf dem Rig der leichten Infanterie (über `blender/infantry.py`): hellgrau-weiße Panzerung mit rotem Kreuz, Schulterpolster in Hausfarbe, Sanitätstasche und -koffer, unbewaffnet; Clips wie E1 plus `Fire` (Heilgeste) → `public/models/MEDIC.glb` |
| `blender/JUMPJET.py` | GDI-Jumpjet-Infanterie (über `infantry.py`): Jetpack mit zwei Düsen, gepfeilte Flügel in Hausfarbe, schweres Gewehr; Clips wie E1 plus `Fire`, `TakeOff`, `Fly`, `FireFly`, `Land`; Düsenflammen nur im Flug, Knoten `Flash` → `public/models/JUMPJET.glb` |
| `blender/CYBORG.py` | Nod-Cyborg (über `infantry.py`), breiter und größer: massiger Panzer in Hausfarbe, mechanische Beine, rechter Unterarm eine sechsläufige Vulcan-Gatling (Knochen `gatling`); Clips wie E1 plus `Fire`, Knoten `Flash` → `public/models/CYBORG.glb` |
| `blender/infantry.py` | Gemeinsamer Helfer der neuen Infanterie: tauscht Skelett, Hände und Körper des E1-Rigs, erzeugt alle E1-Clips auf dem neuen Körper, dazu eigene Clips, Mündungsknoten und Bauteile |
| `blender/NALASR.py` | Nod-Lasergeschütz (1 × 1), nach Tiberian Sun Rising: flacher sechseckiger Betonsockel mit breiten Schrägen, dunklen Eckrippen und rotem Rahmen, darauf Panzerdeck mit Luke, Verteilerkasten, Kabeln und Warnlampe; runder Drehsockel mit rotem Band, Gabel mit Lagertrommeln, Geschützkörper mit Kasten hinten und langem schlankem Laserlauf mit rotem Kragen vor der Mündung; Knoten `Turret`, `Cannon`, `Recoil`, `Flash` → `public/models/NALASR.glb` |
| `blender/NASAM.py` | Nod-SAM-Stellung (1 × 1): flache Betonpyramide mit Warnstreifen, darauf stets oben der drehbare Kastenwerfer mit 2 × 4 Rohren; Knoten `Turret` → `Cannon` → `Recoil`, `FlashL`/`FlashR` → `public/models/NASAM.glb` |
| `blender/NAPULS.py` | EMP-Kanone (2 × 2): olivgraue Pyramide mit vier ausgestellten Füßen, als Turm eine große rote Trommel mit Pulskanone; `Fire` lädt auf und entlädt → `public/models/NAPULS.glb` |
| `blender/NAHPAD.py` | Nod-Landeplattform (2 × 2): erhöhte runde Landefläche mit rotem Ring und Lichtern auf Betonhügel, Kontrollturm mit Radarring, rote Tanks, Gitterbrücke; Knoten `Pad` → `public/models/NAHPAD.glb` |
| `blender/NAWALL.py` | Nod-Mauer: Betonpfeiler mit schrägen Finnen (`Post`) und geböschte Wandscheiben zu den Nachbarn (`ArmXP/XN/ZP/ZN`, auch zu Nod-Toren) → `public/models/NAWALL.glb` |
| `blender/NAGATE_A.py` | Nod-Tor (3 × 1): Betonwand mit rot gerahmter Platte und Nod-Zeichen, versinkt beim Öffnen (`Open`); Arme `ArmXP/XN` zur Mauer → `public/models/NAGATE_A.glb` |
| `blender/GAWEAP.py` | GDI-Waffenfabrik (4 × 3): hohe Halle mit Rampe und Panzerung, rechts die graue Tonnenhalle – sie ist das Tor: ihre Hälfte klappt am First hoch (`Open`), das Fahrzeug fährt aus ihr über den Gitterrost (`Exit`) → `public/models/GAWEAP.glb` |
| `blender/GARADR.py` | GDI-Radar (2 × 2): hoher Turm aus Tarnblock, offenem Stahlgeschoss und Plattform mit vier Antennenspitzen, darauf ein Joch mit großer runder Parabolschüssel; am Sockel Generator, Schaltschrank und Schuppen in Hausfarbe; `Idle` (6 s: die Schüssel dreht sich einmal) → `public/models/GARADR.glb` |
| `blender/GASILO.py` | Tiberium-Silo wie in der ersten Fassung: flache Kuppel, Blitz-Rippen in Hausfarbe bis zum Boden, grüne Fenster → `public/models/GASILO.glb` |
| `blender/GATECH.py` | GDI-Technologiezentrum (3 × 2): keilförmiger Sockel, geodätische Kuppel in Hausfarbe, zwei hohe Klingen vorn links → `public/models/GATECH.glb` |
| `blender/gdibuilding.py` | Gemeinsamer Helfer der neuen GDI-Gebäude (auf `GAPILE.py`): Tarnung, Drehkörper, Schrägplatten, Lüfter, Leuchtfeuer, Build/Idle-Clips, Vorschau |
| `blender/GACTWR.py` | Komponententurm im Aussehen der ersten Fassung (größer), Waffe auf `TowerSlot1`; Stümpfe zu Betonmauern (`Arm…`) und Sandsäcken (`Sand…`) → `public/models/GACTWR.glb` |
| `blender/GAVULC.py` | Vulcan-Kanone (Aufsatz für den Komponententurm): gerundeter Panzerturm mit Munitionstrommeln in Hausfarbe, zwei sechsläufige Gatlings; Knoten `Turret`, `Cannon`, `Flash`; `Fire` (Läufe drehen, Rückstoß, Mündungsfeuer) → `public/models/GAVULC.glb` |
| `blender/GACSAM.py` | SAM-Aufsatz für den Komponententurm: Kastenwerfer im Tarnmuster auf Schwenktrommeln, acht Rohre mit Spitzen in Hausfarbe, kleine Radarschüssel; Knoten `Turret`, `Cannon`, `Flash` → `public/models/GACSAM.glb` |
| `blender/GAHPAD.py` | GDI-Landeplattform (2 × 2): großes Deck fast über das ganze Fundament, Landekreis für den Carryall (`Pad`), Leitstand und Tanks an den Ecken → `public/models/GAHPAD.glb` |
| `blender/GAWALL.py` | GDI-Betonmauer nach dem Original: flache, breite Trapezblöcke (zwei je Zelle) aus hellem Beton, ockerfarbene Fugenpfeiler an den Zellkanten; `Post` + Arme `ArmXP/XN/ZP/ZN` → `public/models/GAWALL.glb` |
| `blender/GAGATE_A.py` | GDI-Tor (3 × 1): Gitterkeil mit Rahmen in Hausfarbe, versenkt sich (`Open`); an den Enden Stümpfe zu Mauern (`ArmXP/XN`) und Sandsäcken (`SandXP/XN`) → `public/models/GAGATE_A.glb` |
| `blender/GAPAVE.py` | Betonplatten (4 × 4): Platten in Grautönen mit Fugen, Randstein, Ölflecken, Gullys → `public/models/GAPAVE.glb` |
| `blender/NAPOWR.py` | Nod-Kraftwerk (2 × 2): hoher grauer Reaktorkegel mit dunklen Rippen, oben offen mit zwei roten Bändern, auf ovaler Betonplattform mit langen roten Klingen, Rohr zu einem Aggregat → `public/models/NAPOWR.glb` (Helfer `blender/nodstructure.py`) |
| `blender/NAHAND.py` | Hand von Nod (Kaserne, 3 × 2): riesige schwarze Hand flach auf dem Boden, Finger mit roten Ringen, rot-schwarz-khaki gestreifter Ärmel, dünner Turm mit blinkender Spitze; Knoten `Exit` am Handgelenk → `public/models/NAHAND.glb` |
| `blender/NAWEAP.py` | Nod-Waffenfabrik (4 × 3): dunkler Betonbunker mit roten Doppelstreben, Schornsteinen und Kran; Tor in der +X-Seite (wie die Tor-Animation des Originals) mit drei roten Ovallampen, das Torblatt versinkt (`Open`); Vorplatz mit rot-schwarzer Rampe; Knoten `Exit` → `public/models/NAWEAP.glb` |
| `blender/NARADR.py` | Nod-Radar (2 × 2): gestufter grauer Betonhügel mit rotem Kragen, darauf eine große, fast weiße Radarschüssel (dreht sich), roter Signalblock, zwei Masten → `public/models/NARADR.glb` |
| `blender/NATECH.py` | Nod-Technologiezentrum (2 × 2): heller Betonhügel mit gerillter Kuppel, dunklem zerklüftetem Turm, drei roten Rohrbögen und zwei roten Klauen → `public/models/NATECH.glb` |
| `blender/nodstructure.py` | Gemeinsamer Helfer aller Nod-Gebäude: Materialien mit `nodColour`, gebackener Beton, Prismen, Loft, Drehkörper, Spitzen, Warnstreifen, Lampen, Aufbau-/Idle-Keys, Vorschau und Export |
| `app/lib/game/flight.ts` | Flugzeuge und Jumpjets: steigen auf (`TakeOff`), fliegen gerade über alles in Flughöhe (`Fly`), landen (`Land`); Orca und Harpy tragen `Ammo=` Schuss; erst wenn sie leer sind, fliegen sie selbst zu einer freien Landeplattform (Knoten `Pad`) und laden nach, sonst landen sie nach getaner Arbeit an Ort und Stelle (nur auf ebenem, freiem Boden, nicht am Hang). Ist keine Plattform frei, landen sie neben einer und warten; eine Gruppe, die auf eine Plattform geschickt wird, verteilt sich auf die freien |
| `blender/SONIC.py` | Disruptor (GDI): langes Kettenfahrzeug aus zwei Panzerblöcken mit Gelenkfuge, Seitenschürzen mit Lüftungsschlitzen; auf der Drehscheibe (Ring in Hausfarbe) der Schallreflektor – ein hohes, silbernes, nach vorn gewölbtes Segel mit leuchtenden Emitterschlitzen; `Fire`: drei Schallringe laufen aus der Höhlung → `public/models/SONIC.glb` |
| `blender/HVR.py` | Hover-MLRS (GDI): Katamaran auf hellblau glühendem Luftkissen – zwei lange Schwimmkörper mit schrägen Keilnasen, dazwischen ein tieferes Deck mit kleinem Glascockpit, Hubgebläse in Ringen in Hausfarbe; auf dem Turm (Ziellaser) zwei Kastenwerfer mit je 2 × 4 roten Raketen; `Walk` gleitet schwebend → `public/models/HVR.glb` |
| `blender/HMEC.py` | Mammoth Mk. II (GDI): größte Einheit – langer, hoher Rumpf aus kantigen Panzerkästen auf vier schweren Beinen (zwei Paare weit auseinander); vorn der hohe Kopf mit Sehschlitz, Scheinwerfern und Nummer, darunter beidseits des Kinns die zwei Railguns mit blau leuchtenden Spulen; dahinter das niedrigere Mittelteil mit dunklem Band und das erhöhte Heck mit zwei Rundlüftern, schräg gestelltem Raketenwerfer (rote Rohrkappen), Antennenkasten und Hausfarben-Bändern; Fugen, Nieten, Lüftungsgitter; Beine mit Kniekappen, Säulenschienbeinen, breiten Fußplatten mit Klauen und Streben. Knoten `Turret` (Kopf), `Cannon`, `Flash0`/`Flash1`; Clips `Idle`, `Walk`, `Fire` → `public/models/HMEC.glb` |
| `blender/JUGG.py` | Juggernaut (Feuersturm, GDI): Artillerie-Läufer – kompakter, kantiger Kopf mit gepfeilten Finnen, Nummernschild und Antennenmast, darauf eine weit nach vorn reichende Wiege mit drei langen Rohren nebeneinander; stämmige Beine mit gespreizten Zehen; zum Feuern hockt er sich hin, gräbt zwei Sporne ein und richtet die Rohre auf (`Deploy`, `Deployed`, `FireDeployed`, `Undeploy`) → `public/models/JUGG.glb` |
| `blender/MOBILEMP.py` | Mobiler EM-Puls (Feuersturm, GDI): U-förmiger Kettenträger – zwei Kettenrümpfe, vorn durch eine Brücke verbunden, hinten offen –, blau leuchtende Paneele an den Rumpfkanten, Gitterplatten an den Enden; auf der Brücke ein achteckiger Stufensockel mit blauem Kristalldom, gerippte Kabel in die Rümpfe; `Fire` entlädt mit blauem Energiering → `public/models/MOBILEMP.glb` |
| `blender/MOBWARG.py` | Mobile Waffenfabrik (Feuersturm, GDI): Sattelzug mit Portalkran; `Deploy` klappt ihn zur Fabrik auf → `public/models/MOBWARG.glb` |
| `blender/LIMPET.py` | Limpet-Drohne (Feuersturm): kleine Ei-Kapsel mit vier Spinnenbeinen; `Deploy` gräbt sie ein, nur die Sensorspitze bleibt sichtbar → `public/models/LIMPET.glb` |
| `blender/SMECH.py` | Wolverine (GDI): kleiner Zweibeiner – hoher, kastiger Rumpf unter einer vorn überstehenden, nach hinten abfallenden Haube mit Sehschlitz, grünen Sensorlichtern und Suchscheinwerfer, Warnstreifen um die Frontplatte, große runde Schulterpolster in Hausfarbe, an jedem Arm eine sechsläufige Gatling mit goldenem Munitionsgurt, kantige Schienbeine, breite Füße → `public/models/SMECH.glb` |
| `blender/MMCH.py` | Titan (GDI): Zweibeiner, etwa 1,3-mal so hoch wie der Wolverine – breiter, kantiger Rumpf mit überstehendem Oberteil (abgeschrägte Front, Nebelwerfer an den Ecken, Lüftungsschlitze), Sensormast mit rotem Leuchtfeuer und zwei Peitschenantennen, beleuchtete Sichtblöcke, Schulterkasten links, lange Kanone rechts auf langer Lafette, schräge Kniepanzer, breite flache Füße mit drei Zehen → `public/models/MMCH.glb` |
| `blender/STNK.py` | Stealth-Panzer (Nod): flacher, facettierter Keil auf vier einzelnen Kettengondeln an den Ecken (auf Streben), Cockpitscheibe im Bug, hinten oben der Raketenwerfer mit einer Reihe aus sechs Rohren (`Turret` → `Cannon`, `FlashL`/`FlashR`), orange glühende Leitungen und rote Lampen; das Spiel blendet ihn beim Tarnen aus → `public/models/STNK.glb` |
| `blender/BIKE.py` | Angriffsmotorrad (Nod): zigarrenförmiger Rumpf, oben in Hausfarbe, zwischen zwei großen Nabenrädern (vorn an einer Einarmschwinge), der Fahrer liegt hinter einer kleinen Scheibe, über dem Hinterrad zwei runde Raketenkapseln mit je vier Rohren (`Cannon`, `FlashLeft`/`FlashRight`) → `public/models/BIKE.glb` |
| `blender/TTNK.py` | Tick Tank (Nod): flacher, breiter Panzer, große Panzerplatten (oben in Hausfarbe) über den Ketten, zwei Rundrücken mit Laufschiene, Kühlergrill und Grabzähne im Bug, kleiner achteckiger Turm mit kurzer Kanone; `Deploy` fährt den Turm aufs Heck und gräbt den Panzer mit der Nase voran senkrecht ein (`Deployed`, `FireDeployed`, `Undeploy`) → `public/models/TTNK.glb` |
| `blender/REPAIR.py` | Mobiles Reparaturfahrzeug (Nod): Kettenwerkstatt mit Kabine, auf dem Drehkranz ein Z-förmig gefalteter Kran mit Schweißkopf; `Fire`: Kran schwenkt vor, Funken → `public/models/REPAIR.glb` |
| `blender/SUBTANK.py` | Devil's Tongue (Nod): Untergrund-Flammenpanzer mit Bohrkegeln und Napalmtanks; `Burrow`, `Underground`, `Surface` wie der Untergrund-APC → `public/models/SUBTANK.glb` |
| `blender/WEED.py` | Weed Eater (Nod): Sammler für Tiberium-Adern mit Sammelschacht und Kippbehälter; `Harvest`, `Unload` → `public/models/WEED.glb` |
| `blender/REAPER.py` | Cyborg Reaper (Feuersturm, Nod): massiger, gebeugter Cyborg-Oberkörper (Fassbrust mit roter Emblemplatte und zwei roten Lichtern, riesige Schulterpanzer, kleiner Kopf mit rotem Visier tief im Kragen, Tiberium-Kanister auf dem Rücken), Kasten-Raketenwerfer mit je vier Raketen auf den Schultern, gerippte Armkanonen; vier schwere Spinnenbeine mit Klingenfüßen (rot glühende Felder), Panzerplatte und Netzwerfer vorn am Hüftblock → `public/models/REAPER.glb` |
| `blender/SGEN.py` | Mobiler Stealth-Generator (Feuersturm, Nod): Kettenträger mit Emitter unter Glaskuppel; `Deploy`/`Deployed`/`Undeploy` → `public/models/SGEN.glb` |
| `blender/MOBWARN.py` | Faust von Nod (Feuersturm): mobile Nod-Waffenfabrik auf acht Rädern; `Deploy` klappt sie auf → `public/models/MOBWARN.glb` |
| `blender/CYC2.py` | Cyborg-Kommando (Nod, über `infantry.py`): größer als der Cyborg, schwere Panzerung in Hausfarbe, Plasmakanone am Arm, die beim Schuss glüht → `public/models/CYC2.glb` |
| `blender/GHOST.py` | Ghost Stalker (GDI, über `infantry.py`): Kommando mit olivfarbener Weste, Railgun mit blau aufleuchtenden Spulen → `public/models/GHOST.glb` |
| `blender/MHIJACK.py` | Mutanten-Hijacker (Nod, über `infantry.py`): Mutant im langen Mantel, unbewaffnet; `Fire` = Griff zum Entern → `public/models/MHIJACK.glb` |
| `blender/ORCAB.py` | Orca-Bomber (GDI, über `aircraft.py` und `ORCA.py`): schwerer Doppelausleger-Bomber mit stumpfer Nase und kurzer Kanzel, kastigen Seitengondeln mit GDI-Emblem, zwei runden schwenkbaren Hubtriebwerken und zwei hohen Seitenleitwerken mit Mantelpropeller; Bombenschacht mit zwei Klappen, `Fire` wirft eine Bombe → `public/models/ORCAB.glb` |
| `blender/SCRIN.py` | Banshee (Nod, über `aircraft.py`): flacher, facettierter Nurflügler wie ein Rochen – hinten gerundet, vorn zwei nach vorn geschwungene Klauen, rote Randstreifen und dunkle Plattenfugen; erhöhter Rücken mit dunkler Cockpitkanzel und zwei Triebwerksröhren (rot umrandete Einläufe, glühende Düsen), darunter zwei Plasmakanonen mit grün glühenden Kanistern im Käfig, Hubgebläse unter den Flügeln, Positionslampen an den Klauen → `public/models/SCRIN.glb` |
| `blender/TRNSPORT.py` | Carryall (GDI, über `aircraft.py` und `ORCA.py`): langes Transport-VTOL mit Glaskanzel, breiter Frachthaube mit Hausfarbstreifen und je vier Klammerarmen an den Seiten, hohem gerundetem Seitenleitwerk mit GDI-Emblem; vier kippende Mantelpropeller an Stummelarmen, Lastklammer (Knoten `Hook`) → `public/models/TRNSPORT.glb` |
| `blender/GAPLUG.py` | GDI-Upgrade-Zentrum (2 × 3): Tarnhalle mit Antennenwald und drehendem Sensor, davor Plätze für die Aufsätze (Knoten `PlugSlot1…3`) → `public/models/GAPLUG.glb` |
| `blender/GAPLUG2.py` | Seeker-Steuerung (Aufsatz für das Upgrade-Zentrum): Tarnkuppel mit großer weißer Linse und drehender Schüssel → `public/models/GAPLUG2.glb` |
| `blender/GAPLUG3.py` | Ionenkanonen-Uplink (Aufsatz): Säule im Stahlkäfig mit großer Parabolschüssel; `Fire`: die Schüssel richtet sich zum Himmel, das Speisehorn leuchtet blau → `public/models/GAPLUG3.glb` |
| `blender/GAPLUG4.py` | Drop-Pod-Knoten (Aufsatz, Feuersturm): Gehäuse mit Startschacht und Leitlichtern → `public/models/GAPLUG4.glb` |
| `blender/GADEPT.py` | GDI-Service-Depot (3 × 3): achteckige Stahlplattform (Knoten `Pad`), Servicewand mit zwei Roboterarmen; `Fire`: die Arme reparieren → `public/models/GADEPT.glb` |
| `blender/GAROCK.py` | RPG-Aufsatz für den Komponententurm: Werfer mit zwei großen Rohren; Knoten `Turret`, `Cannon`, `Flash` → `public/models/GAROCK.glb` |
| `blender/GAFIRE.py` | Feuersturm-Generator (3 × 2): Schacht mit Spulenkern, Kondensatorwerk mit Pylonen; `Fire` (aktiv): Energiering und Blitze → `public/models/GAFIRE.glb` |
| `blender/GAFSDF.py` | Feuersturm-Wandabschnitt: Emitterpfosten, Schienen (`Arm…`) und Energiewände (`Field…`, nur bei aktivem Feuersturm) → `public/models/GAFSDF.glb` |
| `blender/GAGATE_B.py` | GDI-Tor um 90° gedreht (1 × 3, entlang z), aus `GAGATE_A.py`; Stümpfe `ArmZP/ZN` (Mauer) und `SandZP/ZN` (Sandsäcke) → `public/models/GAGATE_B.glb` |
| `blender/NAAPWR.py` | Fortschrittliches Nod-Kraftwerk (2 × 3): großer Reaktorkegel auf ovaler Plattform mit roten Klingen, dahinter zwei kleinere Kegel, durch Rohre verbunden → `public/models/NAAPWR.glb` |
| `blender/NASTLH.py` | Nod-Stealth-Generator (3 × 2): dunkle gelochte Kugel mit roten Ringen auf Betonhügel, Rohr mit drei roten Spulen; Tarnfeld-Leuchten → `public/models/NASTLH.glb` |
| `blender/NATMPL.py` | Tempel von Nod (4 × 3): lange Kuppel unter vier dunklen Bogenschalen mit roten Rändern, hohes gebogenes Horn, rotes Auge → `public/models/NATMPL.glb` |
| `blender/NAWAST.py` | Tiberium-Abfallverwertung (Nod, 3 × 3): Stern aus dunklen Keilen um einen Trog mit grün leuchtendem Schlamm, Dock (`Dock`) für den Weed Eater → `public/models/NAWAST.glb` |
| `blender/NAOBEL.py` | Obelisk des Lichts (Nod, 2 × 2), nach Tiberian Sun Rising: facettierte, genietete Kuppel mit roter Sechseckplatte, darum eine sichelförmige Klinge, die hinten herum nach rechts ausschwingt und flach über dem Boden spitz ausläuft; stark geneigter, gegliederter Schaft mit Lüftungsleiste und rotem Kristall; `Fire` lädt (Glühen läuft die Leiste hinauf) und entlädt, Knoten `Flash` an der Spitze → `public/models/NAOBEL.glb` |
| `blender/NAMISL.py` | Nod-Raketensilo (2 × 2): Bunker mit zwei Silodeckeln, die Rakete (`Missile`) fährt beim Öffnen (`Open`) hoch, Startpunkt `Launch` → `public/models/NAMISL.glb` |
| `blender/NAPOST.py` | Laserzaun-Pfosten (Nod, 1 × 1): Kuppel mit Säule, blauer Linsenring (`Emitter`, Höhe des Zauns) → `public/models/NAPOST.glb` |
| `blender/NAGATE_B.py` | Nod-Tor um 90° gedreht (1 × 3), aus `NAGATE_A.py`; Arme `ArmZP/ZN` zur Mauer → `public/models/NAGATE_B.glb` |
| `blender/PROC.py` | Tiberium-Raffinerie: flache, breite dunkle Metallschürze mit Rippen in Hausfarbe, Turm mit Abfackelung, Tank; Plattform nach unten rechts mit Andockbucht (`Dock`) → `public/models/PROC.glb` |
| `app/lib/game/players.ts` | Spieler einer Partie: Alles auf der Karte gehört einem Spieler, `userData.owner` ist dessen Kennung (`player` der Mensch an diesem Bildschirm, `ai1` … die Computergegner, `enemy` der Feind der Missionen); Feind ist, wer nicht verbündet ist (`allied`, bisher jeder gegen jeden). `Handicap`: Faktoren auf Panzerung, Feuerpause und Bauzeit wie `[Easy]`/`[Normal]`/`[Difficult]` des Originals |
| `app/lib/game/economy.ts` | Wirtschaft eines Spielers (Geld, Gebäude, Strom, Produktion), für den Menschen (die Seitenleiste zeigt sie) wie für jeden Computergegner; `BattlefieldView` lässt die Produktion aller Spieler laufen und bringt ihre Einheiten aus deren Fabriken |
| `app/lib/game/orders.ts` | Befehle als reine Daten (JSON): bauen, abbrechen, platzieren, entfalten, bewegen, Angriffsbewegung, angreifen, stoppen, ernten, Sammelpunkt, reparieren, verkaufen. Einheiten und Gebäude werden über ihre Netz-ID (`userData.netId`, `Battlefield.objectById`) benannt; `Orders.issue(owner, order)` prüft, dass ein Spieler nur eigene Einheiten und Gebäude befiehlt, und führt den Befehl aus. Siehe „Computergegner“ unten |
| `app/lib/game/ai/` | Computergegner: `view.ts` (was ein Spieler sieht, als reine Daten: `PlayerView`, dazu `WorldQuery` für Platzfragen), `observe.ts` (baut die Sicht aus dem Schlachtfeld), `levels.ts` (`[AI]` und die Stufen aus `RULES.INI`, eigene Profile Leicht/Mittel/Schwer), `computer-player.ts` (das Verhalten, `test/computer-player.test.ts`) |
| `app/lib/game/skirmish-map.ts` | Faire Gefechtskarten: Startpunkte gleich weit von der Mitte und voneinander, je Start dieselben Felder, umkämpfte Felder dazwischen und in der Mitte, und ein Maß, wie unfair das Gelände den Starts ist (`unfairness`, `test/skirmish-map.test.ts`) |
| `app/lib/game/superweapons.ts` | Superwaffen aus `[SuperWeaponTypes]`: kommen mit ihren Gebäuden, laden über `RechargeTime=` (bei genug Strom), stehen oben in der Gebäudespalte; Ionenkanone, EM-Puls, chemische Rakete, Hunter-Seeker, Landekapseln, Feuersturm |
| `app/lib/game/gamefiles.ts` | Liest `RULES.INI`/`ART.INI` mit den Änderungen von Feuersturm (`FIRESTRM.INI`/`ARTFS.INI` aus `EXPAND01.MIX`); wie im Original haben dabei die neueren Kopien von `RULES.INI`/`ART.INI` aus `EXPAND01.MIX` Vorrang vor denen aus `LOCAL.MIX` (dort steht z. B. `GuardRange=5` der Mauern) |
| `app/lib/game/vision.ts` | Sicht der Spieler: je Spieler ein Zellgitter, was er erkundet hat und was er gerade sieht (`Vision`), aus `Sight=` seiner Einheiten und Gebäude und der seiner Verbündeten (`AllyReveal=yes`); `radarShade` sagt, wie dunkel das Radar über einer Zelle ist (`test/vision.test.ts`). Siehe „Sicht: Schleier und Nebel“ |
| `app/lib/game/vision-shader.ts` | Schleier und Nebel für jedes Material des Schlachtfelds (`withVision`): rechnet aus der Tiefe jedes Pixels seinen Ort auf dem Boden aus und schlägt ihn in der Sicht-Textur nach – Unerkundetes wird verworfen (schwarz, mit ausgefranstem, abgedunkeltem Rand), Nebel dunkler und grauer, Effekte (Feuer, Rauch, Schüsse, Brandflecken) im Nebel gar nicht (`test/vision-shader.test.ts`) |
| `app/lib/game/walls.ts` | Mauern verbinden sich beim Platzieren wie im Original: in jeder Achsenrichtung (nicht diagonal) bis zum nächsten eigenen Stück derselben Art höchstens `GuardRange=` Felder entfernt (5, also bis zu 4 Felder dazwischen), wenn alle Felder dazwischen bebaubar sind; die Lücke wird kostenlos zugemauert, die Platzierungsvorschau zeigt sie blass. Dafür kostet eine Mauer wie im Original `Cost=` × `GuardRange=` (Betonmauer 250 $), baut aber so schnell, wie `Cost=` sagt |
| `app/composables/` | `useGameAssets` (Import/Status), `useMusicPlayer` (Web Audio) |
| `app/components/` | Downloader, Importer, Musikplayer, Startanimation + Hauptmenü (`/menu`, im Dev-Modus mit `?t=2.5` einfrierbar) |

Die Formatbeschreibungen orientieren sich an [OpenRA](https://github.com/OpenRA/OpenRA).

## Gefecht: Karte und Computergegner

### Faire Karten

Im Gefecht stehen alle Spieler – auch der Mensch – auf einem Kreis um die Kartenmitte, in gleichen
Winkeln: zwei in gegenüberliegenden Ecken, vier in allen Ecken, drei, fünf … reihum (`skirmishLayout`).
Wer welchen Start bekommt, entscheidet der Zufall. Jeder Start bekommt dasselbe, von ihm aus gesehen an
derselben Stelle und mit denselben Kristallen: ein großes grünes Feld mit Tiberium-Baum, ein blaues Feld,
ein kleineres grünes Feld mit Baum (zusammen gut 15 000 Credits). Zwischen je zwei Nachbarn liegt ein
junges Feld mit Baum, in der Mitte ein reiches blaues Feld – beide gleich weit von den Starts, um die
wird gekämpft.

Das Gelände ist um die Mitte gleich: Die Hügel entstehen aus Rauschen, das um die Mitte gedreht und an
den Linien durch die Starts gespiegelt gelesen wird (`symmetry` in `Terrain.generate`). Rund um jeden
Start, um jedes Feld und um die Mitte bleibt der Boden eben, dazu ein gerader ebener Weg von jedem Start
zur Mitte. Was dann noch zufällig ist (wo die Rampen hinkommen), prüft `unfairness`: für jeden Start der
kürzeste Weg (8 Richtungen, wie die Einheiten gehen) zur Mitte, zu seinen Feldern und zum nächsten Start,
verglichen mit dem Weg über offenes Gelände. Ist der größte Umweg mehr als 10 % größer als der kleinste,
formt `Battlefield.shapeTerrain` den Boden mit dem nächsten Seed neu (höchstens viermal, das Gelände zu
erzeugen dauert jeweils etwa 2 s) und nimmt den fairsten. Bäume und Felsen stehen danach, versperren
aber nie einen Weg.

### Computergegner

Jeder Computergegner (`ComputerPlayer`) spielt nach den Regeln des Menschen: Er beginnt mit einem MBF,
hat eigenes Geld, eigene Produktion (eine Bauwerk- und eine Einheiten-Schlange wie die Seitenleiste) und
eigenen Strom. Er baut nach `[AI]` aus `RULES.INI`: genug Strom (`PowerSurplus=`), Raffinerie, Kaserne,
Waffenfabrik, zweite Raffinerie, Radar, dann mehr Raffinerien, Fabriken und Verteidigung nach ihrem
Anteil an der Basis (`RefineryRatio=` … mit `…Limit=`); GDI baut Komponententürme und setzt Geschütze
darauf. Die Gebäude stellt er mit einer Zelle Abstand (`AIBaseSpacing=`) – Raffinerien zum Tiberium hin,
Verteidigung zwischen Basis und Feind, Kraftwerke nach hinten. Er hält seine Sammler am Laufen, baut eine
Armee, verteidigt Basis und Sammler, repariert Gebäude und greift in immer größeren Trupps den nächsten
Gegner an – den ersten nach `AttackDelay=`, dann alle `TeamDelays=`; ist ein Gegner besiegt, geht der
Trupp zum nächsten.

| | Leicht | Mittel | Schwer |
| --- | --- | --- | --- |
| Handicap (wie im Original umgekehrt: der schwere Gegner bekommt `[Easy]`) | `[Difficult]`: nimmt mehr Schaden, schießt langsamer | `[Normal]` | `[Easy]`: robuster, schießt schneller, baut 25 % schneller |
| Bauentscheidungen (`BuildDelay=`) | alle 6 s | alle 1,8 s | alle 1,8 s |
| Reaktion (eigene Wahl) | alle 2,5 s | alle 1,25 s | alle 0,6 s |
| Erster Angriff (`AttackDelay=` 5 min ×) | nach 8 min | nach 5 min | nach 3 min |
| Trupps (`TeamDelays=`) | alle 240 s, 4 Einheiten (+1) | alle 180 s, 5 (+2), sammeln sich | alle 150 s, 6 (+3), sammeln sich |
| Bleiben daheim (`MinimumAIDefensiveTeams=`) | 2 | 3 | 4 |
| Raffinerien, Sammler je Raffinerie, Verteidigung, Armee | 1, 1, 1, 12 | 2, 1, 4, 22 | 3, 2 (wenn Geld übrig ist), 8, 32 |
| Einheiten, Trupp | beliebig, halb Infanterie; kämpft bis zuletzt | eher stärkere; Rückzug bei 25 % | die stärksten; greift Raffinerien und Fabriken zuerst an, Rückzug bei 30 % |
| Repariert Gebäude unter, ersetzt den Bauhof | 35 %, nein | 60 %, ja | 80 %, ja |

Erst wenn seine Armee für den nächsten Angriff reicht (oder 3000 Credits übrig sind), baut er über
Raffinerien, Kaserne und Waffenfabrik hinaus (Mittel und Schwer vorher schon ein bzw. zwei
Verteidigungsanlagen). Flugzeuge, Superwaffen, Ingenieure und Einheiten, die zum
Schießen erst aufgebaut werden müssen (Artillerie, Juggernaut), nutzt er noch nicht.

### Vorbereitet für Mehrspieler (Colyseus)

Der Computergegner sieht das Spiel nur über eine `PlayerView` (reine Daten) und handelt nur über
`Order`s (reine Daten, `Field.order(owner, order)`), genau wie ein Spieler übers Netz. Damit lässt sich
eine Mehrspielerpartie mit Colyseus darauf aufbauen: Die Clients senden ihre Befehle als Nachrichten an
den Raum, der prüft sie mit `Orders.issue` gegen den Absender und führt sie aus (oder verteilt sie im
Gleichschritt an alle); Computergegner laufen dabei im Raum mit. Noch offen: die Eingaben des Menschen
(Seitenleiste, Maus) über `Order`s statt direkt laufen zu lassen, die Kennung des lokalen Spielers je
Client statt fest `player`, Teams in `allied`, und den Spielstand zu synchronisieren.

## Sicht: Schleier und Nebel

Wie im Original ist die Karte zu Beginn schwarz (**Kriegsschatten**, der Schleier), bis auf das, was die eigenen
Einheiten und Gebäude sehen: einen Kreis so groß wie ihr `Sight=` (Gebäude von der Mitte ihres Fundaments aus,
um ihre halbe Größe weiter). Was einmal aufgedeckt ist, bleibt aufgedeckt (`ShroudGrow=no`). Mit **Kriegsnebel**
liegt, was gerade keiner der eigenen Seite sieht, grau und dunkler da: Boden, Bäume, Klippen und Tiberium bleiben
zu sehen, gegnerische Einheiten dort nicht (auch nicht auf dem Radar, ohne Schatten, nicht anklickbar).
Gegnerische Gebäude, die man gesehen hat, bleiben im Nebel stehen, wie man sie zuletzt sah – auch wenn sie
inzwischen zerstört sind; das merkt man erst, wenn man wieder hinsieht. Feuer, Rauch, Schüsse und Brandflecken
sieht man im Nebel nicht. Schleier und Nebel öffnen sich rasch und der Nebel zieht sich über eine halbe Sekunde
zu (`FogRate=.5`). Auch Dropships decken den Boden unter sich auf (`Sight=3`), so sieht man sie einfliegen.

- Gebäude lassen sich nur auf aufgedeckten Feldern platzieren; Einheiten darf man in den Schleier schicken,
  außer den unterirdischen (`MoveToShroud=no`: unterirdischer APC, Devil's Tongue).
- Angreifen lässt sich nur, was die eigene Seite sieht (oder ein Gebäude, das sie gesehen hat); Einheiten
  und Abwehranlagen suchen sich auch nur solche Ziele.
- Das Radar ist über Unerkundetem schwarz, über dem Nebel dunkel; gegnerische Einheiten zeigt es nur, wo man
  sie sieht, gesehene Gebäude auch im Nebel.
- Die Computergegner spielen unter denselben Regeln: Sie sehen nur, was ihre Einheiten und Gebäude sehen.
  Wie jeder Spieler wissen sie, wo alle gestartet sind, wo Tiberium liegt und wer noch im Spiel ist – sehen
  sie nichts vom Feind, greifen sie dessen Startpunkt an.
- Im Gefechtsdialog stellt **Sicht** ein, wie viel man sieht: *Offen* (die ganze Karte), *Schleier* (wie das
  Original, `FogOfWar=no`) oder *Schleier + Nebel* (Standard). Missionen spielen immer mit Schleier und Nebel.
- Das Agent-Relay (`state`, `tf_state` …) sieht weiter alles; `map` zeigt Unerkundetes als blockiert (`#`),
  weil dort nicht gebaut werden kann.

## Agent: das Spiel aus dem Terminal spielen

Im Dev-Modus verbindet sich jedes laufende Spiel (Gefecht, Mission) mit dem Dev-Server; ein
Agent – z. B. Claude Code – kann es dann über `scripts/agent.mjs` steuern, während man im
Browser zusieht. Ablauf: Terminal → `POST /api/agent/command` → Spielseite holt den Befehl
per Long-Polling (`/api/agent/poll`), führt ihn aus und meldet das Ergebnis (`/api/agent/result`).
In Produktions-Builds sind die Routen abgeschaltet.

```bash
pnpm dev                                   # Browser: /skirmish öffnen, „Im Fenster weiterspielen“
node scripts/agent.mjs state               # Geld, Strom, Bauliste, Objekte (mit ref), Tiberium-Felder
node scripts/agent.mjs deploy 1            # MCV (ref 1) entfalten
node scripts/agent.mjs build GAPOWR        # Bau starten (Einheiten: build E1 5)
node scripts/agent.mjs place               # fertiges Gebäude neben der Basis platzieren (oder: place x z)
node scripts/agent.mjs map                 # ASCII-Karte um die Basis (oder: map x z radius)
node scripts/agent.mjs attackMove 4,5,6 40 30
node scripts/agent.mjs wait 15             # 15 Spielsekunden warten, dann state
node scripts/agent.mjs screenshot shot.jpg # Bild des Schlachtfelds
node scripts/agent.mjs help                # alle Befehle
```

Weitere Befehle: `move`, `attack`, `stop`, `harvest`, `unload`, `rally`, `cancel`, `sell`, `repair`,
`power`, `look`. Positionen sind Weltzellen (x, z) wie in `state`. Der Browser-Tab muss sichtbar
bleiben (im Hintergrund hält der Browser `requestAnimationFrame` an, das Spiel steht dann).
Befehle: `app/lib/agent/commands.ts`, Seitenseite: `app/lib/agent/link.ts`, Server: `server/utils/agent-relay.ts`.

### MCP-Server (Claude Code)

`.mcp.json` meldet zwei MCP-Server an (Python 3 ohne Zusatzpakete, `scripts/mcp/`); Claude Code fragt beim
nächsten Start im Projekt, ob es sie verwenden darf.

| Server | Tools | Wozu |
| --- | --- | --- |
| `tiberian-fallout` (`tiberian_fallout.py`) | `tf_state`, `tf_wait`, `tf_map`, `tf_screenshot`, `tf_command` (alle Befehle oben); `tf_browser_open`, `tf_browser_import`, `tf_browser_screenshot`, `tf_browser_click`, `tf_browser_move`, `tf_browser_key`, `tf_browser_eval`, `tf_browser_console`, `tf_browser_close` | dieses Spiel über das Agent-Relay spielen und in Chromium testen (`pnpm dev`; `AGENT_URL` ändert den Server) |
| `tiberian-sun` (`tiberian_sun.py`) | `ts_start`/`ts_stop`/`ts_status`, `ts_screenshot`, `ts_click`, `ts_drag`, `ts_key`, `ts_type`, `ts_scroll`, `ts_move_mouse`, `ts_wait`; `ts_rules`, `ts_rules_search`, `ts_file`, `ts_archives` | das Original (Steam, App 2229880) zum Vergleich spielen und dessen Regeln und Dateien lesen |

`tf_browser_open` startet Chromium über das DevTools-Protokoll (`scripts/mcp/cdp.py`) mit eigenem Profil
(`~/.cache/tiberian-fallout/chromium`) im X11-Modus ohne Hintergrund-Drosselung – das Spiel läuft also auch
verdeckt weiter – und mit `--enable-automation`: Bei gesetztem `navigator.webdriver` bleibt das Spiel im
Fenster (kein Vollbild, kein Mausfang). `--blink-settings` meldet eine Maus, die Chromium unter Xwayland
sonst nicht erkennt. `tf_browser_import` lädt einmalig die MIX-Dateien der Steam-Installation in das Profil.
Nach Codeänderungen den Tab neu laden (`tf_browser_open`), sonst kann Hot-Reload ein veraltetes Spiel verbunden lassen.
Umgebungsvariablen: `TF_CHROMIUM`, `TF_CHROMIUM_PORT` (9333), `TF_CHROMIUM_PROFILE`.

`ts_start` startet ein eigenes Xwayland-Fenster (Display `:7`, 1024 × 768, braucht einen Wayland-Desktop) und
darin `Game.exe` über Proton mit der Steam-Prefix – ohne Steam-Client, Spielstände landen in derselben Prefix.
Screenshots und Eingaben (XTEST) gehen nur an dieses Fenster, der Desktop bleibt frei; man kann zusehen.
Koordinaten sind Pixel dieses Fensters. `ts_rules` liest Sektionen aus `rules.ini` mit den Firestorm-Änderungen
aus `firestrm.ini` (bzw. `art.ini`/`artfs.ini`, `ai.ini`/`aifs.ini`, `sound.ini` …) direkt aus den MIX-Archiven
(`scripts/mcp/mix.py`, Port von `app/lib/formats/`), `ts_file` extrahiert beliebige Dateien.
Umgebungsvariablen: `TS_DIR`, `STEAM_DIR`, `TS_PROTON`, `TS_DISPLAY`, `TS_APPID`; Log: `$XDG_RUNTIME_DIR/tiberian-sun-mcp.log`.

## Startanimation in Blender bearbeiten

`blender/startup_menu.blend` öffnen oder die Szene neu erzeugen (Scripting-Tab):

```python
PATH = '/pfad/zum/projekt/blender/startup_menu.py'
ns = {'__file__': PATH}
exec(compile(open(PATH).read(), PATH, 'exec'), ns)
ns['build']()       # Modelle, Shader, Animation (6 s, 30 fps)
ns['bake_all']()    # Shader → Texturen (Cycles, GPU empfohlen)
ns['export_glb']()  # → public/models/startup-menu.glb
```

Oder ohne Blender-Oberfläche (Backen dauert mit GPU ca. 15 min):

```bash
Blender -b --factory-startup --python blender/run_pipeline.py
# nur einzelne Objekte neu backen:
Blender -b blender/startup_menu.blend --python blender/run_pipeline.py -- --rebake Plate,PlateOuter
```
