# Kriegsschatten und Kriegsnebel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Schwarzer Schleier über Unerkundetem und grauer Nebel über gerade nicht Gesehenem, für den Menschen und fair für die Computergegner.

**Architecture:** Ein reines Zellgitter `Vision` (pro Spieler: erkundet / jetzt sichtbar) wird von `Battlefield` alle 0,25 Spielsekunden aus `Sight=` aller Objekte neu berechnet. Für den Menschen geht es geglättet in eine Textur; ein generischer Fragment-Shader-Patch (`withVision`) an *allen* Materialien der Szene rechnet die Weltposition aus `gl_FragCoord` zurück, verwirft Fragmente im Schleier und dunkelt sie im Nebel ab. Gegnerische Objekte, die der Mensch nicht kennt, werden über `layers` (Ebene 0 aus) unsichtbar, unklickbar und schattenlos. Kampf, Befehle, Platzierung, Radar und die KI-Sicht fragen `Battlefield.knows(viewer, object)`.

**Tech Stack:** Nuxt 4, Vue 3, Three.js 0.186, TypeScript, Vitest.

**Spec:** `docs/superpowers/specs/2026-12-17-kriegsnebel-design.md`

## Global Constraints

- Code und Kommentare Englisch; Texte im Spiel und README Deutsch.
- Sichtweite = `Sight=` aus `RULES.INI` (`BuildInfo.sight`, Standard 5).
- Aufgedeckt bleibt aufgedeckt (`ShroudGrow=no`).
- Verbündete teilen die Sicht (`AllyReveal=yes`, über `allied()` aus `players.ts`).
- Unterirdische Einheiten fahren nicht in den Schleier (`MoveToShroud=no` bei SAPC, SUBTANK).
- Sicht-Stufen: `open` „Offen“, `shroud` „Schleier“ (Nebel aus, wie `FogOfWar=no`), `fog` „Schleier + Nebel“ (Standard). Missionen immer `fog`.
- Der lokale Mensch ist `LOCAL_PLAYER` (`'player'`); das Agent-Relay sieht weiter alles.
- Keine spürbar schlechtere Bildrate: Gitter höchstens alle `VISION_INTERVAL = 0.25` Spielsekunden, pro Frame nur O(Objekte) und das Glätten der Textur.
- Commits pro Thema, Identität per `git -c "user.name=Felix Wochnick" -c user.email=felix@wochnick.me commit …`, Trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. Ein Gegner unter dem Nebel verrät sich nicht: kein Schatten, kein Auswahlrahmen, kein Radarpunkt, kein Klick- oder Angriffsziel, kein „attack“-Cursor (Task 4, 5, 7 – Browserprüfung).
2. Unterirdische, getragene oder in Transportern sitzende Einheiten tauchen durch das Sichtsystem nicht plötzlich auf (Sichtbarkeit über `layers`, nie über `visible` – Task 4).
3. Ein Computergegner, der nichts vom Feind sieht, greift trotzdem an (dessen Start) und hält ihn nicht für besiegt (Task 6, Tests).
4. Materialien mit eigenem `onBeforeCompile` (Schnee auf Klippen) behalten ihr Aussehen und teilen sich kein Programm mit ungeschneiten (Task 2, Test zum Cache-Key).
5. Zerstörte Gebäude im Nebel bleiben als Geist stehen, ohne `Object3D.clone()` (userData hat Zyklen) und verschwinden beim Wiedersehen (Task 4, Browserprüfung).

---

### Task 1: Das Sichtgitter `Vision`

**Files:**
- Create: `app/lib/game/vision.ts`
- Test: `test/vision.test.ts`

**Interfaces:**
- Produces:
  ```ts
  export type VisionMode = 'open' | 'shroud' | 'fog'
  export interface Sighting { x: number, z: number, radius: number } // world point, radius in cells
  export interface CellArea { x: number, z: number, w: number, h: number }
  export class Vision {
    constructor(x0: number, z0: number, width: number, depth: number, mode?: VisionMode) // mode default 'open'
    mode: VisionMode
    readonly x0: number; readonly z0: number; readonly width: number; readonly depth: number
    see(viewer: Owner, sightings: Sighting[]): void   // replaces what viewer sees now; adds it to explored
    explored(viewer: Owner, x: number, z: number): boolean // world coords, floored to the cell
    visible(viewer: Owner, x: number, z: number): boolean  // 'shroud': = explored; 'open': always true
    visibleArea(viewer: Owner, area: CellArea): boolean    // any cell visible
    exploredArea(viewer: Owner, area: CellArea): boolean   // every cell explored
    layer(viewer: Owner): { explored: Uint8Array, visible: Uint8Array } | undefined // index (z - z0) * width + (x - x0), 0/1
    revision(viewer: Owner): number // grows when see() changes anything for viewer
  }
  ```
- A cell (i, j) is seen from a sighting when `(i + 0.5 - x)² + (j + 0.5 - z)² ≤ radius²`. Cells outside the rectangle: never explored/visible (except mode `open`).

- [ ] **Step 1: Write the failing tests** (`describe('vision')`)
  - `'sees a disc of cells round a sighting'`: `new Vision(0, 0, 32, 32, 'fog')`, `see('player', [{ x: 10.5, z: 10.5, radius: 2 }])` → `visible('player', 12.2, 10.7)` true, `visible('player', 13, 10)` false, `visible('player', 11, 11)` true; `visible('ai1', 10, 10)` false.
  - `'keeps what was seen explored, but not visible, in fog'`: after the above, `see('player', [])` → `explored('player', 10, 10)` true, `visible('player', 10, 10)` false.
  - `'shows explored ground as visible with the shroud only'`: same in mode `'shroud'` → `visible('player', 10, 10)` true after `see('player', [])`; `visible('player', 20, 20)` false.
  - `'sees everything when open'`: mode `'open'`, no `see` → `visible('ai9', 5, 5)`, `explored('ai9', 5, 5)`, `exploredArea(...)` all true.
  - `'answers for areas'`: see r = 1 at (5.5, 5.5) → `visibleArea('player', { x: 6, z: 5, w: 3, h: 1 })` true, `{ x: 8, z: 8, w: 2, h: 2 }` false; `exploredArea('player', { x: 5, z: 5, w: 1, h: 1 })` true, `{ x: 5, z: 5, w: 3, h: 1 }` false.
  - `'ignores cells off the grid'`: `new Vision(-4, -4, 8, 8, 'fog')`, see at (3.5, 3.5) r = 3 → no throw, `visible('player', 3, 3)` true, `visible('player', 5, 3)` false (off grid), `visible('player', -100, 0)` false.
  - `'counts revisions only on change'`: revision 0 at first; after a `see` that reveals → > 0; the same `see` again → unchanged; `see('player', [])` in `'fog'` → grows.
  - `'hands out its layer row by row'`: `new Vision(10, 20, 4, 3, 'fog')`, see at (12.5, 21.5) r = 0.5 → `layer('player')!.visible[(21 - 20) * 4 + (12 - 10)] === 1`, all others 0; `layer('nobody')` undefined.

- [ ] **Step 2: Run** `pnpm vitest run test/vision.test.ts` → FAIL (module missing).
- [ ] **Step 3: Implement `Vision` in `app/lib/game/vision.ts`** as above: per viewer two `Uint8Array(width * depth)` and a revision counter; `see` clears `visible`, stamps each disc clipped to the grid, ORs into `explored`, bumps the revision if any byte changed.
- [ ] **Step 4: Run** `pnpm vitest run test/vision.test.ts` → PASS.
- [ ] **Step 5: Commit** `Vision: what each player has explored and sees now`.

### Task 2: Shader-Patch `withVision`

**Files:**
- Create: `app/lib/game/vision-shader.ts`
- Test: `test/vision-shader.test.ts`

**Interfaces:**
- Produces:
  ```ts
  export interface VisionUniforms {
    visionMap: THREE.IUniform<THREE.Texture | null>
    visionRect: THREE.IUniform<THREE.Vector4>   // x0, z0, width, depth
    visionUnproject: THREE.IUniform<THREE.Matrix4> // NDC → world (camera.matrixWorld × projectionMatrixInverse)
    visionViewport: THREE.IUniform<THREE.Vector2>  // drawing buffer size in pixels
    visionOn: THREE.IUniform<number>               // 0: no effect (mode open, the radar's minimap)
  }
  export function visionUniforms(): VisionUniforms
  export function patchVisionFragment(source: string): string
  export function withVision(material: THREE.Material, uniforms: VisionUniforms): void // idempotent (material.userData.vision)
  ```
- `patchVisionFragment` renames the last `void main()` to `void visionMain()` and appends the uniforms, a `visionHash`/`visionNoise` pair (own names, the ground shader already has `hash`/`noise`) and this `main` (exact algorithm; constants may be tuned in the browser):
  ```glsl
  void main() {
    visionMain();
    if (visionOn < 0.5) return;
    vec4 world = visionUnproject * vec4(gl_FragCoord.xy / visionViewport * 2.0 - 1.0, gl_FragCoord.z * 2.0 - 1.0, 1.0);
    vec2 xz = world.xz / world.w;
    vec2 seen = texture2D(visionMap, (xz - visionRect.xy) / visionRect.zw).rg;
    float ragged = (visionNoise(xz * 1.7) - 0.5) * 0.35;
    float explored = seen.r + ragged;
    if (explored < 0.45) discard;                       // shroud: black (clear colour), ragged edge
    float rim = smoothstep(0.45, 0.85, explored);       // darkening towards the edge
    float fog = 1.0 - smoothstep(0.35, 0.75, seen.g + ragged * 0.6);
    vec3 c = gl_FragColor.rgb;
    float lum = dot(c, vec3(0.3, 0.55, 0.15));
    c = mix(c, vec3(lum) * vec3(0.85, 0.9, 1.0), fog * 0.6) * (1.0 - fog * 0.5);
    gl_FragColor.rgb = c * rim;
  }
  ```
- `withVision` chains the material's previous `onBeforeCompile` (calls it first), then patches `shader.fragmentShader` and assigns the *same* uniform objects into `shader.uniforms`; sets `customProgramCacheKey` to `previousKey() + '|vision'`; `needsUpdate = true`.

- [ ] **Step 1: Write the failing tests** (`describe('vision shader')`)
  - `'wraps the last main'`: source `'void helper() {}\nvoid main() { gl_FragColor = vec4(1.0); }'` → result contains `void visionMain() { gl_FragColor`, exactly one `void main()`, contains `visionMain();` and `discard`.
  - `'also finds main without a space before the brace'`: `'void main(){ }'` → contains `void visionMain()`.
  - `'patches a material once and shares the uniforms'`: `const u = visionUniforms()`, `m = new THREE.MeshStandardMaterial()`, `withVision(m, u)` twice; fake `shader = { uniforms: {}, vertexShader: '', fragmentShader: 'void main() {}' }`; `m.onBeforeCompile(shader as any, undefined as any)` → `shader.uniforms.visionMap === u.visionMap`, fragment contains `visionMain` exactly once.
  - `'keeps an earlier onBeforeCompile and its own cache key'`: material with `onBeforeCompile = s => { s.fragmentShader = 'void main() { snow(); }' }` and `customProgramCacheKey = () => 'snow'` → after `withVision`, compiling the fake shader leaves `snow();` inside `visionMain`, and `customProgramCacheKey()` is `'snow|vision'`.
- [ ] **Step 2: Run** `pnpm vitest run test/vision-shader.test.ts` → FAIL.
- [ ] **Step 3: Implement** `app/lib/game/vision-shader.ts` as specified.
- [ ] **Step 4: Run** → PASS; `pnpm typecheck` clean.
- [ ] **Step 5: Commit** `Vision shader: hide the shroud, dim the fog on any material`.

### Task 3: Das Schlachtfeld zeigt Schleier und Nebel

**Files:**
- Modify: `app/lib/game/battlefield.ts`, `app/lib/game/combat.ts` (hook in the constructor), `app/lib/game/cameos.ts`, `app/pages/dev/effects.vue`

**Interfaces:**
- Consumes: `Vision`, `VisionMode`, `Sighting` (Task 1); `visionUniforms`, `withVision` (Task 2).
- Produces (on `Battlefield`):
  ```ts
  readonly vision: Vision            // over the tiberiumGround rectangle, mode 'open' until setVisionMode
  setVisionMode(mode: VisionMode): void
  sightOf: (object: THREE.Object3D) => number | undefined   // hook, Combat sets it to infoOf(o)?.sight
  shroudShy: (object: THREE.Object3D) => boolean            // hook, Combat sets it to infoOf(o)?.moveToShroud === false
  ```
- `BuildInfo.moveToShroud: boolean` (`MOVETOSHROUD`, default true; `/^(no|false|0)$/i` → false).

- [ ] **Step 1:** `cameos.ts`: add `moveToShroud` to `BuildInfo` and its parsing; add `moveToShroud: true` to the literal in `app/pages/dev/effects.vue`. Combat constructor: `battlefield.sightOf = object => infoOf(object)?.sight`, `battlefield.shroudShy = object => infoOf(object)?.moveToShroud === false`.
- [ ] **Step 2: Grid update** `private updateVision(seconds: number)` in `render()` (game seconds, every `VISION_INTERVAL = 0.25`; also on the first frame): sightings per owner – units not dead, not `underground`, not `carried`, with a parent: position, radius `sightOf ?? 5`; structures not dead: footprint centre, radius `sight + max(w, h) / 2`. Viewers: every owner on the map but `NEUTRAL`, plus `LOCAL_PLAYER`; each sees the sightings of all owners `allied` with them. Then every structure's `userData.seenBy` (`Set<Owner>`) gains each viewer whose `visibleArea` covers its footprint. Then `scene.traverse` and `withVision` every mesh/points material (also listen to the scene's `'childadded'` for new top-level objects).
- [ ] **Step 3: Texture**: a `DataTexture` (RGBA, linear filter) over the same rectangle; each frame in `render()` move a `Float32Array` of shown values towards the local player's layer (`explored` → R, `visible` → G) by `real / VISION_FADE` (`VISION_FADE = 0.5` s, `FogRate=.5`), upload only while something changed. Before `renderer.render`: `visionOn = mode !== 'open'`, `visionUnproject`, `visionViewport`. `renderMinimap` renders with `visionOn = 0`.
- [ ] **Step 4: Verify in Chromium** (see `CLAUDE.md`, memory „Browser tests from a worktree“): `/skirmish` with a hard-coded `setVisionMode('fog')` for the moment → black map with a ragged soft-edged circle round the MCV; drive a unit away → the ground behind it greys, stays uncovered; cliffs, trees and Tiberium cut off at the edge, no black silhouettes in the uncovered area; snow map cliffs still snowy; `tf_browser_console` without shader errors.
- [ ] **Step 5: Commit** `Battlefield shows the shroud and the fog`.

### Task 4: Was der Mensch von den anderen sieht

**Files:**
- Modify: `app/lib/game/battlefield.ts`

**Interfaces:**
- Produces (on `Battlefield`):
  ```ts
  knows(viewer: Owner, object: THREE.Object3D): boolean
  // true in mode 'open', for NEUTRAL and allied objects; a structure: seenBy has viewer;
  // a unit: vision.visible(viewer, position)
  ```
- Objects the local player must not see are *fogged*: `userData.fogged = true`, layer 0 disabled on every node (`layers.disable(0)`; never touch `visible`, other systems own it), so they are not drawn, cast no shadow and are not hit by the raycaster.

- [ ] **Step 1: Fogging** each frame in `render()` before drawing: every unit and structure not allied with `LOCAL_PLAYER` is fogged when `!knows(LOCAL_PLAYER, object)`, or when it is dead and its footprint is not `visibleArea` now. Fogged objects leave `selection`. On every grid update re-apply to fogged objects (nodes added later, e.g. a gun on a tower).
- [ ] **Step 2: Picking and radar**: `objectAt`'s footprint fallback and `unitInFrame` skip fogged objects; `radarMarks`' `seen` excludes `userData.fogged`.
- [ ] **Step 3: Ghosts**: in `removeStructure`, when the mode is not `open`, the structure is an enemy of `LOCAL_PLAYER`, `seenBy` has `LOCAL_PLAYER` and its footprint is not `visibleArea` now: add a ghost – a `THREE.Group` of new `THREE.Mesh(node.geometry, node.material)` for each visible mesh node, `matrixAutoUpdate = false`, matrix = the node's `matrixWorld` (not `clone()`: userData holds cycles). On each grid update remove (and forget) ghosts whose footprint is `visibleArea` for `LOCAL_PLAYER`.
- [ ] **Step 4: Placement and MoveToShroud**: `canPlace` and `paveCells` treat a cell not `explored` by `owner` as not free (the preview shows it red). `walk(unit, to)` returns at once when `shroudShy(object)` and `to` is not `explored` by the unit's owner.
- [ ] **Step 5: Verify in Chromium**: a computer player's MCV/base is invisible until a scout gets there, stays (dimmed) when the scout leaves, its units vanish in the fog; no shadow, cursor or click on hidden units; placing a building over black is red; destroying a seen enemy building out of sight leaves it standing until looked at again; an APC (SAPC) does not take a move into black.
- [ ] **Step 6: Commit** `Enemies hide in the fog, seen buildings stay as they were`.

### Task 5: Kampf und Befehle nur auf Bekanntes

**Files:**
- Modify: `app/lib/game/combat.ts`, `app/lib/game/orders.ts`

**Interfaces:**
- Consumes: `Battlefield.knows` (Task 4).

- [ ] **Step 1:** `Combat.targetable`: a hostile `other` that `!this.battlefield.knows(ownerOf(object), other)` is no target (covers `nearestEnemy`, towers, `canAttack`, `attack`). In the units' loop, drop a hostile `fighter.target` the shooter's owner no longer knows (next to the existing dead/underground check).
- [ ] **Step 2:** `Orders.issue` `'attack'`: `if (!battlefield.knows(owner, target)) return fail('Ziel nicht zu sehen')`.
- [ ] **Step 3:** `pnpm test` and `pnpm typecheck` green; in Chromium: no attack cursor on fogged ground, a tower does not fire at a unit nobody of its side sees.
- [ ] **Step 4: Commit** `Units fire only at what their side sees`.

### Task 6: Die Computergegner spielen unter dem Nebel

**Files:**
- Modify: `app/lib/game/ai/view.ts`, `app/lib/game/ai/observe.ts`, `app/lib/game/ai/computer-player.ts`
- Test: `test/computer-player.test.ts`

**Interfaces:**
- Produces: `PlayerView.opponents: Owner[]` – the other players still in the game (anything not dead on the map, walls aside); everyone knows who is beaten. Remove the sentence "There is no fog of war" from the `PlayerView` doc and say what they see now. The AI keeps knowing `starts` and `tiberium` (my call: like the start positions, the fields are public).

- [ ] **Step 1: Failing tests** (update the `view()` helper: `opponents: ['player']`)
  - `'goes for an enemy it cannot see, at their start'`: view with an army big enough to attack (reuse the existing attack test's setup), `enemies` empty → the attack orders (`attackMove`) head for `{ x: 100, z: 100 }` (the player's start) within 3 cells.
  - `'does not take an unseen enemy for beaten'`: same view → `ai.think` gives attack orders at all (none before the fix, since `alive` looked at `enemies`).
  - `'leaves beaten players alone'`: `opponents: []` → no `attackMove`.
- [ ] **Step 2: Run** `pnpm vitest run test/computer-player.test.ts` → the new tests FAIL.
- [ ] **Step 3: Implement**: `alive(view, owner)` → `view.opponents.includes(owner)`; `chooseEnemy` takes its candidates from `view.opponents`; `chooseTarget` falls back to the enemy's start (`view.starts`) when it sees nothing of them. `observe()`: enemy units and structures only where `battlefield.knows(player.id, object)`; `opponents` from all players other than `player` with anything alive on the map.
- [ ] **Step 4: Run** `pnpm test` → PASS; `pnpm typecheck` clean.
- [ ] **Step 5: Commit** `Computer players see only what their units see`.

### Task 7: Radar mit Schleier und Nebel

**Files:**
- Modify: `app/lib/game/battlefield.ts`, `app/components/HudRadar.vue`

**Interfaces:**
- Produces: `Battlefield.radarVision(width: number, height: number): HTMLCanvasElement | undefined` – undefined in mode `open`; else a canvas the radar's size: black (alpha 255) where `LOCAL_PLAYER` has not explored, black at alpha 110 where explored but not visible, clear elsewhere. Pixel (px, py) → `mapPoint(u0 + (px + 0.5) / width * (u1 - u0), v0 + (py + 0.5) / height * (v1 - v0))` → cell (height lift ignored). Rebuilt only when `vision.revision(LOCAL_PLAYER)` or the size changed.

- [ ] **Step 1:** Implement `radarVision`; `HudRadar.drawMarks` draws it first (`ctx.drawImage`), then the marks.
- [ ] **Step 2: Verify in Chromium** with the radar on (`Radar: Immer an`): unexplored black, fogged darker, enemy marks only where seen, remembered buildings shown.
- [ ] **Step 3: Commit** `Radar shows the shroud and the fog`.

### Task 8: Einstellung „Sicht“, Missionen, Doku

**Files:**
- Modify: `app/composables/useSettings.ts`, `app/components/StartupMenu.vue`, `app/pages/skirmish.vue`, `app/components/GameSession.vue`, `app/components/BattlefieldView.vue`, `README.md`

**Interfaces:**
- Produces: `VISION_CHOICES = [['open', 'Offen'], ['shroud', 'Schleier'], ['fog', 'Schleier + Nebel']] as const` and `settings.vision: VisionMode = 'fog'` (`useSettings.ts`); prop `vision?: VisionMode` on `GameSession` (default `'fog'`, so missions get it) and `BattlefieldView` (default `'fog'`), which calls `battlefield.setVisionMode(props.vision)` right after creating the battlefield (remove the hard-coded mode from Task 3).

- [ ] **Step 1:** Settings, toggle „Sicht“ in the skirmish dialog next to „Gelände“ (button cycles the three; `title`: „Offen: die ganze Karte. Schleier: schwarz, bis eine Einheit es gesehen hat (wie das Original). Schleier + Nebel: was gerade keiner sieht, liegt im Nebel – Gegner dort sind unsichtbar.“), `skirmish.vue` passes `:vision="settings.vision"`, `GameSession` hands it on.
- [ ] **Step 2:** README: a row for `vision.ts`/`vision-shader.ts` in the table and a short section „Sicht: Schleier und Nebel“ (what the player sees, the three settings, the AI plays under it too, the values taken from the original).
- [ ] **Step 3:** `pnpm test`, `pnpm typecheck` green; Chromium: each setting behaves as described; a mission starts with shroud and fog.
- [ ] **Step 4: Commit** `Setting „Sicht“: open, shroud, shroud and fog`.
