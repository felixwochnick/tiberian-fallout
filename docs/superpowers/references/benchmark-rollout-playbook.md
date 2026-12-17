# Benchmark-Abschluss & Rollout-Playbook: Tiberian-Sun-3D-Modelle

**Branch:** `tiberian_sun_models`  
**Zielstandard:** *Command & Conquer: Tiberian Sun* (1999) × Totem Arts *Firestorm* (PBR Hard-Surface)  
**Bezug:** [Visuelles Referenz-Dossier](./benchmark-references.md) · [Design-Spezifikation](../specs/2026-12-17-tiberian-sun-model-upgrade-design.md)

Dieses Playbook dokumentiert die finalen Metriken und die In-Game-Verifikation der fünf Benchmark-Modelle (`MMCH`, `STNK`, `NAOBEL`, `MCV`, `GACNST`), die bewährten Higgsfield- und Blender-Rezepte, die technischen Fallstricke aus den Tasks 5–8 sowie die empfohlene Paketreihenfolge für den Rollout der verbleibenden 85 Spiel- und Umweltmodelle nach Abnahme.

---

## 1. Finale Benchmark-Metriken (5/5 abgeschlossen)

Alle fünf Modelle erfüllen die Dreiecks-, Textur-, Dateigrößen-, Rigging- und Animationsverträge (`pnpm test` inkl. `test/models.test.ts` und `test/environment.test.ts`: **311 bestanden, 6 übersprungen**; `NUXT_TELEMETRY_DISABLED=1 pnpm typecheck`: **0 Fehler**).

| Modell | Rolle | Dreiecke | Budget | GLB-Größe | Budget | Texturen (glTF) | Clips | Higgsfield-Pipeline |
|---|---|---:|---|---:|---|---|---|---|
| `MMCH` | GDI Titan (Walker) | **13.267** | 6.000–14.000 | **919.636 B** (~898 KB) | ≤ 2,5 MB | 6× ≤1024 px WebP (BaseColor, Normal, MetallicRoughness) | `Idle`, `Walk`, `Fire` | `nano_banana_3` (2k) → `hyper3d_rodin_v2_5_image_to_3d` (`Gen-2.5-High`, `18K Quad`) |
| `STNK` | Nod Stealth-Panzer | **13.646** | 6.000–14.000 | **815.380 B** (~796 KB) | ≤ 2,5 MB | 9× ≤1024 px WebP (Hull, Pod, Launcher PBR) | `Idle`, `Walk`, `Fire` | `nano_banana_3` (2k) → `hyper3d_rodin_v2_5_image_to_3d` (`18K Quad` / `8K Quad`) |
| `NAOBEL` | Nod Obelisk des Lichts (2×2) | **13.287** | 6.000–14.000 | **876.020 B** (~856 KB) | ≤ 2,5 MB | 10× ≤1024 px WebP (Dome, Blade, Shaft PBR + Footing) | `Build`, `Idle`, `Fire` | `nano_banana_3` (2k) → `hyper3d_rodin_v2_5_image_to_3d` (`Gen-2.5-High`, `18K Quad`) |
| `MCV` | GDI Mobiles Baufahrzeug | **9.534** | 6.000–14.000 | **1.200.268 B** (~1,14 MiB) | ≤ 2,5 MB | 12× ≤1024 px WebP (Front, Rear, Pod, Boom PBR) | `Idle`, `Walk` | `nano_banana_3` (2k) → `hyper3d_rodin_v2_5_image_to_3d` (`18K Quad` / `8K Quad`) |
| `GACNST` | GDI Bauhof (3×3) | **18.942** | ≤ 20.000 | **2.139.276 B** (~2,04 MiB) | ≤ 3,0 MB | 30× ≤1024 px WebP (MCV-Kran + 3× Hero-Props + 3× Kachel-PBR) | `Build`, `Idle`, `Deliver` | `nano_banana_3` (2k) → `hyper3d_rodin_v2_5_image_to_3d` (`8K Quad`) + Sobel-PBR-Kacheln |

### Besonderheiten & Vertragsnachweise
- **`MMCH`:** `walkSpeed = 0.2953`, exakte Knoten (`Body`, `Cannon`, `Flash`, `Leg±1Hip/Knee/Ankle`), bündige `Remap*`-Platten ohne gelben Albedo-Farbstich auf blauer Teamfarbe.
- **`STNK`:** `walkSpeed = 0.2356`, nicht-gekeyte `Turret`/`Cannon`-Knoten, sequenzielles `FlashL`/`FlashR`, **kein** `BLEND`-Alpha auf opaker Panzerung (saubere Tarntransparenz bei `CLOAKED_OPACITY = 0.35`).
- **`NAOBEL`:** `0` sich schneidende Dreiecke zwischen `Shaft` und `Socket` (`3,09 cm` Mindestabstand), Klinge vollständig innerhalb des 2×2-Footprints, `RemapCrystal` ohne statisches rotes Emissive (sauberes Gold-/Rot-/Blau-Remapping), `ChargeGlow` + `CrystalGlow` + `Flash` streng kanaltrennend.
- **`MCV` ↔ `GACNST`:** Gemeinsame Funktion `MCV.vehicle()`, Frame-0-Bounding-Box-Abweichung **`max_delta = 0,0000` Zellen** (Grenze ≤ 0,02), Kranarm `BOOM_PIVOT`/`BOOM_LENGTH` greift in `Deliver` exakt über `PICK` und `HATCH`.

---

## 2. In-Game-Verifikation & Atmosphäre-Kalibrierung

Die visuelle Abnahme erfolgte in Chromium (1280×840) gegen den laufenden Nuxt-Dev-Server (`pnpm dev`) auf `/dev/catalog` (alle fünf 560×560-Großansichten) sowie im laufenden `/skirmish` in beiden Theatern (`temperate` und `snow`):

- **Renderer-Konfiguration (`app/lib/game/environment.ts`, `battlefield.ts`, `model-preview.ts`):**
  - `THREE.ACESFilmicToneMapping`, `TONE_MAPPING_EXPOSURE = 1.08`
  - Prozedurale Theater-PMREM-Umgebung (`ENVIRONMENT_INTENSITY = 0.75`) mit automatischem Wechsel & sauberem `dispose()` zwischen `temperate` und `snow`
  - `GroundShader` mit `toneMapped: false`, sodass der prozedurale Terrain-Shader seine Original-Displayfarben behält
- **Visuelles Prüfergebnis:**
  - **`/dev/catalog`:** Alle fünf Modelle zeigen saubere Kantenreflexionen auf Metall/Graphit, deutliche Normal-Map-Struktur ohne übersteuerte Glanzlichter und sauberes Teamfarben-Remapping (inkl. Gold-Preview auf `STNK` und `NAOBEL` ohne Rot-Durchbluten).
  - **`/skirmish` (`temperate`):** Ockerfarbene Erde, Felsklippen, grünes und blaues Tiberium bleiben unter ACES farbgetreu; `MCV` entfaltet sich ohne Sprung in `GACNST`; `MMCH` (GDI Gold & GDI Blau) und getarnter/enttarnter `STNK` (Nod Rot) fügen sich kontrastreich in die düstere Lichtstimmung ein.
  - **`/skirmish` (`snow`):** Blau-weißer Schnee und vereiste Klippen überstrahlen nicht; die kalte Schnee-PMREM-IBL hebt dunkle Nod-Panzerung (`STNK`, `NAOBEL`-Sichelklinge, Nod-`GACNST`) sauber vom hellen Untergrund ab; getarnte `STNK`s zeigen saubere `0.35`-Transparenz direkt neben feuernden enttarnten `STNK`s; `NAOBEL` lädt und feuert seinen Laserstrahl sichtbar auf `MMCH`.
  - **Kalibrierungsentscheidung:** Keine Anpassung an `ENVIRONMENT_INTENSITY`, `TONE_MAPPING_EXPOSURE` oder `environmentPalette` erforderlich — die gewählten Werte treffen die *Tiberian-Sun*-Atmosphäre in beiden Theatern bereits präzise.
  - **Konsole:** **0 WebGL-, Loader- oder Laufzeitfehler** über alle geprüften Routen und Gefechtsszenen. *(Hinweis: Three.js 0.186.1 gibt lediglich die bereits vorbestehende Deprecation-Warnung `PCFSoftShadowMap has been removed. Using PCFShadowMap instead.` aus.)*

---

## 3. Bewährte Higgsfield- & Blender-Hybrid-Rezepte

### 3.1 Higgsfield-Standardrezept (Bild → 3D)
1. **Konzept & isolierte 3/4-Ansichten (`generate_image` / `generate_image_batch`):**
   - **Modell:** `nano_banana_3` (`model: "auto"`, `use_case: "product"`, `resolution: "2k"`, `aspect_ratio: "1:1"`, PNG).
   - **Pflicht-Studioregeln im Prompt:** `uniform flat mid-grey studio background #808080`, `flat shadowless overcast studio lighting, even ambient fill from all angles, zero harsh cast shadows, zero dramatic rim lights, zero colored spotlights`.
   - **Keine Glows im Eingangsbild:** Leuchteffekte (`Glow*`), Mündungsblitze, Laserstrahlen und dünne Antennen im Prompt gezielt weglassen — sie werden in Blender präzise gebaut, damit keine Farbflecken in die PBR-Albedo gebacken werden.
   - **Baugruppen immer isoliert rendern:** Zuerst 1× `2x2`-Turnaround-Konzeptsheet für Stil-Konsistenz, danach separate, saubere 3/4-Ansichten für jede bewegliche Baugruppe (z. B. `torso_3q.png` + `leg_3q.png`; `hull_3q.png` + `pod_3q.png` + `launcher_3q.png`).
2. **3D-Baugruppen-Generierung (`generate_3d`):**
   - **Modell:** `hyper3d_rodin_v2_5_image_to_3d` mit `tier: "Gen-2.5-High"`, `material: "PBR"`.
   - **Mesh-Auflösung:** `quality_mesh_option: "18K Quad"` für Hauptkörper (Torso, Rumpf, Schaft, Kuppel, Kranarm), `"8K Quad"` für kompakte/gespiegelte Teile (Ketten-Pods, Werfer, Dach-Props wie `vent_hood`, `chimney`, `fan_housing`).
   - **Ablage:** Rohdaten strikt unter `blender/sources/<ID>/` (außerhalb von `public/`), nie als unoptimierte Roh-GLB in `public/models/` ausliefern.
3. **Nahtlose PBR-Kacheltexturen für Großgebäude (Architektur-Muster aus `GACNST`):**
   - Für große, animierte Gebäudestrukturen (Hallen, Betonplatten, Wellblechdächer) nahtlose Top-Down-Basistexturen mit `nano_banana_3` generieren (`concrete_slab_base.png`, `gdi_armor_base.png`, `corrugated_metal_base.png`), auf `1024×1024` skalieren und per periodischem Sobel-Filter direkt in Tangent-Space-Normal- (OpenGL +Y) und Roughness-Maps ableiten.
   - Architektur-Grundkörper mit sauberen Box-/Bogenlängen-UVs in Blender riggen (`hybrid.apply_pbr_texture_set`) und mit einzelnen Rodin-Hero-Props (`vent_hood`, `chimney`, `fan_housing`) kombinieren.

### 3.2 Architektur-Muster nach Modelltyp

| Modelltyp | Bewährter Hybrid-Split | Präzisionsteile in Blender |
|---|---|---|
| **Zweibein-Walker** (`MMCH`, `SMECH`, `HMEC`, `JUGG`) | 1× Torso + 1× Einzelbein (an Knie/Knöchel geschnitten & über `X = 0` gespiegelt) | Gerade Geschützläufe (`Cannon`), Mündungsblitze (`Flash`), interne Gelenktrommeln (`Hip/Knee/AnkleJoint`), Antennen, bündige `Remap*`-Platten |
| **Fahrzeuge & Panzer** (`STNK`, `MCV`, `TTNK`, `HARV`, `SONIC`) | Rumpf + 1× Ketten-Pod (2×/4× gespiegelt) + separater Turm/Werfer | Drehende `Wheel*`-Laufrollen, getrennte `Turret`/`Cannon`-Knoten (un-keyed!), Rückstoß-Bänke, `Flash*`, Scheinwerfer & Beacons |
| **Verteidigungstürme** (`NAOBEL`, `NALASR`, `GACTWR`, `NAPULS`) | Getrennte Basis/Kuppel + bewegliche/ausfahrbare Aufbauten (z. B. `Blade`, `TowerLift`) | Präzise Hohlsockel (`_hollow_collar`), Kristalle/Linsen (`Remap*`), `Glow*`-Halos, streng kanalisolierte `Build`/`Idle`/`Fire`-Clips |
| **Große Basisgebäude** (`GACNST`, `GAWEAP`, `NAWEAP`, `PROC`, `NATMPL`) | Prozedural geriggte Hallen/Fundamente mit 1024-px-Kachel-PBR + 2–4 Rodin-Hero-Props | Bewegliche Tore/Kräne/Rotoren/Lauflichter, `Remap*`-Rahmen, wiederverwendete Fahrzeug-Unterbaugruppen (`MCV.vehicle()`) |

---

## 4. Erkenntnisse & Fallstricke aus den Tasks 5–8

Diese acht konkreten Stolpersteine traten in den Benchmark-Tasks auf und sollten bei jedem Folgemodell von Anfang an vermieden werden:

1. **Keine `recalc_face_normals()` auf Rodin-Meshes (`NAOBEL`, `MCV`, `GACNST`):**
   - `hybrid.decimate_to_budget(obj, max_tris, recalc_normals=False)` bewahrt standardmäßig die originale Außenwindung offener/nicht-mannigfaltiger Rodin-Meshes (ohne `bmesh.ops.recalc_face_normals`, das bei `use_backface_culling = True` Löcher aufreißt). Für PBR-Material-Vorbereitung, Bounding-Box-Anpassung und gespiegelte Klone stehen in `blender/hybrid.py` die gemeinsamen Helfer `hybrid.prepare_pbr_material()`, `hybrid.fit_bounds()` und `hybrid.clone_mesh_obj()` bereit (beim ungeraden Spiegeln wird gezielt nur die Windung der gespiegelten Kopie umgekehrt).
2. **Deterministischer Rest-Pose-Export *vor* `--preview` (`MMCH`, `STNK`, `NAOBEL`, `GACNST`):**
   - Blender exportiert aktive NLA-Posen mit, wenn sie nicht stummgeschaltet sind, und `--preview` verändert sonst den Exportzustand. **Pflichtablauf:** Alle NLA-Tracks stummschalten → exakte Rest-Pose setzen (`Flash`/`ChargeGlow` auf `0.001`, Gebäude auf `BUILD_END`, `Body` auf `(0,0,0)`) → `view_layer.update()` → `.blend` speichern & `.glb` mit `export_current_frame=True` und `export_image_format='WEBP'` exportieren → erst danach optionale Previews rendern.
3. **`rotation_mode = 'XYZ'` nach jedem glTF-Import setzen (`MCV`, `GACNST`):**
   - Blenders glTF-Importer setzt importierte Objekte standardmäßig auf `rotation_mode = 'QUATERNION'`. Skripte, die `rotation_euler` keyframen (z. B. Kranarm-Elevation/Schwenk in `GACNST`), ignorieren sonst still die Rotation! Sofort nach dem Import explizit `obj.rotation_mode = 'XYZ'` setzen.
4. **Oberflächen-Snapping statt geratener Koordinaten (`MMCH`, `STNK`, `NAOBEL`, `MCV`):**
   - `Remap*`-Platten, Lampen, Antennen und Conduits per `obj.ray_cast()` / `closest_point_on_mesh()` direkt auf das importierte Mesh setzen. Bei gekrümmten Konturen (z. B. `NAOBEL`-Sichelklinge) zwingend in **Polarkoordinaten `(r, z)`** statt kartesisch glätten, sonst schneiden die Kurven Sehnen ab und schweben oder versinken.
5. **`Remap*`-Materialhygiene & Nod-Basispanzerung (`MMCH`, `STNK`, `NAOBEL`):**
   - `Remap*`-Materialien dürfen **keinen** statischen farbigen `emissiveFactor` tragen (sonst überlagert rotes/gelbes Eigenleuchten fremde Hausfarben wie Blau oder Grün). Leuchtwirkung gehört ausschließlich auf separate additive `Glow*`-Meshes.
   - Gebackene dunkle Nod-PBR-Texturen erhalten `userData.nodColour = '#ffffff'` (damit `applyHouseColour` die dunkle Textur nicht doppelt abdunkelt) und werden über separate `Remap*`-Akzente eingefärbt.
6. **Tarnsicherheit (`STNK` & alle `Cloakable=`-Einheiten):**
   - Opake Panzerungsmaterialien müssen in Blender `surface_render_method = 'DITHERED'` (glTF `alphaMode: OPAQUE`) nutzen — niemals `BLEND`. Nur `Glow*`-Halos nutzen `BLEND`. Andernfalls entstehen beim In-Game-Tarnen (`opacity = 0.35`) Z-Sorting- und Durchscheinfehler.
7. **Strenge Kanaltrennung & Parenting bei Gebäude-Animationen (`NAOBEL`, `GACNST`):**
   - Kein `(Node, Property)`-Kanal darf in mehr als einem überlagerten Clip (`Build`, `Idle`, `Fire`, `Open`, `Deliver`) vorkommen (`test/models.test.ts` erzwingt dies).
   - Kein in `Idle`/`Fire` animiertes Kind darf unter einem in `Build` auf `0.001` skalierten Parent hängen — stattdessen per `location` aus dem Boden fahren.
   - Bewegliche Teile (z. B. `HatchMount`) immer **vor** dem Setzen der Keyframes parenten, sonst verschieben sich lokale Startpositionen.
8. **Shared-Geometry-Vertrag, Git LFS & `.blend1`-Hygiene:**
   - Wo ein Fahrzeug sich in ein Gebäude entfaltet (`MCV` → `GACNST`, später auch `MOBWARG` → `GAWEAP` / `MOBWARN` → `NAWEAP`), eine gemeinsame Python-Funktion exportieren und Frame-0-Bounding-Box-Kontinuität automatisiert per Assert prüfen (`max_delta ≤ 0.02`).
   - `.gitattributes` trackt sowohl `*.blend` als auch `blender/sources/**` über Git LFS. Vor jedem Commit `git lfs version` prüfen, `.blend1`-Backupdateien löschen und `hybrid.check_glb_budget()` + `pnpm test && NUXT_TELEMETRY_DISABLED=1 pnpm typecheck` laufen lassen.

---

## 5. Empfohlene Rollout-Paketreihenfolge (verbleibende 85 Modelle)

In `public/models/` liegen insgesamt 91 GLBs (5 abgeschlossene Benchmarks + 81 weitere Einheiten-/Gebäudemodelle + 4 Landschafts-GLBs `TIB`, `TIBTRE`, `CLIFF`, `PROPS` + `startup-menu`). Die folgende **8-Paket-Reihenfolge** maximiert den sichtbaren Spielwert früh, bündelt verwandte Rigs/Kachel-Texturen und verschiebt kleinteilige/seltene Objekte nach hinten.

| Paket | Fokus & Begründung | Enthaltene Modelle (Anzahl) | Empfohlener Pipeline-Ansatz |
|---|---|---|---|
| **Paket 1: Kern-Ökonomie & Basis-Start** | In jedem Gefecht ab Minute 1 sichtbar; teilt die bereits fertigen `GACNST`-PBR-Kacheln (`concrete_slab`, `gdi_armor`, `corrugated_metal`). | `GAPOWR`, `GAPOWRUP`, `NAPOWR`, `NAAPWR`, `PROC`, `HARV`, `GASILO`, `GAPILE`, `NAHAND` (**9**) | Kachel-PBR + Rodin-Hero-Props (Gebäude); Rumpf+Pod+Schaufel-Split (`HARV`) |
| **Paket 2: Fabriken, Tech-Zentren & Service** | Zentrale 3×3/4×3-Ankerpunkte jeder Basis; `GAWEAP`/`NAWEAP` liefern gleichzeitig `DGWEAP`/`DNWEAP`. | `GAWEAP`, `NAWEAP`, `GARADR`, `NARADR`, `GATECH`, `NATECH`, `GADEPT`, `GAHPAD`, `NAHPAD` (**9**) | Kachel-PBR + Rodin-Props (Radarschüsseln, Kräne, Hangartore); strenge Kanaltrennung `Build`/`Idle`/`Open` |
| **Paket 3: Frühe & mittlere Bodentruppen** | Rückgrat fast jeder Schlacht; nutzt die etablierten Walker- (`MMCH`) und Fahrzeug-Rigs (`STNK`). | `SMECH`, `TTNK`, `BGGY`, `BIKE`, `APC`, `SAPC`, `HVR`, `ART2` (**8**) | Rodin-Baugruppen-Split (1× Bein/Rad/Pod gespiegelt); `Deploy`/`Burrow`-Clips sorgfältig prüfen |
| **Paket 4: Verteidigung & Basis-Befestigungen** | Prägen jede Basisfront; `GACTWR` + Aufsätze teilen ein gemeinsames Podest-System, Mauern/Tore teilen Kachel-PBR. | `GACTWR`, `GAVULC`, `GAROCK`, `GACSAM`, `NALASR`, `NASAM`, `NAPULS`, `GAWALL`, `NAWALL`, `GASAND`, `GAFSDF`, `GAGATE_A`, `GAGATE_B`, `NAGATE_A`, `NAGATE_B`, `GAPAVE` (**16**) | Rodin-Geschützköpfe + geteilte Basis/Mauer-Kachel-PBR; sehr kompaktes Budget (2.000–6.000 Tris für Mauern/Türme) |
| **Paket 5: Schweres Arsenal & Superwaffen** | Ikonische Endgame-Highlights (*Tiberian Sun* × *Firestorm* Prestige-Modelle). | `HMEC` (Mammoth Mk. II), `SONIC`, `JUGG`, `SUBTANK`, `REAPER`, `NATMPL`, `NAMISL`, `NASTLH`, `GAFIRE`, `GAPLUG`, `GAPLUG2`, `GAPLUG3`, `GAPLUG4` (**13**) | Hero-Baugruppen-Split (`HMEC` wie `MMCH` vierbeinig; `NATMPL`/`NAMISL` mit Kachel-PBR + Rodin-Skulptur) |
| **Paket 6: Luftwaffe & Transporter** | Fliegende Einheiten mit `Fly`/`Idle`-Clips und Triebwerks-Nodes (`Plume`, `Lift`). | `ORCA`, `ORCAB`, `APACHE`, `TRNSPORT`, `DSHP`, `SCRIN` (**6**) | Rodin-Rumpf + getrennte schwenkbare Triebwerksgondeln/Rotoren in Blender |
| **Paket 7: Infanterie & Firestorm-Spezialeinheiten** | Kleine Bildschirmgröße bei Infanterie (kompaktes Budget 3.000–6.000 Tris); Firestorm-Support-Fahrzeuge inkl. mobiler Waffenfabriken (`MOBWARG`/`MOBWARN`). | `E1`, `E2`, `E3`, `ENGINEER`, `MEDIC`, `JUMPJET`, `GHOST`, `CYBORG`, `CYC2`, `MHIJACK`, `MOBILEMP`, `LIMPET`, `LPST`, `SGEN`, `REPAIR`, `WEED`, `NAWAST`, `NAPOST`, `MOBWARG`, `MOBWARN` (**20**) | Infanterie: kompakte Rodin-Körper auf bestehendem Skelett-Rig; `MOBWARG`/`MOBWARN` analog `MCV` |
| **Paket 8: Landschaft & Umwelt-Assets** | Instanzierte Massenobjekte (`InstancedMesh`) — niedriges Dreiecksbudget pro Variante entscheidend für 60 FPS. | `TIB`, `TIBTRE`, `CLIFF`, `PROPS` (**4**) | Strikte Low-Poly-Instanz-Budgets (≤ 600–1.500 Tris je Variante), 512–1024 px gemeinsame Atlanten, `snowCovered`-Shader-Kompatibilität prüfen |

### Qualitäts-Gate pro Rollout-Paket
1. **Contract-Test zuerst (RED → GREEN):** Jedes Paket erweitert `test/models.test.ts` um die Pflicht-Nodes, Clips, PBR-Maps und Budget-Obergrenzen.
2. **Blender-Preview-Abnahme:** Mehrwinkel-EEVEE-Check (`idle`, `walk`/`build`, `fire`) vor dem Commit.
3. **In-Game-Stichprobe in Chromium:** `/dev/catalog` + `/skirmish` (`temperate` & `snow`) in mindestens zwei Hausfarben (z. B. GDI Gold/Blau, Nod Rot/Gold) mit 0 Konsolenfehlern.
4. **Automatisierte Gates:** `pnpm test && NUXT_TELEMETRY_DISABLED=1 pnpm typecheck` grün, Git-LFS-Tracking für `*.blend` und `blender/sources/**` aktiv (`.gitattributes`), ein thematischer Commit pro Modell oder Kleingruppe.
