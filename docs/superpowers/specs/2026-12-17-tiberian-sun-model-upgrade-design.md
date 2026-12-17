# Design: Tiberian-Sun-3D-Modelle & Spielatmosphäre (Benchmark-Pipeline)

**Datum:** 2026-12-17  
**Projekt:** Tiberian Fallout (`tiberian_sun_models`)  
**Scope:** Projekt-Meilenstein 1 – 5 Benchmark-Modelle (`MMCH`, `STNK`, `NAOBEL`, `MCV`, `GACNST`) + Hybrid-Asset-Pipeline (Higgsfield + Blender) + Atmosphären-Beleuchtung im Renderer

---

## 1. Ziel & Warum

Die aktuell rund 90 prozeduralen 3D-Modelle in `public/models/` erfüllen zwar die spielmechanischen Anforderungen, wirken im Spiel aber noch etwas „billig“ und transportieren die düstere, abgenutzte Militär-Sci-Fi-Atmosphäre von *Command & Conquer: Tiberian Sun* noch nicht überzeugend.

Die Analyse der Codebasis zeigt zwei Ursachen, die zusammenwirken:
1. **Modelle & Oberflächen (`blender/*.py`):** Die Meshes entstehen aus einfachen geometrischen Grundformen mit flachen Farben oder rein diffusen Tarnflecken. Es fehlen feine Oberflächen-Tiefe (Normal-, Roughness-, Metallic- und Ambient-Occlusion-Maps), industrielle Detaildichte und glaubwürdige Verwitterung.
2. **Beleuchtung im Renderer (`app/lib/game/battlefield.ts`, `app/lib/game/model-preview.ts`):** Der Three.js-Szene fehlen sowohl eine Umgebungsreflexion (`scene.environment` / IBL) als auch filmisches Tone-Mapping. Metallische Materialien (Stahl, dunkle Nod-Panzerung, Cockpit-Glas) reflektieren dadurch Schwarz und wirken flach oder plastikartig.

Ziel dieses Projekts ist es, zunächst an einem **repräsentativen Benchmark aus 5 ikonischen Modellen** und einem **gezielten Beleuchtungs-Upgrade** den visuellen Zielstandard auf Niveau von *Tiberian Sun* und modernen 3D-Neuinterpretationen wie *Firestorm* (Totem Arts) zu etablieren – über eine wiederholbare Hybrid-Pipeline, die nach Nutzer-Abnahme systematisch auf die übrigen ~85 Modelle ausgerollt wird.

---

## 2. Ziele, Nicht-Ziele & Anti-Ziele

### Ziele
- **5 Benchmark-Modelle** quer durch Fraktionen und Objekttypen auf hohen *Tiberian Sun* × *Firestorm*-Standard bringen:
  1. `MMCH` (**GDI Titan**) – schwerer zweibeiniger Walker
  2. `STNK` (**Nod Stealth-Panzer**) – flacher Tarnpanzer mit 4 Ketten-Pods und Raketenwerfer
  3. `NAOBEL` (**Nod Obelisk des Lichts**) – Verteidigungsturm mit Kuppel, Sichelklinge, Schaft und Kristall
  4. `MCV` (**GDI Mobiles Baufahrzeug**) – schweres Ketten-Baufahrzeug mit 4 Pods, Fahrerkabine und Teleskopkran
  5. `GACNST` (**GDI Bauhof**) – komplex animiertes 3×3-Gebäude (nahtloser `MCV`-Deploy auf Frame 0, Halle, permanenter Baukran aus `MCV`-Front, Luke)
- **Atmosphären- & Beleuchtungs-Upgrade** in `app/lib/game/battlefield.ts` und `app/lib/game/model-preview.ts`: prozedurale IBL-Umgebungsmap (`PMREMGenerator`), `ACESFilmicToneMapping`, abgestimmte Licht-/Schatten-Balance für `temperate` und `snow` ohne visuelle Regressionen am bestehenden `GroundShader`.
- **Abwärtskompatible PBR-Hausfarben-Unterstützung** in `app/lib/game/models.ts` (`applyHouseColour`), sodass ein Modell mehrere unterschiedliche PBR-Teamfarben-Materialien besitzen kann (z. B. matte Panzerung, metallischer Rahmen, glühender Kristall). *(Unsere Architekturentscheidung)*
- **Volle Spielkompatibilität:** Alle bestehenden Animationen, benannten Nodes, dynamische Hausfarben, additive Leuchteffekte (`Glow*`) und Unit-Tests (`test/models.test.ts`) bleiben vollständig intakt.
- **Wiederholbare Hybrid-Pipeline:** Dokumentierter, skriptgestützter Prozess (Referenz → Higgsfield → Blender-Aufbereitung/Rigging → GLB-Export → In-Game-Abnahme) als Blaupause für die restlichen Modelle.

### Nicht-Ziele (in diesem Meilenstein)
- Keine Überarbeitung aller ~90 Modelle vor Abnahme des 5-Modelle-Benchmarks.
- Keine Änderungen an Spiellogik, `RULES.INI`-Werten, Pathfinding, KI, Terrain-Geometrie oder HUD.
- Keine Einführung neuer Laufzeit-Decoder (Draco/Meshopt/KTX2) im Browser oder Umbau von `test/models.test.ts`.
- Keine Übernahme fremder 3D-Dateien/Rips aus anderen Spielen oder Mods; *Tiberian Sun*-Wikis und *Firestorm* (Totem Arts) dienen ausschließlich als visuelle Referenz und Stil-Inspiration.

### Anti-Ziele (Woran das Ergebnis scheitern würde)
- **„AI-Slop“-Ästhetik:** Verwaschene/geschmolzene Kanten, schiefe Geschützrohre, generische Sci-Fi-Formen ohne klare *Tiberian-Sun*-Silhouette oder eingebrannte falsche Licht-/Schattenflecken in der BaseColor-Textur.
- **Verlust von Spielmechanik & Lesbarkeit:** Steife, un-animierte Modelle; sichtbarer Bruch beim Entfalten von `MCV` zu `GACNST`; verlorene dynamische Hausfarbe; in der isometrischen Perspektive im dunklen Terrain unlesbare Silhouetten.
- **Unkontrollierte Dateigrößen:** Unoptimierte 15–30-MB-Roh-GLBs mit 4K-Texturen, die Ladezeiten oder GPU-Speicher sprengen.

---

## 3. Betrachtete Ansätze & getroffene Entscheidungen

Im Brainstorming wurden drei Ansätze gegenübergestellt:

| Ansatz | Beschreibung | Trade-offs |
|---|---|---|
| **A – Hybrid (gewählt)** | Higgsfield (`generate_image` + `generate_3d` mit PBR) für einheitliche Referenzen und hochdetaillierte Meshes/Baugruppen + Blender für Zerlegung, Rigging, Animation, `Remap`-Akzente und Optimierung + Three.js Atmosphären-Beleuchtung. | Größter visueller Sprung Richtung *Firestorm*-Detaildichte bei vollem Erhalt aller Animationen und Teamfarben. Kostet Higgsfield-Credits; komplexe Aufbau-Gebäude (`MCV`+`GACNST`) erfordern modularen Hybrid-Aufbau; GLBs werden moderat größer (~1–2,5 MB). |
| **B – Rein prozedural + Textur-Boost** | Higgsfield nur für Konzeptbilder/Texturen; Geometrie bleibt vollständig handkodiertes `bmesh`-Python in Blender mit gebackenen PBR-Maps + Atmosphären-Beleuchtung. | Sehr sparsam bei Credits, kleine Dateien (~0,5–1 MB), 100 % modulare Animationen – erreicht aber bei komplexen/abgenutzten Industrieformen nicht dieselbe visuelle Dichte wie KI-3D-Meshes. |
| **C – Voll-AI-Meshes mit Minimal-Animation** | Jedes Modell in einem Stück per Image-to-3D erzeugen, nur skalieren/ausrichten und einfache Gesamt-Animationen vergeben. | Schnellster Durchsatz für Standbilder, verliert aber ikonische Animationen (Titan-Gang, MCV-Deploy & Kran, drehbare Türme) und saubere dynamische Teamfarben. |

### Festgelegte Entscheidungen des Nutzers
1. **Ansatz:** **Ansatz A (Hybrid)** inklusive des Beleuchtungs-/Atmosphären-Upgrades im Renderer.
2. **Higgsfield-Credit-Budget:** **Kein festes Limit** (zum Testen frei einsetzbar) → ermöglicht saubere Mehrseiten-Konzepte, getrennte Baugruppen-Generierungen für bewegliche Teile und Qualitäts-Neuversuche ohne Kompromisse bei KI-Artefakten.
3. **`MCV` ↔ `GACNST`-Kontinuität:** **Option A** – `MCV` wird direkt als **5. Modell** in diesen Benchmark aufgenommen, damit fahrendes Fahrzeug, Deploy-Frame 0 und permanenter Baukran vor der Bauhof-Halle visuell nahtlos zusammenpassen.
4. **PWA-Größe & Kompression:** **Option B** – Standard-glTF (unkomprimierte Mesh-Puffer, kompatibel mit dem bestehenden `GLTFLoader` und `test/models.test.ts`) + hochwertige WebP/PNG-PBR-Texturen. Eine künftige PWA-Offline-Gesamtgröße von ca. 100–180 MB über alle ~90 Modelle ist ausdrücklich akzeptiert zugunsten kompromissloser Texturqualität.

### Von uns getroffene technische Entscheidungen *(zur Gegenprüfung)*
1. **Quelle der Wahrheit & Reproduzierbarkeit:** `blender/<ID>.py` bleibt das reproduzierbare Build-Skript pro Modell. Heruntergeladene Higgsfield-Roh-Assets (Meshes/PBR-Texturen) liegen sauber außerhalb von `public/` unter `blender/sources/<ID>/`. Das Python-Skript importiert sie, richtet Maßstab/Ausrichtung aus, zerlegt bzw. kombiniert Baugruppen, dezimiert ins Budget, weist Materialien/Hausfarben zu, bindet Rig und Animationen, speichert `blender/<ID>.blend` (Git LFS) und exportiert `public/models/<ID>.glb`.
2. **Erweiterung von `applyHouseColour` (`app/lib/game/models.ts`):** Abwärtskompatible Erweiterung, sodass neben exaktem `mat.name === 'Remap'` auch `mat.name.startsWith('Remap')` oder `mat.userData.remap === true` als Hausfarben-Akzent erkannt wird. Alle bestehenden Modelle bleiben 100 % unverändert kompatibel, während neue PBR-Modelle mehrere Materialvarianten mit Hausfarbe (z. B. `RemapMatte`, `RemapMetal`, `RemapCrystal`) nutzen können.

---

## 4. Rahmenbedingungen & Spiel-Verträge

### Koordinaten, Skalierung & Budgets
- **Einheit:** `1.0` = 1 Spielfeldzelle.
- **Achsen in Blender:** `Z` nach oben, Front zeigt entlang `-Y` (entspricht `+Z` im exportierten glTF/Three.js). Ursprung liegt auf Bodenhöhe (`Z = 0`) in der Mitte des Footprints.
- **Dateiformat & Git LFS:** Standard-`.glb` (mit WebP- oder PNG-PBR-Texturen, ohne Draco/Meshopt/KTX2) in `public/models/<ID>.glb`; Arbeitsdatei `blender/<ID>.blend` via Git LFS (`git lfs version` vor dem ersten Commit prüfen).
- **Polycount- & Dateigrößenbudget (unsere Richtwerte):**
  - Fahrzeuge, Walker, Türme (`MMCH`, `STNK`, `NAOBEL`, `MCV`): Ziel **6.000–14.000 Dreiecke**, Texturen **1024×1024** (PBR: BaseColor, Normal, MetallicRoughness, optional Emissive), Ziel-GLB-Größe **1,0–2,2 MB**.
  - Großes 3×3-Gebäude (`GACNST`): Ziel bis **20.000 Dreiecke**, Texturen **1024×1024** pro Atlas/Material, Ziel-GLB-Größe **1,5–2,8 MB**.

### Dynamische Hausfarbe & Spezialmaterialien (`app/lib/game/models.ts`)
- **`Remap*`:** Materialien mit Namen `Remap` oder Präfix `Remap*` (bzw. Extra `remap = true`) werden im Spiel direkt auf `houseColour` eingefärbt. Jedes Benchmark-Modell erhält klar lesbare `Remap*`-Akzentflächen (Panzerplatten, Streifen, Embleme, Kristall/Raketenköpfe) mit realistischen PBR-Eigenschaften (Rauheit/Metall/Normal), sodass Spielerfarben (Gold, Rot, Blau, Grün …) aus der isometrischen Ansicht eindeutig erkennbar sind.
- **Fraktions-Grundoberfläche:**
  - **GDI:** Verwittertes Sand-/Ocker-/Khaki-Metall als PBR-Textur (neutral/warm entsättigt oder über `remapLightness`/`remapSaturation`/`remapLuminance` getönt) kombiniert mit markanten `Remap*`-Platten und Warnstreifen.
  - **Nod:** Dunkles Anthrazit-/Graphit-Metall und rauer dunkler Sichtbeton (mit `nodColour`-Extras auf einfarbigen Teilen) plus karmesinrote `Remap*`-Akzente und schmale rote Leuchtstreifen.
- **`Glow*`-Materialien:** Additive Leuchthalos (z. B. `GlowFlash`, `GlowRed`, `GlowLaser`) müssen mit `Glow` beginnen; Three.js setzt darauf automatisch `AdditiveBlending` und `depthWrite = false`.
- **Tarneffekt (`STNK`):** Das Spiel blendet beim Tarnen die Material-Opacity aller Meshes auf `0.35` aus; alle Materialien bleiben reguläre `MeshStandardMaterial`-kompatible glTF-PBR-Materialien.

### Exakte Node- & Animationsverträge der 5 Benchmark-Modelle

| Modell | Footprint / Höhe | Pflicht-Nodes & Extras | Pflicht-Clips | Besondere Regeln |
|---|---|---|---|---|
| `MMCH` (Titan) | ~1 Zelle, Höhe ~0,98 Zellen (`SCALE = 0.86`) | `Cannon` (Origin am Verschluss, Lauf entlang `-Y`), `Flash` (Mündung), Root-Extra `walkSpeed` | `Idle` (Loop), `Walk` (Loop), `Fire` (One-Shot) | Beine über `Hip → Knee → Ankle` ohne Fußrutschen; `Flash` außerhalb `Fire` ausgeblendet (`HIDDEN = 0.001`). |
| `STNK` (Stealth-Panzer) | ~1 Zelle | `Turret` (Basis, nicht ge-keyt), `Cannon` (Raketenwerfer, nicht ge-keyt), `FlashL`, `FlashR`, Root-Extra `walkSpeed` | `Idle` (Loop), `Walk` (Loop, Laufrollen drehen), `Fire` (One-Shot, linke dann rechte Bank) | Vier separate Ketten-Pods; Raketenwerfer muss sich per Spielcode drehen und neigen lassen. |
| `NAOBEL` (Obelisk) | 2×2 Zellen | `Flash` (Kristallspitze, Laser-Ursprung), animierte Baugruppen (`Blade`, `TowerLift`, `CrystalGlow`, `ChargeGlow`, `BandGlow`) | `Build` (One-Shot), `Idle` (Loop), `Fire` (One-Shot) | **Überlagerte Gebäude-Clips!** Kein `(Node, Property)`-Kanal darf von mehr als einem Clip gesteuert werden (`test/models.test.ts`). Kein in `Idle`/`Fire` animiertes Kind unter einem per `Build` auf `0.001` skalierten Parent. |
| `MCV` (Mobiles Baufahrzeug) | ~1,2×1,5 Zellen | Root-Extra `walkSpeed`; gemeinsame Baugruppen-Funktion `vehicle()` genutzt von `GACNST.py` (vordere Kran-Hälfte vs. hintere Rumpf-Hälfte, `BOOM_PIVOT`, `BOOM_LENGTH`) | `Idle` (Loop, blinkendes Warnlicht), `Walk` (Loop, Laufrollen drehen, leichtes Wippen) | Vier gepanzerte Ketten-Pods, Fahrerkabine + Glasdach rechts, Teleskop-Kranarm links. |
| `GACNST` (GDI Bauhof) | 3×3 Zellen | Frame 0 von `Build` = stehendes `MCV` in der Mitte (Blick `-Y`) aus der gemeinsamen `MCV.vehicle()`-Funktion für nahtlosen `deploy()`-Übergang | `Build` (One-Shot), `Idle` (Loop), `Deliver` (One-Shot) | **Überlagerte Gebäude-Clips!** Strikte Kanal-Trennung zwischen `Build`, `Idle` und `Deliver`; vordere MCV-Hälfte fährt als permanenter Kran vor die Halle, greift Kiste und senkt sie in die geöffnete Luke. |

### Automatisierte Qualitätssicherung
- `pnpm test` (inkl. `test/models.test.ts`: kein Node > `MAX_SCALE = 20` im Ruhezustand oder in Clips; keine doppelte Kanal-Belegung bei Gebäuden).
- `pnpm typecheck` nach allen TypeScript-Änderungen.

---

## 5. Technischer Entwurf (Ansatz A)

### 5.1 Referenz- & Stil-Leitfaden (Phase 1)
Für jedes der 5 Modelle sammeln wir vor der Generierung visuelle Referenzen aus den *Tiberian-Sun*-Wikis (Original-Sprites/Voxels, Konzeptart) und Totem Arts *Firestorm* und halten die verbindlichen Silhouetten-Merkmale fest:
- **GDI Titan (`MMCH`):** Breiter, leicht nach vorn überhängender „Hut“-Torso mit abgeschrägter Frontpanzerung, Sichtschlitz und Suchscheinwerfer links; markante lange 120-mm-Kanone asymmetrisch rechts mit großem Verschlusskasten und Schutzbügel; schwere abgewinkelte Oberschenkel, schräge Knie-Schilde, offene Hydraulikkolben hinten und breite dreizehige Füße; zwei Peitschenantennen, Sensor-Mast mit rotem Warnlicht und Nebelwerfer oben.
- **Nod Stealth-Panzer (`STNK`):** Extrem flacher, aggressiv facettierter Keil-Rumpf („Schildkröten-Panzer“ / F-117-Anmutung) in dunklem Graphit-Panzerstahl mit rotem Nod-Emblem und schmalen roten Sensor-Schlitzen; vier markant abgesetzte, gepanzerte Ketten-Pods an den Ecken mit sichtbaren Laufrollen; flacher Doppelbank-Raketenwerfer (6 Rohre mit roten Gefechtsköpfen) am erhöhten Heck.
- **Nod Obelisk des Lichts (`NAOBEL`):** Schwerer, facettierter dunkler Betonsockel/Kuppel mit Nieten, Lüftungsschlitzen und roter Nod-Delta-Platte; große geschwungene dunkle Sichelklinge mit roter Innenkante um die Rückseite; schräg nach hinten-rechts geneigter, segmentierter Turmschaft mit dunklen Manschetten und Kühlrippen-Ladeschiene, gekrönt von Krallen, die den leuchtend roten Laserkristall halten.
- **GDI MCV (`MCV`):** Massives, tief liegendes Schwerlast-Kettenfahrzeug mit vier großen gepanzerten Ketten-Pods, schräg verglaster Fahrerkabine und Mannschafts-Glaskuppel rechts, langem gefaltetem 4-stufigem Teleskop-Kranarm auf Drehkranz links, gelb-schwarzer Front-Stoßstange, schwerem Motordeck mit Auspuffen hinten und verwitterter GDI-Panzerung.
- **GDI Bauhof (`GACNST`):** 3×3-Betonplattform mit gewölbter GDI-Bogenhalle (markante Außenrippen, gewellte Industriepaneele, abfallendes Schrägdach mit drei Dachventilatoren, seitlichem Abluftschacht, Schornstein und Lichtleiste am First); davor der nahtlos aus der neuen `MCV`-Front entfaltete schwenkbare Baukran und die schwarz-gelb gerahmte Bodenluke zum Absenken der Baukisten.

### 5.2 Hybrid-Asset-Pipeline: Higgsfield + Blender (Phase 2)

```
Wiki- & Firestorm-Referenzen
        │
        ▼
[1] Higgsfield generate_image
    Saubere, lichtneutrale Mehrseiten-Konzeptansichten (Front / Seite / 3/4 / Rück)
    ohne harte Schlagschatten, im einheitlichen Tiberian-Sun-×-Firestorm-Stil
        │
        ▼
[2] Higgsfield generate_3d (Multi-View mit PBR: BaseColor, Normal, Roughness, Metallic)
    Detail-Geometrie & verwitterte PBR-Texturen – bei Bedarf getrennt nach
    beweglichen Baugruppen (z. B. Torso vs. Bein, Kuppel vs. Klinge vs. Schaft)
        │
        ▼
[3] Blender-Aufbereitung via blender/<ID>.py (Roh-Assets in blender/sources/<ID>/)
    • Ausrichten (Front -Y, Boden Z=0, exakter Zellen-Maßstab)
    • Zerlegen / Kombinieren beweglicher Baugruppen
    • Dezimieren aufs Polycount-Budget & Texturen auf 1024px normalisieren
    • Dedizierte Remap*-Hausfarben-Materialien & Emissive/Glow*-Teile ergänzen
    • Bestehende Rigs, Nodes & Animationen (Build / Idle / Walk / Fire / Deliver) binden
        │
        ▼
[4] Export & Verifikation
    blender/<ID>.blend (LFS) + public/models/<ID>.glb
    → pnpm test (models.test.ts) + Render-/In-Game-Vergleich in Chromium
```

#### Baugruppen-Strategie je Benchmark-Modell
- **`MMCH` (Titan):** Multi-View-Generierung mit getrennten oder sauber trennbaren Baugruppen: (1) Torso + Schulterbox + Geschützgehäuse, (2) gepanzertes Bein (Oberschenkel / Knie-Schild / Unterschenkel / 3-Zehen-Fuß, gespiegelt für 100 % Symmetrie). In Blender: präziser zylindrischer 120-mm-Lauf (`Cannon` mit Rückstoß + `Flash`), Antennen, Sensor-Mast/Beacon, `Remap*`-Panzerplatten; Bindung an `walker.py` (`Body`, `Hip → Knee → Ankle`, `Idle`, `Walk` mit exaktem `walkSpeed`, `Fire`).
- **`STNK` (Stealth-Panzer):** Multi-View-Generierung des Stealth-Tank-Rumpfes mit verwittertem dunklem Facetten-PBR-Panzerstahl + separate Detail-Baugruppen für (1) einen gepanzerten Ketten-Pod (4× gespiegelt/platziert mit drehbaren Laufrollen für `Walk`) und (2) den `Turret`/`Cannon`-Raketenwerfer mit `FlashL`/`FlashR`, `Remap*`-Emblemen und roten Leuchtstreifen.
- **`NAOBEL` (Obelisk des Lichts):** Getrennte Baugruppen: (1) Kuppel/Fundament mit Nieten/Lüftern/Delta-Platte, (2) Sichelklinge (`Blade`), (3) geneigter segmentierter Obelisk-Schaft (`TowerLift`) inkl. Krallenkopf. Präziser `RemapCrystal`-Kristall + `Flash`/`CrystalGlow`/`ChargeGlow`/`BandGlow` in Blender ergänzt und an die überlagerten `Build`-, `Idle`- und `Fire`-Clips gebunden.
- **`MCV` & `GACNST` (gemeinsame modulare Hybrid-Baugruppen):**
  - `MCV.py` stellt wie bisher die gemeinsame Funktion `vehicle()` bereit, die nun das neue hochdetaillierte Hybrid-MCV baut: Higgsfield-PBR-Baugruppen für die gepanzerten Ketten-Pods (4× mit drehbaren Laufrollen), die vordere Fahrerkabine/Kran-Basis, den hinteren Rumpf/Motordeck und den detaillierten Teleskop-Kranarm (mit sauber getrenntem `BOOM_PIVOT` und `BOOM_LENGTH` für Schwenken/Heben).
  - `GACNST.py` nutzt exakt dieses neue `MCV.vehicle()` auf Frame 0 von `Build` (nahtloser Übergang bei `deploy()`) und übernimmt dessen vordere Kran-Hälfte als permanenten Baukran. Die gewölbte 3×3-Bauhof-Halle erhält verfeinerte, originalgetreuere Architektur-Geometrie, hochaufgelöste Higgsfield-PBR-Materialien (verwitterter GDI-Panzerstahl, Wellblech-Paneele, rauer Beton mit Fugen/Ölflecken – jeweils BaseColor, Normal, Roughness, Metallic) sowie aus Higgsfield 3D generierte Hero-Detail-Props (Abluft-Hutze, Schornstein-/Aggregat-Sektion, Dachlüfter-Gehäuse) – alle sauber eingebunden in die überlagerten `Build`-, `Idle`- und `Deliver`-Clips.

### 5.3 Spiel-Atmosphäre & Beleuchtungs-Upgrade im Renderer (Phase 3)
Um die neuen PBR-Materialien (und bereits bestehende Modelle) im Spiel deutlich hochwertiger und stimmungsvoller wirken zu lassen, werden `app/lib/game/battlefield.ts`, `app/lib/game/model-preview.ts` und `app/lib/game/models.ts` gezielt erweitert:
1. **Prozedurale IBL-Umgebungsmap (`THREE.PMREMGenerator`):**
   - Eine gemeinsame, leichtgewichtige Hilfsfunktion (keine externen HDRI-Dateien nötig) erzeugt pro Theater eine prozedurale Environment-Textur:
     - **Temperate:** Düster-wolkiger, leicht entsättigter graublauer Himmel, gedämpft-warmer Sonnen-Hotspot aus `SUN_DIRECTION`, dunkler ockerfarbener Bodenreflex – fängt die postapokalyptische *Tiberian-Sun*-Stimmung ein und gibt Metall/Panzerung plastische Kantenreflexe.
     - **Snow:** Kalter eisblauer Himmel, kühler Schneereflex von unten.
   - Zuweisung an `this.scene.environment` mit abgestimmter `this.scene.environmentIntensity` (Startwert ca. `0.75`). Beim Theater-Wechsel (`snow`) wird die passende Environment-Map aktiv.
2. **Filmisches Tone-Mapping:**
   - `this.renderer.toneMapping = THREE.ACESFilmicToneMapping` und kalibrierte `toneMappingExposure` (ca. `1.05–1.15`) sowohl in `battlefield.ts` als auch in `model-preview.ts`.
   - **Schutz des `GroundShader`:** Auf dem `ShaderMaterial` des Bodens wird `toneMapped: false` geprüft bzw. gesetzt (da der Boden-Shader bereits handabgestimmte Display-Farben schreibt), sodass die originalgetreue Tiberian-Sun-Bodenpalette nicht verfälscht wird, während 3D-Modelle, Effekte und Lichter durch ACES laufen. Verifikation per direktem In-Game-Screenshot.
3. **Schatten- & Licht-Feinschliff + `Remap*`:**
   - Feine Abstimmung von `SUN_LIGHT`, `SKY_LIGHT`, `shadow.bias` / `shadow.normalBias` (verhindert Shadow-Acne auf detaillierten Normal-Maps/Meshes).
   - Konsistentes Licht- und IBL-Setup in `model-preview.ts`, damit die Katalog-Vorschau (`/dev/catalog`) dem In-Game-Look entspricht.
   - Erweiterung von `applyHouseColour` in `app/lib/game/models.ts` um `mat.name.startsWith('Remap') || shade.remap === true`.

### 5.4 Visuelle Abnahme & Rollout-Vorlage (Phase 4)
- Für alle 5 Benchmark-Modelle werden Screenshots erstellt:
  1. Katalog-Großansicht (`/dev/catalog`) mit verschiedenen Hausfarben (z. B. GDI Gold + Blau, Nod Rot + Gelb),
  2. In-Game-Ansicht im Gefecht (`/skirmish` in Chromium) aus der festen isometrischen Perspektive inkl. Animationen (Titan-Gang & Schuss, Stealth-Tank-Fahrt/Tarnung/Raketen, Obelisk-Aufbau & Laser-Laden, MCV-Fahrt → nahtloses Deploy zum Bauhof → Kran-Lieferung).
- Direkter Vergleich neben den gesammelten Wiki-/*Firestorm*-Referenzen zur Abnahme durch den Nutzer.
- Festhalten der bewährten Pipeline-Parameter als Vorlage für den anschließenden paketweisen Rollout über die übrigen ~85 Modelle.

---

## 6. Was bewusst dem Builder / der Umsetzung überlassen bleibt

- Konkrete Auswahl des im Test besten Higgsfield-3D-Modells pro Asset (z. B. `hyper3d_rodin_v2_5_image_to_3d` vs. `tripo_h3_1_multiview_to_3d` vs. `multi_image_to_3d`) sowie konkrete Prompt-Formulierungen und Seed-Iterationen.
- Technische Anbindung von Blender in der lokalen Umgebung (Prüfung, ob `/usr/bin/blender` außerhalb der Sandbox oder über den Blender-MCP-Server läuft).
- Interne Hilfsfunktionen in Blender (z. B. gemeinsames Modul `blender/hybrid.py` für Import, Skalierung, Decimate, Textur-Resize und PBR-Material-Aufbereitung) innerhalb der definierten Budgets.
- Exakte numerische Kalibrierung der Licht-, IBL- und Exposure-Werte anhand echter Browser-Screenshots in Chromium.
