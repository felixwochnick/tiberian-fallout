# Visuelles Referenz-Dossier & Style-Bibel: 5 Benchmark-Modelle

**Projekt:** Tiberian Fallout (`tiberian_sun_models`)  
**Zielstandard:** *Command & Conquer: Tiberian Sun* (Westwood Studios, 1999) × *Firestorm* (Totem Arts Remake-Ästhetik, PBR Hard-Surface)  
**Verwendung:** Verbindliche Vorlage für Higgsfield `generate_image` (lichtneutrale Mehrseiten-Konzeptansichten), Higgsfield `generate_3d` (Baugruppen-Meshes + PBR-Maps) und Blender-Rigging/Material-Setup in den Tasks 5–8 (`MMCH`, `STNK`, `NAOBEL`, `MCV`, `GACNST`).

---

## 1. Globale Design- & Pipeline-Konventionen

### 1.1 Koordinaten, Maßstab & Budgets

| Parameter | Standard-Einheiten & Türme/Fahrzeuge (`MMCH`, `STNK`, `NAOBEL`, `MCV`) | 3×3-Gebäude (`GACNST`) |
|---|---|---|
| **Weltmaßstab** | `1.0` Blender-Einheit = `1` Spielfeldzelle | `1.0` Blender-Einheit = `1` Spielfeldzelle |
| **Achsen (Blender → glTF)** | Blender `+Z` oben, Front `-Y` (= glTF `+Z`), rechts `-X` (= glTF `-X`), Ursprung `(0, 0, 0)` am Boden auf Zellenmitte | identisch |
| **Dreiecks-Budget (Ziel)** | **6.000–14.000 Tris** (nach Blender-Decimate) | **≤ 20.000 Tris** (nach Blender-Decimate) |
| **Textur-Budget** | Max. **1024×1024 px** (BaseColor, Normal, MetallicRoughness, optional Emissive) als WebP/PNG | Max. **1024×1024 px** pro Atlas/Material als WebP/PNG |
| **GLB-Dateigröße** | **1,0–2,2 MB** (Obergrenze **≤ 2,5 MB**), unkomprimierte glTF-Meshpuffer (kein Draco/Meshopt/KTX2) | **1,5–2,8 MB** (Obergrenze **≤ 3,0 MB**), unkomprimiert |
| **Export-Vertrag** | Keine `.001`-Suffixe an Pflicht-Nodes; `walkSpeed`-Extra auf Root (mobile Einheiten); `MAX_SCALE ≤ 20` | Keine geteilten `(Node, Property)`-Kanäle zwischen `Build`, `Idle`, `Deliver`, `Fire` |

### 1.2 Fraktions-PBR-Oberflächenpaletten

Alle Materialien müssen reguläre `MeshStandardMaterial`-kompatible glTF-PBR-Materialien bleiben. Hausfarben-Akzente laufen über `Remap`, Präfix `Remap*` oder `userData.remap === true` (implementiert in `app/lib/game/models.ts` via `applyHouseColour` – vorhandene `map`, `normalMap`, `roughnessMap` und `metalnessMap` bleiben beim Einfärben vollständig erhalten).

#### GDI-Palette (`MMCH`, `MCV`, `GACNST`)
- **Primärpanzerung (Wüstentarnung / verwitterter Stahl):**
  - Grundtöne als Referenz: Sand `#cbb88a` / `#bba57a`, Hell-Sand `#d2bf92`, Khaki `#a08d5e`, Braun `#7a5f45`, Oliv `#5e5c3c`.
  - Für `Remap`-gekoppelte Tarnung: entsättigte/neutrale Grauwert-BaseColor mit `remapLightness`, `remapSaturation`, `remapLuminance` (siehe `blender/GAPILE.py`) oder authentische verwitterte GDI-Sandstahl-Textur mit klaren `Remap*`-Platten.
  - **PBR-Werte:** Roughness `0.65–0.85` (Kratzer an Kanten bis `0.45`), Metallic `0.15–0.35` (Lack über Stahl, abgenutzte Kanten höher).
- **Mechanik, Gelenke & Rahmen (`Steel`, `SteelLight`, `PodDark`):**
  - Gunmetal / dunkler Industriestahl `#4a4d50`, `#2b3036`, hellerer gebürsteter Stahl für Kolben, Läufe und Bolzen `#9da2a6`.
  - **PBR-Werte:** Roughness `0.35–0.50`, Metallic `0.80–0.90`.
- **Warnmarkierungen & Bauhof-Beton:**
  - Schwarz-gelbe Gefahrenstreifen (`HazardYellow` `#e0b21c` + `Dark` `#17181a`), Roughness `0.55–0.75`.
  - Betonplattform (`GACNST` Slab): `#9a9a96` / verwittertes Grau mit Dehnungsfugen, Ölflecken und Kantenabplatzungen, Roughness `0.85–0.95`, Metallic `0.0`.
- **Panzer-Glas / Sichtblöcke (`Windscreen`, `VisionBlock`):**
  - Tiefes Stahlblau `#1a2632` bis `#8fa6b4`, Roughness `0.08–0.15`, Metallic `0.25–0.60`, subtiles Emissive `#22384a`–`#a8c8dc` (`strength 0.4–1.2`).
- **`Remap*`-Teamfarbe (`RemapMatte`, `RemapMetal`):**
  - Gold-Vorschau `#d8b43a`; markante Schulter-, Schienbein-, Geschützhalterungs-, Kranarm- und Hallenwand-Bänder, sodass die Spielerfarbe aus isometrischer Entfernung sofort lesbar ist.
- **Additive Leuchteffekte (`Glow*`):**
  - Präfix `Glow*` (z. B. `GlowFlash`, `GlowAmber`, `GlowRed`) für Three.js `AdditiveBlending`.

#### Nod-Palette (`STNK`, `NAOBEL`)
- **Primärpanzerung & dunkler Sichtbeton (`NodArmour*`, `NodPlate*`, `Nod_*`):**
  - Dunkles Anthrazit-/Graphit-Metall `#232428` (`NodPlateDark`), `#26272b` (`NodArmourDark`), `#3c3d42` (`NodPlate`), `#45474c` (`NodArmour`), Stahl `#64676d` / `#a3a6aa`.
  - Rauer dunkler Sichtbeton (besonders `NAOBEL`-Kuppel & -Schaft): `#4b4c4f` bis `#7b7c7e` mit Regenstreifen und Ruß in Fugen, Roughness `0.85–0.95`, Metallic `0.0`.
  - **Wichtig für `applyHouseColour`:** Nicht-Akzent-Materialien von Nod tragen `userData.nodColour` (Hex-Farbe), damit sie im Spiel unabhängig von der Spielerfarbe dunkel bleiben.
  - **PBR-Werte (Panzerstahl):** Roughness `0.40–0.60`, Metallic `0.50–0.70`, feine Kantenabnutzung und dezente Öl-/Tarnkacheln.
- **`Remap*`-Teamfarbe (`RemapMatte`, `RemapMetal`, `RemapCrystal`):**
  - Karmesinrot-Vorschau `#c42a1c`; für Embleme (Nod-Delta-Platten), Raketenspitzen, Sichelklingen-Innenkante, Turmsockelband und Obelisk-Laserkristall.
- **Schmale Leuchtschlitze & Halos (`LampEmber`, `GlowRed`, `GlowOrange`, `GlowLaser`):**
  - Glühende orange-rote Energieleitungen (`#ff5212` / `#ff6a20`) und schmale rote Sensorlinsen (`#ff2a10` / `#ff3a1c`).
- **Tarnungs-Sonderregel (`STNK`):**
  - Keine `BLEND`-Alpha-Materialien auf Panzerung/Rumpf/Pods! Alle Oberflächen bleiben opake PBR-Materialien, damit Three.js beim Tarnen die Material-Opacity sauber auf `0.35` absenken kann.

### 1.3 Neutrale Studio-Beleuchtungsregeln für Higgsfield `generate_image`

Damit `generate_3d` saubere Albedo-/BaseColor-Maps ohne falsche Schlagschatten, Neon-Farbstiche oder glänzende Reflexionsflecken erzeugt, muss **jeder** `generate_image`-Prompt zwingend folgende Studio-Regeln einhalten:
1. **Hintergrund:** Einfarbiges, gleichmäßiges Neutralgrau (`uniform flat mid-grey studio background #808080`), keine Bodenplatte mit harten Schatten, kein Terrain, kein Himmel.
2. **Licht:** Diffuses, schattenfreies Overcast-Softbox-Licht (`flat shadowless overcast studio lighting, even ambient fill from all angles, zero harsh cast shadows, zero dramatic rim lights, zero colored spotlights`).
3. **Ansichten:** Sauberes orthogonales / leicht perspektivisches **4-Ansichten-Turnaround-Sheet** (`2x2 orthographic turnaround model sheet: front view, side profile view, rear view, and isometric three-quarter view, identical proportions and markings across all four views`).
4. **Oberfläche:** Klare harte Kanten, sichtbare Fugen/Nieten, matte bis seidenmatte Verwitterung ohne verschmolzene „AI-Slop“-Details.

---

## 2. Modell-Dossiers (5 Benchmark-Modelle)

### 2.1 GDI Titan (`MMCH`) – Schwerer zweibeiniger Kampf-Walker

#### Referenzen (Wiki & Totem Arts *Firestorm*)
- **C&C Wiki (Tiberian Sun):** [Titan (Tiberian Sun)](https://cnc.fandom.com/wiki/Titan_%28Tiberian_Sun%29) – Medium Battle Mechanized Walker (Titan Mk. I), ~7,5 m (25 ft) hoch, Nachfolger des GDI Medium Tank, seitenmontierte lasergelenkte 120-mm-Kanone, schwere geländegängige Schreitbeine mit Stampffüßen.
- **Community-Archive:** [CNCNZ.com](https://cncnz.com), [C&C Saga](https://cncsaga.com).
- **Totem Arts *Firestorm* Stil-Referenz:** Geerdete Militär-Industrie-Ästhetik (ähnlich *MechWarrior*-Konstruktionslogik statt dünner *C&C 3*-Proportionen): massiv verstärkte Hydraulikgelenke, sichtbare Kolbenstangen an den Unterschenkeln, verschraubte Schottpanzerung mit feinen Wartungsklappen, abgenutzte Lackkanten und funktionale Geschützwiege.

#### Silhouetten- & Proportionsanker (aus `blender/MMCH.py` & Original)
- **Zellengröße & Höhe:** ~`1.0` Zelle Footprint, Gesamtskalierung `SCALE = 0.86` (~1,3× Höhe des Wolverine `SMECH`).
- **Koordinaten-Anker (`blender/MMCH.py`):**
  - Hüftachse: `HIP_Z = 0.6`, `HIP_X = 0.13`; Oberschenkel `THIGH = 0.28`; Unterschenkel `SHIN = 0.285` (Boden bei `Z = 0`).
  - Torso-Brust (`Chest`): `LOW = 0.58`, `HAT = 0.83`, `HALF = 0.20`, Front `-0.18`, Heck `+0.20`.
  - Überhängender Obertorso („Hut“ / `Hat`): beginnt bei `HAT = 0.83`, Dach `TOP = 0.98` leicht nach hinten abfallend, vorne abgeschrägt bis `FRONT - 0.03 = -0.21` (klare kastenförmige „Kappe“ über der Brust).
- **Ikonische Asymmetrien & Bewaffnung:**
  - **Rechte Seite (`-X`, im Spiel oben links):** Lange, tief sitzende **120-mm-Kanone** (`CANNON = (-0.29, -0.20, 0.71)`, Lauflänge `BARREL = 0.52`) auf langem Seitenausleger (`CannonMount`) mit gepanzertem Mantel, Rauchabsauger (`Evacuator`), 4 Kühlringen, geschlitzter Mündungsbremse, Zieloptik obenauf und Schläuchen zum Torso.
  - **Linke Seite (`+X`):** Abgesetzter **Schulterkasten** (`ShoulderBox`) mit kleinem Sichtblock, rundem Suchscheinwerfer und seitlicher `Remap*`-Panzerplatte + Lüftungsgitter.
  - **Dachaufbauten:** Zentraler, leicht nach hinten versetzter Sensormast mit dunklem Fenster und rotem Warnlicht-Beacon; zwei asymmetrisch hohe Peitschenantennen hinten (`TOP + 0.40` links / `TOP + 0.34` rechts); runde Einstiegsluke links vorne; **3×3-Nebelwerfer** an beiden vorderen Dachecken; Schutzreling hinten links.
  - **Beine & Füße:** Kräftige abgeschrägte Oberschenkel, nach vorn geneigte **Knie-Schilde** (`KneePlate`), sich nach unten verbreiternde Schienbeine mit schrägen `Remap*`-Platten, **offene Doppel-Hydraulikkolben** an der Rückseite und breite flache Füße mit **3 gespreizten Zehen** vorn + **Fersensporn** hinten.

#### Material- & `Remap*`-Zuordnung
- **Wüstentarnung (`Camo_Torso`, `Camo_Thigh*`, `Camo_Shin*`):** Verwitterter GDI-Wüstenstahl (`Sand`/`Khaki`/`Olive`) mit Ruß um die Lüftergitter und Mündungsbremse.
- **`Remap*`-Akzente:** Brustband (`ChestBand`), Schulterkasten-Seitenplatte (`ShoulderPanel`), Kanonenhalterungs-Außenplatte (`MountPanel`), Oberschenkel-Frontplatten, Knie-Streifen, Schienbein-Frontplatten, Hüftgelenk-Kappen.
- **Emissive / Glas:** Bläulich-graue Sichtblöcke (`VisionBlock`), grüne Status-LEDs, roter Dach-Beacon, weißer Suchscheinwerfer, `GlowFlash` an der Mündung (`Flash`, außerhalb `Fire` auf `0.001` skaliert).

#### Higgsfield `generate_image`-Prompt-Vorlage (Neutral-Studio)
```text
2x2 orthographic turnaround model sheet (front view, left and right side profile views, rear view, and isometric three-quarter view) of a GDI Titan Mk. I bipedal military combat walker mech inspired by Command & Conquer Tiberian Sun and Totem Arts Firestorm. Heavy industrial military sci-fi hard-surface design, approx 7.5 meters tall, wide blocky torso with a bevelled overhanging upper cap-like hood housing twin rear whip antennas, central sensor mast with red beacon, hatch, and triple smoke dischargers on front corners. Asymmetric loadout: heavy long-barrel 120mm side-mounted cannon with muzzle brake, bore evacuator, sight housing, and hoses on its right torso side (-X); boxy armored shoulder pod with small vision slit and round searchlight on its left torso side (+X). Thick armored pelvis, angled heavy thighs, slanted knee shields, rear hydraulic pistons, and wide flat three-toed feet with rear heel spurs. Weathered desert tan and khaki painted steel armor with subtle edge chipping, gunmetal mechanical joints, olive maintenance panel, and clear golden-yellow team accent plates on chest band, left shoulder pod, gun mount, and shins. Uniform flat mid-grey studio background #808080, flat shadowless overcast studio lighting, even ambient illumination, zero hard cast shadows, zero dramatic rim lighting, crisp hard edges and consistent proportions across all four views.
```

#### Geplanter Baugruppen-Split (`generate_3d` & Blender-Rigging)
1. **Baugruppe A (`generate_3d`):** **Torso + Schulterbox + Kanonengehäuse (`CannonMount`)** – *ohne* dünne Antennen und *ohne* Kanonenrohr (damit der Lauf in Blender als präziser Zylinder sauber rückstoßfähig bleibt).
2. **Baugruppe B (`generate_3d`):** **Ein vollständiges Bein** (Oberschenkel, Knie-Schild, Unterschenkel + hintere Kolben-Führung, 3-Zehen-Fuß) in neutraler Standpose; in Blender an den Gelenken geschnitten, sauber auf `HIP_Z = 0.6` / `THIGH = 0.28` / `SHIN = 0.285` skaliert und für Links/Rechts gespiegelt (`100 %` Symmetrie).
3. **Präzisionsteile direkt in Blender:** Zylindrischer 120-mm-Lauf + Mündungsbremse (`Cannon`, Origin exakt am Verschluss `CANNON`), `Flash`-Mündungsblitz (`GlowFlash`), feine Peitschenantennen, Sensormast-Beacon und saubere `Remap*`-Platten.
4. **Vertrags-Nodes & Clips (`walker.py`):** Root (`walkSpeed`), `Body`, `HipL/R → KneeL/R → AnkleL/R`, `Cannon`, `Flash`. Clips: `Idle` (2 s Loop), `Walk` (1,6 s Loop, 48 Frames, fußrutschfrei), `Fire` (1 s One-Shot, 30 Frames, Rückstoß entlang `+Y`).

---

### 2.2 Nod Stealth-Panzer (`STNK`) – Flacher Tarn-Raketenpanzer

#### Referenzen (Wiki & Totem Arts *Firestorm*)
- **C&C Wiki (Tiberian Sun):** [Stealth tank (Tiberian Sun)](https://cnc.fandom.com/wiki/Stealth_tank_%28Tiberian_Sun%29) – 2. Generation („Ezekiel’s Wheel“), extrem flacher, keilförmiger Tarnpanzer mit Twin-Dragon-TOW-Raketenstartern gegen Boden- und Luftziele; muss zum Feuern enttarnen.
- **Community-Archive:** [CNCNZ.com](https://cncnz.com), [Sketchfab / ArtStation Nod Stealth Tank Referenzen](https://www.artstation.com).
- **Totem Arts *Firestorm* Stil-Referenz:** Stealth-Kampfflugzeug-inspirierte Hard-Surface-Facettierung (F-117-Anmutung) mit scharfen Schrägkanten, Stealth-Verbundplatten in dunklem Graphit/Anthrazit, realistischer Metall-Abnutzung an den Laufwerken, glühenden orange-roten Energieleitungen (Tarngenerator-Conduits) und funktionalen Doppel-Raketenwerfer-Bänken.

#### Silhouetten- & Proportionsanker (aus `blender/STNK.py` & Original)
- **Zellengröße & Skalierung:** ~`1.0` Zelle Footprint (`SCALE = 1.0`).
- **Koordinaten-Anker (`blender/STNK.py`):**
  - Rumpf („Schildkröten-Panzer“ / facettierter Keil): Länge `y = -0.455` (Nase) bis `+0.41` (Heck), Breite im unteren Rock bis `±0.18`, flaches Dach bei `z = 0.262`.
  - **4 separate Ketten-Pods (verbindlicher Game-Vertrag aus `STNK.py` & Design-Spec!):** Je zwei vorn (`POD_Y = -0.29`) und hinten (`POD_Y = +0.27`), seitlich ausgestellt bei `POD_X = ±0.25`, Länge `POD_LENGTH = 0.29`, Kettenbreite `TRACK_WIDTH = 0.105`, Höhe `TRACK_HEIGHT = 0.12`, jeweils auf 2 massiven Querstreben + Hydraulik-Stößeln am Rumpf befestigt, mit 3 sichtbaren Laufrollen (`WHEEL = 0.045`) unterhalb der Pod-Schürze.
  - **Heck-Raketenwerfer (`Turret` → `Cannon`):** Sitzt erhöht auf dem hinteren Rumpfdeck (`MOUNT = (0, 0.165, 0.318)`), Größe `LAUNCHER = (0.21, 0.25, 0.08)` mit zwei Bänken à **3 Raketenrohren** (`TUBES_X = 0.023, 0.052, 0.081` pro Seite), sodass die roten Gefechtsköpfe vorn sichtbar sind.
- **Ikonische Merkmale & Details:**
  - Tief heruntergezogene, schräge Frontglacis mit schmalem dunklem Cockpit-Glas und roten Sensor-Schlitzen.
  - Glühende orange-rote Energie-Conduits entlang der oberen Rumpfschultern (Tarngenerator-Spulen).
  - Rote Nod-Emblem-Platten an den Rumpfflanken und schmale rote Lampenleisten an der Schürze zwischen den Pods; innere rote Linsen an den Ketten-Pods, vordere Marker-Lichter und belüftetes Motordeck am Heck.

#### Material- & `Remap*`-Zuordnung
- **Rumpf & Pods:** Dunkler Graphit-/Anthrazit-Stahl (`NodArmour` `#45474c`, `NodArmourDark` `#26272b`) mit `userData.nodColour`; **zwingend opake PBR-Materialien (kein `BLEND`)**, da der In-Game-Tarneffekt per `material.opacity = 0.35` blendet.
- **`Remap*`-Akzente:** Flanken-Emblemplatten am Rumpf, Oberseiten-Platten der 4 Ketten-Pods, zentrale Deckplatte auf dem Raketenwerfer und die 6 Raketennasen in den Rohren.
- **Emissive / Glas:** Tiefdunkles Cockpit-Glas (`Canopy`), schmale rote Sensor- und Hecklichter (`LampRed`), orange glühende Schulter-Conduits (`GlowOrange` oder leicht emissives PBR-Material), `FlashL` und `FlashR` (`GlowFlash`).

#### Higgsfield `generate_image`-Prompt-Vorlage (Neutral-Studio)
```text
2x2 orthographic turnaround model sheet (front view, side profile view, rear view, and isometric three-quarter view) of a Brotherhood of Nod Stealth Tank ("Ezekiel's Wheel") inspired by Command & Conquer Tiberian Sun and Totem Arts Firestorm. Low-profile, aggressively faceted F-117 stealth-style armored wedge hull in matte dark charcoal and graphite stealth composite plates with sharp bevelled angles, recessed dark cockpit canopy on the sloped front glacis, vented rear engine deck, and narrow glowing orange-red stealth generator conduits along the upper shoulders. Four separate, heavily armored outrigger track pods mounted cleanly at the four corners on twin steel struts, each pod showing three exposed road wheels beneath its side skirt. A low boxy twin-bank missile launcher mounted on the raised rear deck with 6 forward-facing missile tubes (3 left, 3 right) showing crimson missile warheads inside, plus crimson Nod flank plates and small red sensor slits. Uniform flat mid-grey studio background #808080, flat shadowless overcast studio lighting, even ambient fill, zero hard cast shadows, crisp panel lines and subtle metallic edge wear across all four views.
```

#### Geplanter Baugruppen-Split (`generate_3d` & Blender-Rigging)
1. **Baugruppe A (`generate_3d`):** **Zentraler Facetten-Rumpf (`Hull`)** – *ohne* Ketten-Pods und *ohne* Raketenwerfer, damit die Zwischenräume zu den Pods sauber bleiben.
2. **Baugruppe B (`generate_3d`):** **Ein gepanzerter Ketten-Pod inkl. Halterungsstreben** – in Blender dupliziert und exakt auf `(±0.25, -0.29 / +0.27)` gespiegelt; die **12 Laufrollen** (3 je Pod) bleiben separate drehbare Objekte für `Walk`.
3. **Baugruppe C (`generate_3d`):** **Raketenwerfer-Gehäuse** – in Blender in `Turret` → `Cannon` eingehängt, mit sauber getrennten rückstoßfähigen Bänken `PodL` / `PodR` und `FlashL` / `FlashR` für abwechselndes Feuern.
4. **Vertrags-Nodes & Clips (`nodvehicle.py`):** Root (`walkSpeed`), `Turret` (statisch im Clip, vom Spiel gedreht), `Cannon` (vom Spiel geneigt), `FlashL`, `FlashR`, 12 `Wheel*`-Nodes. Clips: `Idle` (2 s Loop, leichtes Motor-Vibrieren), `Walk` (20 Frames Loop, Laufrollen drehen), `Fire` (18 Frames One-Shot, linke dann rechte Bank).

---

### 2.3 Nod Obelisk des Lichts (`NAOBEL`) – Verteidigungsturm

#### Referenzen (Wiki & Totem Arts *Firestorm*)
- **C&C Wiki (Tiberian Sun):** [Obelisk of Light (Tiberian Sun)](https://cnc.fandom.com/wiki/Obelisk_of_Light_%28Tiberian_Sun%29) – `NAOBEL`, 2×2-Zellen-Verteidigungsstruktur der 2. Generation; markant gedrungener, schwerer und industrieller als die schlanke *Tiberian-Dawn*-Version, mit wuchtiger Sockelbasis, umgreifendem Bogen/Sichelklinge, geneigtem segmentiertem Schaft und einem Lade-/Fokussierkristall zwischen Zangen an der Spitze (Lade-Animation wurde im *Firestorm*-Add-on finalisiert).
- **Totem Arts *Firestorm* Stil-Referenz:** Brutalistischer Nod-Industrie-Tempel: gegossener dunkler Sichtbeton mit Schalungsfugen, Regenablaufspuren und vernieteten Stahlmanschetten, kontrastiert durch eine scharfkantige metallische Sichelklinge und einen tiefrot leuchtenden, mehrflächigen Laserkristall mit sichtbar aufladender Energieschiene.

#### Silhouetten- & Proportionsanker (aus `blender/NAOBEL.py` & Original)
- **Zellengröße:** **2 × 2 Zellen** (`(-1..+1, -1..+1)`), Ursprung `(0, 0, 0)` in der Fundamentmitte; im Spiel zeigt Front `-Y` nach unten links, `+X` nach unten rechts.
- **Asymmetrisches Layout (`blender/NAOBEL.py`):**
  - **Kuppel & Fundament (vorne links zentriert bei `C = (-0.18, -0.18, 0)`):** Flaches Fundament (`FOOTING = 0.04`), 10-seitige gestufte Betonkuppel (`DOME_TOP = 0.48`, `TIERS` von Radius `0.72` auf `0.38` verjüngt), umlaufendes Nietenband, zwei Lamellenlüfter und vorn eine hexagonale `Remap*`-Platte mit Nod-Delta.
  - **Große Sichelklinge (`Blade`):** Umfasst die Kuppel von links vorn (`215°`) im Bogen um die Rückseite bis weit nach rechts hinten (`30°`, `BLADE_R = 0.47 → 1.25`, Dicke `BLADE_W = 0.23`, Scheitelhöhe `0.65`, Spitze bei `0.15`), gestützt von einer gefederten Außenstrebe; charakteristische rote Innenkante (`Remap*`).
  - **Geneigter Obelisk-Schaft (`Tower` / `TowerLift`):** Steht auf dunklem Sockel mit rotem Band auf der Kuppel und **neigt sich weit nach hinten rechts über die Sichelklinge**; quadratisch-abgefaster, nach oben verjüngter, segmentierter Betonschaft mit dunklen Stahlmanschetten, Nieten und einer gerippten **Lade-Lüfterschiene** auf der Oberseite.
  - **Kopf & Kristall:** Dunkle Doppel-Zangen (`Prong`) umgreifen den sechseckigen, zweistufig zugespitzten roten **Laserkristall** (mit kleinem Nebensplitter).

#### Material- & `Remap*`-Zuordnung
- **Beton (Kuppel, Fundament, Turmschaft):** Dunkelgrauer bis mittelgrauer Sichtbeton (`#4b4c4f` bis `#7b7c7e`, `nodColour: '#ffffff'` bei gebackener Textur bzw. feste `nodColour`-Graustufen), Roughness `0.88–0.95`, Metallic `0.0`.
- **Stahlmanschetten, Zangen & Sichelklinge:** Dunkler Nod-Stahl (`NodPlate` `#3c3d42`, `NodPlateDark` `#232428`, `NodSteel` `#64676d`), Roughness `0.40–0.60`, Metallic `0.55–0.75`.
- **`Remap*`-Akzente:** Sechseckige Front-Emblemplatte, Innenkante der Sichelklinge, Leuchtband am Turmfuß, vor allem aber `RemapCrystal` (glänzender, leicht transluzent/emissiv wirkender Laserkristall mit PBR-Normalfacetten).
- **Additive `Glow*`-Elemente (in Blender als einfache Hüllen/Kugeln):** `BandGlow` (am Turmfuß), `ChargeGlow` (läuft in `Fire` die Schiene hoch), `CrystalGlow` (lädt um den Kristall auf) und `Flash` (Entladung an der Kristallspitze).

#### Higgsfield `generate_image`-Prompt-Vorlage (Neutral-Studio)
```text
2x2 orthographic turnaround model sheet (front view, side profile view, rear view, and isometric three-quarter view) of a Brotherhood of Nod Obelisk of Light defensive laser tower inspired by Command & Conquer Tiberian Sun and Totem Arts Firestorm. Brutalist industrial dark sci-fi architecture on a 2x2 concrete footing. Off-center front-left faceted 10-sided dark grey concrete dome with rivet skirt, slatted vents, and a crimson hexagonal Nod delta emblem plate on the front. Sweeping around the back to the right is a massive curved dark steel crescent sickle blade with a bright crimson inner edge and an outer support strut. Rising from a socket with a glowing crimson collar band on the dome and leaning steeply back-right over the crescent blade is a segmented square tapered concrete obelisk shaft with dark riveted steel collars, dark vertical spines, and a ribbed cooling/charge rail along its upper front face. Twin dark steel prongs at the apex clamp a sharp faceted glowing crimson laser crystal with a small side shard. Uniform flat mid-grey studio background #808080, flat shadowless overcast studio lighting, even ambient illumination, zero hard cast shadows, weathered concrete streaks and chipped dark metal edges across all four views.
```

#### Geplanter Baugruppen-Split (`generate_3d` & Blender-Rigging)
1. **Baugruppe A (`generate_3d`):** **Fundament + 10-seitige Betonkuppel** (inkl. Lüfter, Nieten, Emblem-Platte).
2. **Baugruppe B (`generate_3d`):** **Sichelklinge (`Blade`) inkl. Stützstrebe** – muss zwingend getrennt vorliegen, damit sie in `Build` von unterhalb der Kuppel hochfahren und um `80°` ausschwenken kann!
3. **Baugruppe C (`generate_3d`):** **Segmentierter Obelisk-Schaft inkl. Manschetten & Spitzen-Zangen (`TowerLift`)** – senkrecht generiert, in Blender um `-LEAN` geneigt und in `Build` axial aus dem Sockel gefahren.
4. **Präzisionsteile in Blender:** Sechseckiger `RemapCrystal`-Kristall + Nebensplitter (`CrystalHolder`) sowie `Flash`, `CrystalGlow`, `ChargeGlow`, `BandGlow` und blinkende `DomeLamp*`.
5. **Vertrags-Nodes & Clips (`nodstructure.py`):** `Build` (72 Frames One-Shot), `Idle` (60 Frames Loop: `BandGlow` + `DomeLamp*`), `Fire` (36 Frames One-Shot: `ChargeGlow` → `CrystalGlow` → `Flash`). **Strikte Regel:** Kein `(Node, Property)`-Kanal in mehr als einem Clip; kein in `Idle`/`Fire` animiertes Kind unter einem in `Build` auf `0.001` skalierten Parent (`DomeGroup` und `TowerLift` fahren per `location` hoch, nicht per `scale = 0.001`!).

---

### 2.4 GDI Mobiles Baufahrzeug (`MCV`) – Schwerer Basistransporter

#### Referenzen (Wiki & Totem Arts *Firestorm*)
- **C&C Wiki (Tiberian Sun):** [Mobile construction vehicle (Tiberian Sun)](https://cnc.fandom.com/wiki/Mobile_construction_vehicle_%28Tiberian_Sun%29) – Schwer gepanzertes, unbewaffnetes Ketten-/Mehrachs-Pionierfahrzeug der 2. Generation; deutlich massiver und wuchtiger als das *Tiberian-Dawn*-Vorbild, ausgelegt für verseuchtes Tiberium-Gelände; faltet sich direkt zum GDI Construction Yard (`GACNST`) auseinander.
- **Community-Archive:** [CNCNZ.com](https://cncnz.com), [C&C Saga](https://cncsaga.com).
- **Totem Arts *Firestorm* Stil-Referenz:** Schweres Bergbau-/Pioniergerät (CAT-Minenkipper meets Militärtransporter): fette geschützte Ketten-Pods mit Sichtfenstern auf Laufrollen, gepanzerte schräge Kabinenverglasung mit Überroll-Schutzbügeln, hydraulische Kransättel, schwarz-gelbe Baustellen-Stoßstange und stark beanspruchte Industrielackierung.

#### Silhouetten- & Proportionsanker (aus `blender/MCV.py` & `GACNST.py`)
- **Zellengröße & Abmessungen (`blender/MCV.py`):**
  - Footprint ca. `1.1 × 1.5` Zellen: Rumpf `HULL = (-0.74, +0.74)` (Länge `1.48`), Gesamtbreite über Ketten-Pods `POD_X = ±(0.335..0.55)` (`1.10`), Deckhöhe `DECK = 0.30`, Kabinenoberkante `0.47`.
  - **4 gepanzerte Ketten-Pods an den Ecken:** Zentren bei `POD_Y = (-0.52, +0.50)`, geschrägte Vorder- und Rückenden, Deckplatten, seitliche `Remap*`-Streifen, 3 sichtbare Laufrollen (`WHEEL_RADIUS = 0.055`) pro Pod (insgesamt 12 Räder).
  - **Markante Links/Rechts-Asymmetrie auf dem Deck:**
    - **Linke Deckhälfte (`-X`):** Gefalteter **4-stufiger Teleskop-Kranarm** (`BOOM_PIVOT = (-0.19, 0.58, 0.40)`, Gesamtlänge `BOOM_LENGTH = 1.20`) nach vorne auf zwei Kransättel abgelegt, mit Drehkranz hinten, grauen Spannbügeln, Manschetten und Seilrolle an der Spitze.
    - **Rechte Deckhälfte (`+X`):** Vorne die gepanzerte **Fahrerkabine** (`CAB = (0.02, 0.30)`) mit stark geneigter Frontscheibe, Blendschutz-Visor, Scheinwerfern, Kühlergrill, Antenne und blinkendem **orangenem Warnlicht (`Beacon`)**; direkt dahinter das halbzylindrische, gerippte **Glasdach des Mannschaftsraums** (`CANOPY_X = 0.165`) und ganz hinten das erhöhte **Motordeck** mit Lüftungsgittern und doppelten Auspuffrohren.
  - **Vorn & Seiten:** Breite schwarz-gelbe **Warn-Stoßstange** vorn (`-Y`), seitliche Gerätekästen zwischen vorderen und hinteren Pods; **Split-Ebene `SPLIT = 0.04`** teilt vordere Kran-Hälfte und hintere Rumpf-Hälfte für `GACNST`.

#### Material- & `Remap*`-Zuordnung
- **Rumpf, Kabine, Pods & Ausleger:** Verwitterte GDI-Sand-/Wüstenlackierung (`Camo_HullFront`, `Camo_HullRear`, `Camo_Boom`) mit Kratzern an Kanten, Staub in Vertiefungen und Öl auf dem Motordeck.
- **`Remap*`-Akzente:** Seitliche Streifen auf allen 4 Ketten-Pods, Querband an der Kabinenrückseite, Manschettenband am Kran-Basis-Segment, Heckband.
- **Laufwerke, Ausleger-Fittings & Details:** Dunkle Gummiketten (`Track` `#25231f`), grauer Kranstahl (`CraneGrey` `#9c9e9a`), Stahl-Laufrollen mit Speichen, gelb-schwarze Stoßstange (`HazardYellow`), bläuliches Kabinen-/Dachglas (`Windscreen`), orange blinkendes Dach-Beacon (`LampAmber` + `GlowAmber`).

#### Higgsfield `generate_image`-Prompt-Vorlage (Neutral-Studio)
```text
2x2 orthographic turnaround model sheet (front view, left and right side profile views, rear view, and isometric three-quarter view) of a GDI Mobile Construction Vehicle (MCV) inspired by Command & Conquer Tiberian Sun and Totem Arts Firestorm. Massive low-slung heavy armored engineering crawler, approx 1.1 x 1.5 ratio footprint. Wide flat hull flanked by four large corner armored track pods with sloped ends, top access plates, side yellow-gold team stripes, and three visible spoked road wheels under each pod. Clear asymmetric upper deck: on the left side (-X), a long folded 4-stage telescoping box crane boom with dark top panels, metal collars, and front pulley resting forward on a rear turntable and deck saddles; on the right side (+X), a sloped armored driver cab at the front with split armored windshield, visor, headlights, amber roof beacon, and antenna, followed by a ribbed semi-cylindrical crew canopy and a raised rear engine deck with twin exhaust pipes and cooling grilles. Heavy yellow-and-black hazard-striped front bumper and side equipment boxes between the pods. Weathered GDI desert tan painted steel with subtle mud/dust grime near tracks, gunmetal frames, and crisp golden-yellow team accent stripes. Uniform flat mid-grey studio background #808080, flat shadowless overcast studio lighting, even ambient fill, zero hard cast shadows, consistent proportions across all four views.
```

#### Geplanter Baugruppen-Split (`generate_3d` & Blender-Rigging)
**Kritische Architekturregel:** `MCV.py` exportiert die gemeinsame Funktion `vehicle(m, root, prefix='')`, die 1:1 von `GACNST.py` für Frame 0 des `Build`-Clips aufgerufen wird! Deshalb **muss** `MCV` modular in exakt diese Baugruppen gesplittet werden:
1. **Baugruppe A (`generate_3d`):** **Ein gepanzerter Ketten-Pod** (gespiegelt/dupliziert auf alle 4 Ecken, zugeordnet zu Front- oder Heck-Hälfte je nach `y < 0` vs `y > 0`, plus 12 separat gedrehte `Wheel*`-Nodes).
2. **Baugruppe B (`generate_3d`):** **Vordere Rumpf- & Kabinen-Hälfte (`y ≤ SPLIT = 0.04`)** – bleibt beim Bauhof-Deploy erhalten und fährt als Kran-Basis nach `CRANE_SPOT = (0.6, -0.62, 0)`.
3. **Baugruppe C (`generate_3d`):** **Hintere Rumpf- & Motordeck-Hälfte (`y ≥ SPLIT = 0.04`)** – sinkt beim Bauhof-Deploy in das Betonfundament ein.
4. **Baugruppe D (`generate_3d`):** **4-stufiger Teleskop-Kranarm (`Boom`)** – sauberer Ursprung bei `BOOM_PIVOT = (-0.19, 0.58, 0.40)` und Länge `BOOM_LENGTH = 1.20` (unverzichtbar für `GACNST.reach(PICK)` und `HATCH`!).
5. **Vertrags-Nodes & Clips:** Root (`walkSpeed`), `Body`, `Beacon` (blinkt in `Idle`), 12 `Wheel*` (drehen in `Walk`).

---

### 2.5 GDI Bauhof (`GACNST`) – 3×3-Konstruktionshalle & Kran

#### Referenzen (Wiki & Totem Arts *Firestorm*)
- **C&C Wiki (Tiberian Sun):** [Construction yard (Tiberian Sun)](https://cnc.fandom.com/wiki/Construction_yard_%28Tiberian_Sun%29) – Zentrales 3×3-Basisgebäude, entfaltet aus dem MCV; in *Tiberian Sun* eine markante asymmetrische Bogenhalle mit starker Außenverrippung, Wellblechfeldern, Schrägdach rechts mit Abluftschacht und Dachlüftern, offener Frontrampe, sowie einem permanenten schwenkbaren Baukran und einer Bodenluke, durch die fertige Gebäude-Kisten angeliefert/abgesenkt werden.
- **Community-Archive:** [CNCNZ.com](https://cncnz.com), [C&C Saga](https://cncsaga.com).
- **Totem Arts *Firestorm* Stil-Referenz:** Echte Schwerindustrie-Montagehalle: rauer gegossener Betonboden mit Ölspuren und Verschleiß, massive gekrümmte Stahlträger-Rippen, verwitterte Wellblech-Buchten, schwere Abluft-Lamellen, detaillierte Industrieventilatoren und ein kraftvoller mobiler Baukran (aus der MCV-Front).

#### Silhouetten- & Proportionsanker (aus `blender/GACNST.py` & Original)
- **Zellengröße & Fundament (`Slab`):** **3 × 3 Zellen** (`half = 1.47`, Frontecken bei `cut = 0.42` abgeschrägt, Höhe `SLAB = 0.04`).
- **Asymmetrischer Hallen-Querschnitt (`FRONT = -0.45` bis `BACK = +1.40`, `6` Rippen `RIBS`):**
  - **Linke Seite (`X = -1.40` bis `-0.42`):** Viertel-elliptischer Bogen vom Boden bis `SHOULDER = (-0.42, 1.00)`, weiter leicht ansteigend zum **First (`RIDGE = (-0.08, 1.10)`)**. Besteht aus **6 markanten Außenrippen** und dazwischen gespannten **gewellten grauen Dachpaneelen**.
  - **First & Rückseite:** Lauflicht-Reihe aus **6 amberfarbenen Lampen** entlang des Firsts (`RIDGE + 0.07`), dicker **Schornstein** + dünnes **Abgasrohr** hinten auf der Rundung.
  - **Rechte Seite (`X = -0.08` bis `+1.40`):** Gerade abfallendes **Schrägdach** (`RIDGE → (0.20, 0.86) → (0.74, 0.50)`) mit **3 eingelassenen Dachventilatoren** und einem hervorspringenden **Lüftungsschacht mit grauer gerippter Hutze** (`HOOD`) + Lamellen; darunter eine kurze senkrechte Wand (`X = 0.80`) mit `Remap*`-Band und **2 abgetreppten Bodenstufen** bis `X = 1.40`.
  - **Offene Hallenfront (`Y = -0.45`) & Vorfeld:** Blick ins Halleninnere mit gelagerter **Kisten-Pyramide** und nächster Greif-Kiste bei `PICK = (-0.62, -0.42, 0)`.
  - **Vorderes Arbeitsfeld (`Y < -0.45`):**
    - Rechts vorn (`CRANE_SPOT = (0.60, -0.62, 0)`): Die **vordere MCV-Hälfte** mit aufgesetztem Drehkranz (`CRANE_PIVOT = (-0.1, 0, 0.38)`) und dem gehobenen MCV-Teleskopkran inkl. Seil + 4-Finger-Greifklaue (`CLAW = 0.18`).
    - Links vorn (`HATCH = (-0.45, -1.00, 0)`): Quadratische **Bodenluke** mit schwarz-gelbem Warnrahmen und zwei seitlich auffahrenden Schiebetoren.

#### `MCV` ↔ `GACNST` Frame-0-Kontinuitätsvertrag (KRITISCH)
- Auf **Frame 0 von `Build`** muss im Zentrum `(0, 0, 0)` exakt das stehende `MCV` aus `MCV.vehicle()` stehen (Ausrichtung `-Y`).
- Zwischen Frames `0..22`: Hintere Rumpfhälfte sinkt unter das sich ausbreitende Betonfundament (`-0.45`), die vordere Hälfte fährt nach `CRANE_SPOT`, der Kranarm verschiebt sich von `mcv.BOOM_PIVOT` auf `CRANE_PIVOT` und schwenkt/hebt sich über `HATCH`.
- Die Abmessungen `CRANE_SPOT`, `CRANE_PIVOT`, `mcv.BOOM_LENGTH = 1.2`, `PICK = (-0.62, -0.42, 0)` und `HATCH = (-0.45, -1.0, 0)` **dürfen nicht ohne gleichzeitige Anpassung beider Skripte verändert werden**, sonst greift der Kran in `Deliver` daneben oder der `deploy()`-Übergang springt!

#### Material- & `Remap*`-Zuordnung
- **Beton-Slab (`Slab`):** Verwitterter grauer Beton (`#9a9a96` mit Dehnungsfugen, Ölflecken, Fahrspuren um `CRANE_SPOT` und Luke).
- **Hallen-Außenhaut (`Camo_RightSide`, `Camo_ShaftBody`, `Ribs`):** Verwitterte GDI-Wüstenpanzerung (`Sand`/`Khaki`/`Olive`) kombiniert mit gewellten grauen Industriepaneelen (`RoofPanel` `#8b8d88`) zwischen den Rippen.
- **`Remap*`-Akzente:** Streifen an der rechten Seitenwand, Band am Schornstein, `Remap`-Teile der übernommenen MCV-Front & des Kranarms.
- **Warnmarkierungen & Details:** Gelb-schwarze Umrandung der Bodenluke (`HazardYellow`/`Dark`), braun-olive Holzkisten (`Crate` `#80603a`, `CrateFrame` `#4f3a22`), First-Lampen (`LampAmber` + `GlowAmber`).

#### Higgsfield `generate_image`-Prompt-Vorlage (Neutral-Studio)
```text
2x2 orthographic turnaround model sheet (front view, left and right side profile views, rear view, and isometric three-quarter view) of a GDI Construction Yard (GACNST) 3x3 base building inspired by Command & Conquer Tiberian Sun and Totem Arts Firestorm. Heavy industrial military fabrication hall on a chamfered dark concrete 3x3 slab. Asymmetric cross-section: on the left side, a curved quarter-arch vaulted roof rising to an off-center high ridge, formed by 6 heavy exterior structural ribs and corrugated grey metal bay panels between them, with a thick smokestack and thin exhaust pipe on the rear curve and amber warning beacons along the ridge; on the right side, a straight sloped roof containing three circular recessed exhaust fans and a prominent louvered ventilation shaft with a ribbed grey hood, stepping down via a short vertical wall and two concrete steps. Open front bay revealing stacked supply crates inside. In the front-right courtyard stands the deployed front half of the GDI MCV serving as a permanent wheeled crane base with its raised 4-stage telescoping boom and claw hook aimed over a yellow-black hazard-framed floor hatch in the front-left courtyard. Weathered GDI desert tan steel, corrugated galvanized metal, worn concrete with expansion joints, and golden-yellow team accent bands on the side wall, smokestack, and crane. Uniform flat mid-grey studio background #808080, flat shadowless overcast studio lighting, even ambient illumination, zero hard cast shadows across all four views.
```

#### Geplanter Baugruppen-Split (`generate_3d` & Blender-Rigging)
Da `GACNST` 3 komplexe, überlagerte Animations-Clips (`Build`, `Idle`, `Deliver`) fährt und auf Frame 0 exakt dem `MCV` entsprechen muss, kommt ein **modularer Hybrid-Ansatz** zum Einsatz:
1. **MCV-Kran-Unterbaugruppen (direkt wiederverwendet aus `MCV.vehicle()`):** Garantiert 100 % visuelle & geometrische Kontinuität bei `deploy()` und `Deliver`.
2. **Prozedural geriggte Hallen-Architektur in Blender mit Higgsfield-PBR-Materialien (1024×1024 BaseColor/Normal/Roughness/Metallic):**
   - `Slab` (Betonplattform mit Fugen-PBR)
   - `Ribs` (6 einzeln einschwenkende Hallenrippen) + `Bays` (Wellblech-Dachbuchten)
   - `RightSideGroup` (Schrägdach, Seitenwand, Stufen)
   - `BackWall` + `FrontFrame` + `Hatch` (Schiebedeckel für `Deliver`)
3. **Hero-Detail-Props (`generate_3d` separat generiert & auf bestehende Nodes gemountet):**
   - **Lüftungsschacht-Hutze (`Hood` / `ShaftBody`)** auf dem Schrägdach
   - **Schornstein- & Aggregat-Sektion (`Chimney`)** hinten links
   - **Dachventilator-Gehäuse (`FanHousing` ×3)** mit separaten in Blender gedrehten Rotorblättern (`Idle`)
   - **Kisten-Stapel (`CratePile`)** & Greif-Kiste (`NextCrate` / `CarriedCrate`)
4. **Vertrags-Clips & Kanaltrennung:**
   - `Build` (112 Frames One-Shot): Slab → MCV-Split & Kran-Ausfahrt → rechte Halle → Rippen von hinten nach vorn → Paneele → Frontrahmen → Lüfter/Lampen/Schornstein/Kisten.
   - `Idle` (60 Frames Loop): 3 Lüfter-Rotoren (`rotation_euler`), 6 First-Lauflichter (`scale`), MCV-Kran-Beacon (`scale`).
   - `Deliver` (140 Frames One-Shot): `CraneMount`, `HookMove`, `CraneCable`, `CraneClaw`, `CarriedCrate`, `NextCrate`, `HatchCoverL/R`. Kein Kanal überschneidet `Build` oder `Idle` (`test/models.test.ts`).

---

## 3. Checkliste für Tasks 5–8 (Vor Export & Abnahme)

- [ ] **Lichtneutrale Referenzen prüfen:** Keine harten Schlagschatten oder bunten Lichtreflexe in der Higgsfield-BaseColor sichtbar.
- [ ] **Ausrichtung & Maßstab:** Front zeigt exakt entlang `-Y` (glTF `+Z`), Boden liegt auf `Z = 0`, Zell-Footprints stimmen mit den Spielwerten überein.
- [ ] **Budgets eingehalten:** `MMCH`/`STNK`/`NAOBEL`/`MCV` ≤ 14.000 Tris & ≤ 2,5 MB GLB; `GACNST` ≤ 20.000 Tris & ≤ 3,0 MB GLB; Texturen ≤ 1024×1024 px.
- [ ] **Material-Vertrag:** Teamfarben auf `Remap*` / `userData.remap = true`; additive Halos auf `Glow*`; Nod-Basis auf `nodColour`; `STNK` ohne `BLEND` Alpha.
- [ ] **Animations-Vertrag:** `walkSpeed` auf mobilen Einheiten gesetzt; keine `.001`-Node-Duplikate an Pflicht-Nodes; `pnpm test` (`test/models.test.ts`) und `pnpm typecheck` bestehen vollständig.
