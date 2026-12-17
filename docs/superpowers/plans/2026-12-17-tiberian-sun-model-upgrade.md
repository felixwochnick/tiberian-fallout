# Tiberian Sun 3D Models & Atmosphere Benchmark Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade five iconic benchmark models (`MMCH`, `STNK`, `NAOBEL`, `MCV`, `GACNST`) to authentic *Tiberian Sun* × Totem Arts *Firestorm* visual fidelity using a reproducible Higgsfield + Blender hybrid pipeline, paired with a moody PBR atmosphere upgrade in Three.js.

**Architecture:** Three.js gains a procedural theater-aware PMREM environment map (`app/lib/game/environment.ts`), `ACESFilmicToneMapping` (with `GroundShader` protected via `toneMapped: false`), and backwards-compatible multi-material `Remap*` team coloring in `app/lib/game/models.ts`. A shared Blender module (`blender/hybrid.py`) imports Higgsfield-generated PBR meshes/textures from `blender/sources/<ID>/`, normalizes orientation/scale/polycount/1024px WebP textures, attaches `Remap*` and `Glow*` materials, and binds them to existing game rigs and NLA clips so every `blender/<ID>.py` reproducibly outputs `blender/<ID>.blend` (Git LFS) and `public/models/<ID>.glb`.

**Tech Stack:** TypeScript, Nuxt 4, Three.js (`0.186.1`), Vitest, Blender 5.x (`bpy`/`bmesh`), Higgsfield MCP (`generate_image`, `generate_3d`), Chromium MCP (`tiberian-fallout`).

**Spec:** [2026-12-17-tiberian-sun-model-upgrade-design.md](file:///home/felix/.gemini/antigravity-cli/worktrees/tiberian-fallout/tiberian_sun_models/docs/superpowers/specs/2026-12-17-tiberian-sun-model-upgrade-design.md)

## Global Constraints

- Coordinate system: `1.0` unit = 1 map cell; Blender `Z` up, front along `-Y` (glTF `+Z`), origin on ground (`Z = 0`) at footprint center.
- GLB format: standard uncompressed glTF meshes + WebP/PNG PBR textures (no Draco, Meshopt, or KTX2 runtime decoders); compatible with `test/models.test.ts` raw `Float32` accessor parsing.
- Budgets: `MMCH`, `STNK`, `NAOBEL`, `MCV` target 6,000–14,000 tris, max 1024×1024 PBR maps, GLB ≤ 2.5 MB; `GACNST` target ≤ 20,000 tris, max 1024×1024 PBR maps, GLB ≤ 3.0 MB.
- House colors & glows: `Remap` / `Remap*` / `userData.remap === true` tint to `houseColour`; additive halos use `Glow*` material names; `STNK` materials remain standard PBR (opaque armor not `BLEND`) for cloak opacity fading (`0.35`).
- Layered building clips (`Build`, `Idle`, `Fire`, `Open`, `Deliver`): no `(node, property)` channel may be driven by more than one layered clip; no node scale > `MAX_SCALE = 20` at rest or in any clip.
- Git workflow (`CLAUDE.md`): check `git lfs version` before committing `.blend` files; commit per completed thematic unit; never push or commit to `main`; code/comments in English, user-facing docs/UI in German.
- Quality gates: `pnpm test` and `pnpm typecheck` must pass after every code/model change.

## Review Focus

- **PBR maps preserved by `applyHouseColour`:** Calling `applyHouseColour` on a `Remap*` PBR material must tint `mat.color` without stripping or nulling `map`, `normalMap`, `roughnessMap`, or `metalnessMap` (pinned in Task 1).
- **Theater switch IBL disposal:** Switching between `temperate` and `snow` in `Battlefield.shapeTerrain()` must update `scene.environment` and cleanly dispose prior PMREM targets with no leak on repeated calls or `Battlefield.dispose()` (pinned in Task 2).
- **`GroundShader` color fidelity under ACES:** Enabling `ACESFilmicToneMapping` must not darken or distort the custom `GroundShader` display colors; `toneMapped: false` is set on the ground `ShaderMaterial` (pinned in Task 2 and visually checked in Task 9).
- **`MCV` ↔ `GACNST` Frame-0 continuity:** Upgrading `MCV.vehicle()` must keep Frame 0 of `GACNST`'s `Build` clip aligned in bounding box and crane reach (`BOOM_PIVOT`, `BOOM_LENGTH`, `CRANE_SPOT`, `PICK`, `HATCH`) so `deploy()` and `Deliver` never pop or miss (pinned in Task 8).
- **glTF export contract drift:** Blender re-exports of imported AI meshes must never drop `walkSpeed` extras, append `.001` to required game nodes (`Turret`, `Cannon`, `Flash`, `FlashL`, `FlashR`), exceed GLB size ceilings, or emit `BLEND` alphaMode on `STNK` armor (pinned in Tasks 5–8).

## File Structure

- **Create `app/lib/game/environment.ts`** — Procedural Tiberian Sun PMREM environment lighting builder (`environmentPalette`, `createEnvironmentScene`, `createBattlefieldEnvironment`) for `temperate` and `snow`.
- **Modify `app/lib/game/models.ts`** — Backwards-compatible `applyHouseColour` support for `Remap*` names and `userData.remap === true`.
- **Modify `app/lib/game/battlefield.ts`** — ACES Filmic tone mapping, `toneMapped: false` on `GroundShader`, procedural IBL setup + theater swap + disposal, shadow bias tuning.
- **Modify `app/lib/game/model-preview.ts`** — Matching ACES Filmic tone mapping + procedural IBL so `/dev/catalog` previews match battlefield look.
- **Create `test/environment.test.ts`** — Unit tests for `environment.ts` palettes, scene light setup, and disposal.
- **Modify `test/models.test.ts`** — Unit tests for `applyHouseColour` PBR `Remap*` behavior + node/clip/extra/size contract assertions for the 5 benchmark GLBs.
- **Create `blender/hybrid.py`** — Shared Blender helpers for Higgsfield GLB/texture import, normalization, decimation, 1024px texture capping, `Remap*` PBR materials, and GLB budget verification.
- **Create `docs/superpowers/references/benchmark-references.md`** — Wiki & Totem Arts *Firestorm* reference dossier and neutral-lit multi-view prompt specs for all 5 models.
- **Create `blender/sources/<ID>/`** — Downloaded Higgsfield raw reference sheets, 3D sub-assembly GLBs, and PBR tile textures (outside `public/`).
- **Modify `blender/MMCH.py`, `blender/STNK.py`, `blender/NAOBEL.py`, `blender/MCV.py`, `blender/GACNST.py`** — Reproducible hybrid build scripts generating `blender/<ID>.blend` and `public/models/<ID>.glb`.

---

### Task 1: Extend `applyHouseColour` for Multi-Material PBR `Remap*` & Verify Test Toolchain

**Files:**
- Modify: `app/lib/game/models.ts`
- Modify: `test/models.test.ts`

**Interfaces:**
- Consumes: `THREE.MeshStandardMaterial`, `Side` in `app/lib/game/models.ts`
- Produces: `applyHouseColour(mat: THREE.MeshStandardMaterial, houseColour: number, side?: Side): void` supporting `mat.name === 'Remap'`, `mat.name.startsWith('Remap')`, and `mat.userData.remap === true` while preserving all PBR texture maps and existing `remapLightness` / `nodColour` / `nodAccent` behavior.

- [ ] **Step 1: Ensure workspace dependencies are installed and baseline tests run**

Run: `pnpm install --frozen-lockfile && pnpm test test/models.test.ts`
Expected: `test/models.test.ts` executes and passes on all existing GLBs.

- [ ] **Step 2: Write failing unit tests for PBR `Remap*` in `test/models.test.ts`**

Add a `describe('applyHouseColour', ...)` block in `test/models.test.ts` importing `THREE` and `applyHouseColour` from `../app/lib/game/models`:

```ts
describe('applyHouseColour', () => {
  it('tints Remap* prefix and userData.remap materials while keeping PBR maps', () => {
    const map = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1)
    const normalMap = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1)
    const metal = new THREE.MeshStandardMaterial({ name: 'RemapMetal', map, normalMap })
    const crystal = new THREE.MeshStandardMaterial({ name: 'ObeliskCrystal' })
    crystal.userData = { remap: true }
    const plain = new THREE.MeshStandardMaterial({ name: 'Steel', color: 0x444444 })

    applyHouseColour(metal, 0x2266cc, 'gdi')
    applyHouseColour(crystal, 0xc42a1c, 'nod')
    applyHouseColour(plain, 0x2266cc, 'gdi')

    expect(metal.color.getHex()).toBe(0x2266cc)
    expect(metal.map).toBe(map)
    expect(metal.normalMap).toBe(normalMap)
    expect(crystal.color.getHex()).toBe(0xc42a1c)
    expect(plain.color.getHex()).toBe(0x444444)
  })

  it('preserves nodColour priority over Remap and keeps remapLightness behavior', () => {
    const nodDark = new THREE.MeshStandardMaterial({ name: 'NodPlate' })
    nodDark.userData = { nodColour: '#3c3d42' }
    applyHouseColour(nodDark, 0x2266cc, 'nod')
    expect(nodDark.color.getHex()).toBe(0x3c3d42)

    const shaded = new THREE.MeshStandardMaterial({ name: 'Camo_Torso' })
    shaded.userData = { remapLightness: 0.7, remapSaturation: 0.5, remapLuminance: 0.45 }
    applyHouseColour(shaded, 0xd8b43a, 'gdi')
    expect(shaded.color.getHex()).not.toBe(0xffffff)
  })
})
```

- [ ] **Step 3: Run the new tests to verify they fail**

Run: `pnpm test test/models.test.ts`
Expected: FAIL on `'tints Remap* prefix and userData.remap materials while keeping PBR maps'` (`metal.color.getHex()` stays `0xffffff`).

- [ ] **Step 4: Implement backwards-compatible `Remap*` / `userData.remap` matching in `app/lib/game/models.ts`**

In `applyHouseColour` (`app/lib/game/models.ts`), extend `shade` type with `remap?: boolean` and update the early-return guard so materials match when `mat.name === 'Remap' || mat.name.startsWith('Remap') || shade.remap === true || shade.remapLightness !== undefined`. Leave `nodColour` priority and `remapLightness` / `nodAccent` math untouched.

- [ ] **Step 5: Run tests and typecheck**

Run: `pnpm test test/models.test.ts && pnpm typecheck`
Expected: PASS and zero TypeScript errors.

- [ ] **Step 6: Commit**

```bash
git add app/lib/game/models.ts test/models.test.ts
git commit -m "support multi-material PBR Remap* team colours"
```

---

### Task 2: Procedural Tiberian Sun Atmosphere IBL & ACES Tone Mapping

**Files:**
- Create: `app/lib/game/environment.ts`
- Modify: `app/lib/game/battlefield.ts`
- Modify: `app/lib/game/model-preview.ts`
- Create: `test/environment.test.ts`

**Interfaces:**
- Consumes: `THREE`, `Theater` (`'temperate' | 'snow'`) from `app/lib/game/landscape.ts`
- Produces:
  - `ENVIRONMENT_INTENSITY = 0.75`
  - `TONE_MAPPING_EXPOSURE = 1.08`
  - `environmentPalette(theater: Theater): { sky: number, horizon: number, ground: number, sun: number, sunIntensity: number, fill: number, fillIntensity: number }`
  - `createEnvironmentScene(theater: Theater, sunDirection?: THREE.Vector3): THREE.Scene`
  - `createBattlefieldEnvironment(renderer: THREE.WebGLRenderer, theater: Theater, sunDirection?: THREE.Vector3): { texture: THREE.Texture, dispose: () => void }`

- [ ] **Step 1: Write failing unit tests in `test/environment.test.ts`**

```ts
import * as THREE from 'three'
import { describe, expect, it } from 'vitest'
import {
  ENVIRONMENT_INTENSITY,
  TONE_MAPPING_EXPOSURE,
  createEnvironmentScene,
  environmentPalette,
} from '../app/lib/game/environment'

describe('battlefield environment', () => {
  it('provides distinct moody palettes for temperate and snow theaters', () => {
    const temp = environmentPalette('temperate')
    const snow = environmentPalette('snow')
    expect(temp.sky).not.toBe(snow.sky)
    expect(temp.ground).not.toBe(snow.ground)
    expect(ENVIRONMENT_INTENSITY).toBeGreaterThanOrEqual(0.5)
    expect(ENVIRONMENT_INTENSITY).toBeLessThanOrEqual(1.0)
    expect(TONE_MAPPING_EXPOSURE).toBeGreaterThanOrEqual(0.95)
    expect(TONE_MAPPING_EXPOSURE).toBeLessThanOrEqual(1.25)
  })

  it('builds a self-contained procedural light box scene for PMREM without external textures', () => {
    const scene = createEnvironmentScene('temperate', new THREE.Vector3(-0.5, 0.8, 0.3).normalize())
    const meshes: THREE.Mesh[] = []
    scene.traverse(obj => { if ((obj as THREE.Mesh).isMesh) meshes.push(obj as THREE.Mesh) })
    expect(meshes.length).toBeGreaterThanOrEqual(4)
    expect(scene.background).toBeInstanceOf(THREE.Color)
  })

  it('keeps GroundShader toneMapped disabled in battlefield.ts', async () => {
    const { readFileSync } = await import('node:fs')
    const { join } = await import('node:path')
    const src = readFileSync(join(__dirname, '..', 'app', 'lib', 'game', 'battlefield.ts'), 'utf8')
    expect(src).toContain('ACESFilmicToneMapping')
    expect(src).toContain('toneMapped: false')
    expect(src).toContain('createBattlefieldEnvironment')
  })
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm test test/environment.test.ts`
Expected: FAIL because `app/lib/game/environment.ts` does not exist.

- [ ] **Step 3: Implement `app/lib/game/environment.ts`**

Create `app/lib/game/environment.ts` exporting `ENVIRONMENT_INTENSITY` (`0.75`), `TONE_MAPPING_EXPOSURE` (`1.08`), `environmentPalette(theater)`, `createEnvironmentScene(theater, sunDirection)`, and `createBattlefieldEnvironment(renderer, theater, sunDirection)`:
- `temperate` palette: gloomy blue-grey overcast sky (`#5c6b7a`), dusty ochre horizon/ground bounce (`#4a3a26` / `#2c2318`), muted warm sun panel (`#ffe3b8`, emissive intensity ~4.5), cool overcast fill panel (`#7d92a8`, intensity ~1.6) plus subtle rim panel so dark Nod metal edges separate cleanly from dark terrain.
- `snow` palette: cold pale steel-blue sky (`#8ca4be`), bright cool snow ground bounce (`#8a96a6`), pale winter sun (`#e6f0ff`, intensity ~4.2).
- `createEnvironmentScene` places an inward-facing environment box/panels with `MeshBasicMaterial` (emissive-like HDR colors via `.color.multiplyScalar(...)`) around the origin aligned with `sunDirection`.
- `createBattlefieldEnvironment` compiles the scene via `new THREE.PMREMGenerator(renderer)` (`fromScene(scene, 0.04)`), disposes the temporary scene geometries/materials and `PMREMGenerator`, and returns `{ texture: rt.texture, dispose: () => rt.dispose() }` (making repeated `dispose()` idempotent).

- [ ] **Step 4: Wire ACES tone mapping, IBL, theater switch, and `GroundShader` protection into `app/lib/game/battlefield.ts` and `app/lib/game/model-preview.ts`**

In `app/lib/game/battlefield.ts`:
- Set `this.renderer.toneMapping = THREE.ACESFilmicToneMapping` and `this.renderer.toneMappingExposure = TONE_MAPPING_EXPOSURE`.
- Add `toneMapped: false` on the `GroundShader` `THREE.ShaderMaterial` so the hand-tuned terrain palette is unaffected by ACES.
- Maintain `private environment?: { texture: THREE.Texture, dispose: () => void }` with a helper `setEnvironment(theater: Theater)` that disposes any previous environment, builds `createBattlefieldEnvironment(this.renderer, theater, SUN_DIRECTION)`, assigns `this.scene.environment = this.environment.texture`, and sets `this.scene.environmentIntensity = ENVIRONMENT_INTENSITY`.
- Call `this.setEnvironment('temperate')` in constructor, `this.setEnvironment(theater)` in `shapeTerrain()`, and `this.environment?.dispose()` in `dispose()`.
- Refine `sun.shadow.bias = -0.0003` and `sun.shadow.normalBias = 0.015` for cleaner shadows on detailed PBR meshes.

In `app/lib/game/model-preview.ts`:
- Set `renderer.toneMapping = THREE.ACESFilmicToneMapping` and `renderer.toneMappingExposure = TONE_MAPPING_EXPOSURE` when initializing the shared preview renderer.
- Cache one shared `temperate` environment via `createBattlefieldEnvironment(renderer, 'temperate')` and assign `scene.environment` + `scene.environmentIntensity = ENVIRONMENT_INTENSITY` on each preview scene.

- [ ] **Step 5: Run full unit test suite and typecheck**

Run: `pnpm test && pnpm typecheck`
Expected: All unit tests PASS and zero TypeScript errors.

- [ ] **Step 6: Commit**

```bash
git add app/lib/game/environment.ts app/lib/game/battlefield.ts app/lib/game/model-preview.ts test/environment.test.ts
git commit -m "add procedural Tiberian Sun IBL environment and ACES tone mapping"
```

---

### Task 3: Shared Hybrid Blender Pipeline (`blender/hybrid.py`) & Local Blender Verification

**Files:**
- Create: `blender/hybrid.py`

**Interfaces:**
- Consumes: `bpy`, `bmesh`, `mathutils` (`Vector`, `Matrix`), `GAPILE as kit`
- Produces (in `blender/hybrid.py`):
  - `SOURCES_DIR`: `os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sources')`
  - `import_source(glb_path: str, name: str, collection) -> bpy.types.Object`: imports a GLB, joins all its mesh children into one clean mesh object with transforms applied, removes stray empties/lights/cameras, links to `collection`.
  - `normalize_mesh(obj, target_size: tuple[float | None, float | None, float | None], align_ground=True, yaw_deg=0.0) -> bpy.types.Object`: rotates by `yaw_deg` around Z so front faces `-Y`, scales uniformly to match the specified non-None axis target(s), centers X/Y (optional), and puts lowest vertex at `Z = 0` when `align_ground=True`, applying transforms.
  - `decimate_to_budget(obj, max_tris: int) -> int`: applies a `DECIMATE` (`COLLAPSE`) modifier if triangulated face count exceeds `max_tris`, preserving UVs and weighted/auto-smooth normals, returns final tri count.
  - `normalize_textures(obj, max_size: int = 1024) -> None`: scales any image datablock used by `obj`'s materials whose width or height exceeds `max_size` down to `max_size` (preserving aspect ratio) and packs it into the `.blend`.
  - `make_remap_material(name: str, hex_colour: str, roughness=0.45, metallic=0.25, emission=None, strength=0.0, nod_accent=False) -> bpy.types.Material`: creates a PBR material whose name starts with `Remap` (and sets `mat['remap'] = True`) for dynamic house color tinting.
  - `apply_pbr_texture_set(name: str, base_color_path: str, normal_path: str | None = None, roughness_path: str | None = None, metallic_path: str | None = None, scale=(1.0, 1.0, 1.0), roughness_default=0.7, metallic_default=0.2, remap_extras: dict | None = None) -> bpy.types.Material`: builds a glTF-export-ready `Principled BSDF` material from image files (with box/UV mapping and optional `remapLightness`/`remapSaturation`/`remapLuminance` extras).
  - `check_glb_budget(glb_path: str, max_bytes: int, max_tris: int) -> dict`: inspects exported GLB byte size and total mesh triangle count, raising `AssertionError` if over budget.

- [ ] **Step 1: Verify Blender headless execution and `git lfs version` on this host**

Run: `git lfs version` and verify headless Blender execution (`blender -b --factory-startup --python-expr "import bpy; print('BLENDER_OK', bpy.app.version_string)"` — if sandboxed `/usr/bin/blender` fails on missing `/opt` shared libraries, re-run with `BypassSandbox: true` or locate the working Blender invocation / MCP server).
Expected: `git-lfs/...` reported and `BLENDER_OK 5.x` printed. Record the working command pattern for Tasks 5–8.

- [ ] **Step 2: Implement `blender/hybrid.py`**

Implement all functions in the Interfaces block above in `blender/hybrid.py`, ensuring:
- Imported GLB PBR textures remain intact (non-color space preserved on Normal / Roughness / Metallic maps; `ShaderNodeNormalMap` kept intact for glTF exporter).
- `import_source` cleanly handles multi-object GLBs by applying world transforms before joining and removing orphan objects/collections created by `bpy.ops.import_scene.gltf`.
- `decimate_to_budget` preserves UVs (`use_collapse_triangulate = False`) and recalculates clean normals.
- `check_glb_budget` parses the glTF JSON chunk directly in Python (zero external deps) to sum primitive triangle counts and check `os.path.getsize(glb_path) <= max_bytes`.

- [ ] **Step 3: Run a headless smoke test of `blender/hybrid.py`**

Run headless Blender executing a short inline verification that imports `public/models/MMCH.glb` via `hybrid.import_source`, calls `normalize_mesh`, `decimate_to_budget(obj, 4000)`, `make_remap_material('RemapPlate', '#d8b43a')`, exports to `/tmp/hybrid_smoke.glb`, and passes `hybrid.check_glb_budget('/tmp/hybrid_smoke.glb', 2_500_000, 4500)`.
Expected: Prints `SMOKE_OK` with tri count ≤ 4500 and byte size ≤ 2.5 MB; remove `/tmp/hybrid_smoke.glb` afterwards.

- [ ] **Step 4: Commit**

```bash
git add blender/hybrid.py
git commit -m "add shared Blender hybrid import and PBR optimization helpers"
```

---

### Task 4: Visual Reference Dossier & Style Bible (5 Benchmark Models)

**Files:**
- Create: `docs/superpowers/references/benchmark-references.md`

**Interfaces:**
- Produces: Detailed silhouette, proportion, faction material palette, and neutral-lit multi-view Higgsfield prompt specifications for `MMCH`, `STNK`, `NAOBEL`, `MCV`, and `GACNST`.

- [ ] **Step 1: Research original Tiberian Sun Wiki & Totem Arts *Firestorm* visual references**

Use `search_web` to inspect references for:
1. GDI Titan (`MMCH`) — Tiberian Sun Wiki + Totem Arts *Firestorm* GDI Titan
2. Nod Stealth Tank (`STNK`) — Tiberian Sun Wiki + Totem Arts *Firestorm* Nod Stealth Tank
3. Nod Obelisk of Light (`NAOBEL`) — Tiberian Sun Wiki + Totem Arts *Firestorm* Obelisk of Light
4. GDI MCV (`MCV`) & GDI Construction Yard (`GACNST`) — Tiberian Sun Wiki + Totem Arts *Firestorm*

- [ ] **Step 2: Write `docs/superpowers/references/benchmark-references.md`**

For each of the 5 models, document:
- Key silhouette & proportion anchors (relative widths, heights, iconic asymmetries, weapon placement, markings).
- Faction PBR surface palette (GDI weathered desert tan/ochre steel, gunmetal joints, hazard stripes, `Remap*` armor panels; Nod dark graphite/charcoal steel & rough dark concrete, crimson `Remap*` trims/emblems, narrow red light slits).
- Exact neutral-lighting, shadow-free multi-view prompt templates for Higgsfield `generate_image` (front, side, 3/4, rear on uniform neutral studio grey, matte overcast lighting so no false shadows bake into albedo).
- Planned sub-assembly split for `generate_3d` (which parts generate together vs separately for clean animation).

- [ ] **Step 3: Commit**

```bash
git add docs/superpowers/references/benchmark-references.md
git commit -m "document Tiberian Sun and Firestorm visual references for benchmark models"
```

---

### Task 5: Benchmark Model 1 – GDI Titan (`MMCH`)

**Files:**
- Create: `blender/sources/MMCH/*` (Higgsfield concept turnarounds & raw PBR GLB sub-assemblies)
- Modify: `blender/MMCH.py`
- Modify: `blender/MMCH.blend` (Git LFS)
- Modify: `public/models/MMCH.glb`
- Modify: `test/models.test.ts`

**Interfaces:**
- Consumes: `blender/hybrid.py`, `blender/walker.py`, `blender/GAPILE.py`, `docs/superpowers/references/benchmark-references.md`
- Produces: Upgraded `public/models/MMCH.glb` & `blender/MMCH.blend` satisfying:
  - Nodes: `Cannon` (origin at breech, barrel along `-Y`), `Flash` (at muzzle), `Body`, `LegL`/`LegR` (`Hip → Knee → Ankle`).
  - Root extra: `walkSpeed` (positive float matching stride).
  - Clips: `Idle`, `Walk`, `Fire`.
  - House color: `Remap*` armor plates & markings; PBR BaseColor/Normal/MetallicRoughness textures ≤ 1024px; total tris 6,000–14,000; GLB ≤ 2.5 MB.

- [ ] **Step 1: Add `MMCH` contract test in `test/models.test.ts`**

Add a `describe('benchmark model contracts', ...)` block with `MMCH` checks:
- Nodes include `Cannon` and `Flash`.
- Animations include `Idle`, `Walk`, `Fire`.
- Root/node extras contain positive `walkSpeed`.
- At least one material name starts with `Remap`.
- GLB byte size `<= 2.5 * 1024 * 1024`.

- [ ] **Step 2: Generate neutral multi-view concept sheets and PBR 3D sub-assemblies via Higgsfield**

1. Call Higgsfield `generate_image` (front, 3/4, side, rear — neutral flat lighting, plain neutral background) for:
   - Titan upper hull / overhanging "hat" torso + shoulder searchlight box + right-side 120mm cannon housing.
   - Titan heavy reverse-armored mech leg (thigh, slanted knee shield, shin with rear hydraulic piston, 3-toed foot + heel spur).
2. Inspect generated images and regenerate if silhouette diverges from the Tiberian Sun / Firestorm reference.
3. Call Higgsfield `generate_3d` (`hyper3d_rodin_v2_5_image_to_3d` or `tripo_h3_1_multiview_to_3d` with `material: 'PBR'` / `pbr: true`) for the torso sub-assembly and the single leg sub-assembly (to be mirrored cleanly in Blender for exact symmetry).
4. Download the resulting raw GLBs into `blender/sources/MMCH/torso.glb` and `blender/sources/MMCH/leg.glb` (plus concept PNGs for documentation).

- [ ] **Step 3: Update `blender/MMCH.py` to assemble, split, rig, animate, and export the hybrid Titan**

Update `blender/MMCH.py` so running headless Blender reproduces `blender/MMCH.blend` and `public/models/MMCH.glb`:
- Import `torso.glb` and `leg.glb` via `hybrid.import_source`, normalize orientation (`-Y` front) and scale to match `MMCH` dimensions (`SCALE = 0.86`, total height ~0.98 cells, hip at `HIP_Z`, `HIP_X`).
- Split `leg.glb` cleanly by Z-bands (hip→knee thigh, knee→ankle shin, ankle→0 foot) and mirror for left/right legs; parent each segment to `walker.Leg` (`Hip → Knee → Ankle`).
- Attach precision Blender-built crisp parts where AI meshes soften edges: straight cylindrical 120mm cannon barrel with muzzle brake (`Cannon`, recoil animated in `Fire`), `Flash` muzzle glow, whip antennas, red roof beacon + `GlowRed`, lit cockpit vision blocks, and `RemapPlate` shoulder/shin/chest house-color panels.
- Decimate combined meshes into 6,000–14,000 tris, cap textures to 1024px via `hybrid.normalize_textures`, key `Idle`, `Walk` (writing exact `walkSpeed`), and `Fire`, save `blender/MMCH.blend`, export `public/models/MMCH.glb`, and run `hybrid.check_glb_budget(OUT, 2_500_000, 14_000)`.

- [ ] **Step 4: Run Blender build, render preview, and verify automated tests**

Run headless Blender on `blender/MMCH.py -- --preview /tmp/preview_MMCH` and inspect preview PNGs via `read_file` to verify silhouette, proportions, leg stance, cannon alignment, and zero AI artifacts.
Run: `pnpm test test/models.test.ts`
Expected: PASS (all existing checks + `MMCH` contract test).

- [ ] **Step 5: Commit**

Verify `git lfs version`, then:
```bash
git add blender/MMCH.py blender/MMCH.blend blender/sources/MMCH public/models/MMCH.glb test/models.test.ts
git commit -m "upgrade GDI Titan (MMCH) with hybrid Higgsfield PBR model"
```

---

### Task 6: Benchmark Model 2 – Nod Stealth Tank (`STNK`)

**Files:**
- Create: `blender/sources/STNK/*`
- Modify: `blender/STNK.py`
- Modify: `blender/STNK.blend` (Git LFS)
- Modify: `public/models/STNK.glb`
- Modify: `test/models.test.ts`

**Interfaces:**
- Consumes: `blender/hybrid.py`, `blender/nodvehicle.py`, `blender/walker.py`, `blender/GAPILE.py`
- Produces: Upgraded `public/models/STNK.glb` & `blender/STNK.blend` satisfying:
  - Nodes: `Turret` (not keyed), `Cannon` (not keyed), `FlashL`, `FlashR`; Root extra `walkSpeed`.
  - Clips: `Idle`, `Walk`, `Fire`.
  - Opaque armor materials have `alphaMode !== 'BLEND'` (cloak-safe); at least one `Remap*` material; 6,000–14,000 tris; GLB ≤ 2.5 MB.

- [ ] **Step 1: Add `STNK` contract test in `test/models.test.ts`**

Extend `describe('benchmark model contracts', ...)` with `STNK`:
- Nodes include `Turret`, `Cannon`, `FlashL`, `FlashR`.
- Animations include `Idle`, `Walk`, `Fire`.
- Root extra contains positive `walkSpeed`.
- At least one `Remap*` material; no non-`Glow*` material uses `alphaMode === 'BLEND'`.
- GLB byte size `<= 2.5 * 1024 * 1024`.

- [ ] **Step 2: Generate neutral multi-view concepts & PBR 3D sub-assemblies via Higgsfield**

1. Generate neutral-lit multi-view concepts (front, side, 3/4, rear) for:
   - Low, razor-faceted dark graphite Nod Stealth Tank hull (F-117-inspired turtle shell with narrow armored canopy and recessed rear launcher bay).
   - Armored triangular track pod (single pod to be mirrored/instanced cleanly across all 4 corners).
   - Compact twin-bank 6-tube missile launcher pod.
2. Generate PBR 3D GLBs via Higgsfield `generate_3d` and download to `blender/sources/STNK/hull.glb`, `pod.glb`, `launcher.glb`.

- [ ] **Step 3: Update `blender/STNK.py` to assemble, rig, animate, and export**

- Import `hull.glb`, `pod.glb`, `launcher.glb` via `hybrid.import_source`, align `-Y` front, normalize to `STNK` footprint (`~1.0` cell, `POD_X`, `POD_Y`, `MOUNT`).
- Place 4 symmetric track pods with rotating road wheels (for `Walk` + accurate `WALK_SPEED`), mount `launcher.glb` under un-keyed `Turret` → `Cannon` with crisp `FlashL` / `FlashR` glow nodes and 6 red-tipped (`RemapMissile`) warheads.
- Add crisp `RemapEmblem` flank delta plates, dark glossy cockpit glass, narrow glowing red sensor strips (`LampRed`/`GlowRed`), decimate into 6,000–14,000 tris, cap textures at 1024px, key `Idle`/`Walk`/`Fire`, save `blender/STNK.blend`, export `public/models/STNK.glb`, check budget via `hybrid.check_glb_budget`.

- [ ] **Step 4: Run Blender build, inspect rendered previews, and run tests**

Run headless Blender on `blender/STNK.py -- --preview /tmp/preview_STNK`, inspect rendered PNGs via `read_file`.
Run: `pnpm test test/models.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add blender/STNK.py blender/STNK.blend blender/sources/STNK public/models/STNK.glb test/models.test.ts
git commit -m "upgrade Nod Stealth Tank (STNK) with hybrid Higgsfield PBR model"
```

---

### Task 7: Benchmark Model 3 – Nod Obelisk of Light (`NAOBEL`)

**Files:**
- Create: `blender/sources/NAOBEL/*`
- Modify: `blender/NAOBEL.py`
- Modify: `blender/NAOBEL.blend` (Git LFS)
- Modify: `public/models/NAOBEL.glb`
- Modify: `test/models.test.ts`

**Interfaces:**
- Consumes: `blender/hybrid.py`, `blender/nodstructure.py`, `blender/GAPILE.py`
- Produces: Upgraded `public/models/NAOBEL.glb` & `blender/NAOBEL.blend` satisfying:
  - Nodes: `Flash` (crystal tip), `Blade`, `TowerLift`, `CrystalGlow`, `ChargeGlow`, `BandGlow`.
  - Layered clips: `Build`, `Idle`, `Fire` with zero shared `(node, property)` channels.
  - `RemapCrystal` + `RemapDelta` house-color materials; 6,000–14,000 tris; GLB ≤ 2.5 MB.

- [ ] **Step 1: Add `NAOBEL` contract test in `test/models.test.ts`**

Extend `describe('benchmark model contracts', ...)` with `NAOBEL`:
- Nodes include `Flash`, `Blade`, `TowerLift`, `CrystalGlow`, `ChargeGlow`, `BandGlow`.
- Animations include `Build`, `Idle`, `Fire`.
- At least one `Remap*` material; GLB byte size `<= 2.5 * 1024 * 1024`.

- [ ] **Step 2: Generate neutral multi-view concepts & PBR 3D sub-assemblies via Higgsfield**

1. Generate neutral-lit multi-view concepts for the 3 cleanly separable moving parts:
   - Armored faceted dark concrete dome & footing (with vents, rivets, central tower socket).
   - Sweeping armored dark steel crescent/sickle blade with reinforced rear strut.
   - Leaning segmented dark concrete/steel obelisk shaft with armored collars, front cooling-fin charge rail, and pronged crystal cradle head.
2. Generate PBR 3D GLBs via Higgsfield `generate_3d` and download to `blender/sources/NAOBEL/dome.glb`, `blade.glb`, `shaft.glb`.

- [ ] **Step 3: Update `blender/NAOBEL.py` with strict layered-clip channel isolation**

- Import and normalize the 3 sub-assemblies onto the 2×2 cell foundation (`±0.5, ±0.5`), preserving the dramatic backward-right lean over the sickle blade.
- Add precision Blender-built `RemapDelta` hexagonal front Nod plate, crimson inner blade trim (`RemapTrim`), faceted emissive laser crystal (`RemapCrystal`) inside the prongs, `Flash` tip node, and `CrystalGlow` / `ChargeGlow` / `BandGlow` (`Glow*`) halos + blinking dome lamps on separate housings/mounts (never parented under a `Build`-scaled-to-`0.001` node).
- Key `Build` (dome rises, blade swings out, shaft lifts along its leaning axis, crystal emerges), `Idle` (band glow pulses, lamps blink), and `Fire` (charge glow sweeps up shaft, crystal charges, flashes at `Flash`, returns to rest).
- Decimate into 6,000–14,000 tris, cap textures to 1024px, save `blender/NAOBEL.blend`, export `public/models/NAOBEL.glb`, verify via `hybrid.check_glb_budget`.

- [ ] **Step 4: Run Blender build, inspect rendered previews, and run tests**

Run headless Blender on `blender/NAOBEL.py -- --preview /tmp/preview_NAOBEL`, inspect `build`, `idle`, `fire` preview PNGs via `read_file`.
Run: `pnpm test test/models.test.ts`
Expected: PASS (zero shared layered-clip channels, zero blown scales, all contracts green).

- [ ] **Step 5: Commit**

```bash
git add blender/NAOBEL.py blender/NAOBEL.blend blender/sources/NAOBEL public/models/NAOBEL.glb test/models.test.ts
git commit -m "upgrade Nod Obelisk of Light (NAOBEL) with hybrid Higgsfield PBR model"
```

---

### Task 8: Benchmark Models 4 & 5 – GDI MCV (`MCV`) & Construction Yard (`GACNST`)

**Files:**
- Create: `blender/sources/MCV/*`
- Create: `blender/sources/GACNST/*`
- Modify: `blender/MCV.py`
- Modify: `blender/MCV.blend` (Git LFS)
- Modify: `public/models/MCV.glb`
- Modify: `blender/GACNST.py`
- Modify: `blender/GACNST.blend` (Git LFS)
- Modify: `public/models/GACNST.glb`
- Modify: `test/models.test.ts`

**Interfaces:**
- Consumes: `blender/hybrid.py`, `blender/GAPILE.py`, `blender/detail.py`
- Produces:
  - `MCV.vehicle(...)` in `blender/MCV.py` returning the upgraded hybrid MCV hierarchy (front crane half + rear hull half + telescoping boom with `BOOM_PIVOT` and `BOOM_LENGTH` preserved for `GACNST.py`).
  - `public/models/MCV.glb` (`Idle`, `Walk`, `walkSpeed`, 6,000–14,000 tris, ≤ 2.5 MB).
  - `public/models/GACNST.glb` (`Build` with Frame 0 = `MCV.vehicle()`, `Idle`, `Deliver`, zero shared layered channels, ≤ 20,000 tris, ≤ 3.0 MB).

- [ ] **Step 1: Add `MCV` and `GACNST` contract tests in `test/models.test.ts`**

Extend `describe('benchmark model contracts', ...)` with:
- `MCV`: animations include `Idle`, `Walk`; root extra has positive `walkSpeed`; at least one `Remap*` material; GLB `<= 2.5 * 1024 * 1024`.
- `GACNST`: animations include `Build`, `Idle`, `Deliver`; at least one `Remap*` material; GLB `<= 3.0 * 1024 * 1024`.

- [ ] **Step 2: Generate Higgsfield PBR sub-assemblies & tileable textures for `MCV` and `GACNST`**

1. For `MCV` (`blender/sources/MCV/`):
   - Neutral multi-view concepts & Higgsfield PBR 3D GLBs for: armored heavy track pod (`pod.glb`, instanced 4×), front cab + crew canopy + crane turret chassis (`front.glb`), rear engine deck hull (`rear.glb`), and detailed 4-step telescoping crane boom (`boom.glb`).
2. For `GACNST` (`blender/sources/GACNST/`):
   - Tileable PBR textures generated/prepared via Higgsfield (`generate_image` seamless weathered GDI armor panels, corrugated industrial metal siding, oil-stained weathered concrete slab — with derived/generated Normal & Roughness maps in Blender or Higgsfield).
   - Hero 3D PBR props via Higgsfield `generate_3d`: industrial ventilation shaft/hood (`vent_hood.glb`), heavy exhaust chimney/generator stack (`chimney.glb`), and heavy roof fan housing (`fan_housing.glb`).

- [ ] **Step 3: Upgrade `blender/MCV.py` (`vehicle()`) and verify `MCV.glb`**

- Refactor `MCV.vehicle()` to assemble the hybrid Higgsfield sub-assemblies (`front.glb`, `rear.glb`, 4× `pod.glb` with animated road wheels, `boom.glb` rigged on `BOOM_PIVOT` with exact `BOOM_LENGTH` so `GACNST`'s crane kinematics stay exact), crisp cab glazing, hazard-striped front bumper, `Remap*` flank stripes, and blinking cab beacon.
- Keep `MCV.py`'s exported constants (`BOOM_PIVOT`, `BOOM_LENGTH`, `materials()`, `vehicle()`) compatible with `GACNST.py`.
- Decimate into 6,000–14,000 tris, cap textures to 1024px, build `blender/MCV.blend` & `public/models/MCV.glb`, verify budget and render previews (`/tmp/preview_MCV`).

- [ ] **Step 4: Upgrade `blender/GACNST.py` using the new `MCV.vehicle()` + PBR hall & hero props**

- Verify Frame 0 of `Build` uses `MCV.vehicle()` identically positioned at origin facing `-Y` (print Frame-0 world bounding box in `GACNST.py` and assert it matches `MCV`'s resting bounding box within `0.02` cells).
- Upgrade the 3×3 concrete slab, curved ribbed GDI hall, corrugated roof panels, and sliding hazard-striped delivery hatch with refined authentic geometry + `hybrid.apply_pbr_texture_set` weathered PBR maps (with `remapLightness`/`remapSaturation`/`remapLuminance` on the hall camo so GDI house color tints cleanly).
- Integrate `vent_hood.glb`, `chimney.glb`, and 3× `fan_housing.glb` (with spinning blades in `Idle`) plus running ridge beacons and crisp `Remap*` bands.
- Ensure strict layered-clip channel isolation across `Build`, `Idle`, and `Deliver`, decimate total hall+crane+props to ≤ 20,000 tris, cap textures at 1024px, save `blender/GACNST.blend`, export `public/models/GACNST.glb`, verify budget and render previews (`/tmp/preview_GACNST`).

- [ ] **Step 5: Run tests and inspect previews for both `MCV` and `GACNST`**

Inspect `/tmp/preview_MCV` and `/tmp/preview_GACNST` (including `GACNST` Build frame 0, Build end, and Deliver mid-frame) via `read_file`.
Run: `pnpm test test/models.test.ts`
Expected: PASS on all models and contract tests.

- [ ] **Step 6: Commit**

```bash
git add blender/MCV.py blender/MCV.blend blender/sources/MCV public/models/MCV.glb \
        blender/GACNST.py blender/GACNST.blend blender/sources/GACNST public/models/GACNST.glb \
        test/models.test.ts
git commit -m "upgrade GDI MCV and Construction Yard (GACNST) with seamless hybrid PBR pipeline"
```

---

### Task 9: In-Game Visual Verification, Atmosphere Calibration & Rollout Playbook

**Files:**
- Modify (only if screenshot calibration reveals tuning needed): `app/lib/game/environment.ts` or `app/lib/game/battlefield.ts`
- Create: `docs/superpowers/references/benchmark-rollout-playbook.md`

**Interfaces:**
- Consumes: All 5 upgraded GLBs in `public/models/`, `app/lib/game/environment.ts`, `battlefield.ts`, `model-preview.ts`
- Produces: Verified Chromium screenshots of `/dev/catalog` and `/skirmish`, green `pnpm test` & `pnpm typecheck`, and a concise rollout playbook documenting actual polycounts, GLB sizes, Higgsfield models/settings, and batch order for the remaining ~85 models.

- [ ] **Step 1: Run full automated test suite and typecheck**

Run: `pnpm test && pnpm typecheck`
Expected: All tests PASS, zero TypeScript errors.

- [ ] **Step 2: Capture Chromium screenshots of `/dev/catalog` and `/skirmish`**

1. Start `pnpm dev` as a background daemon and verify it serves on localhost.
2. Open Chromium via `tiberian-fallout` MCP (`tf_browser_open` on `/dev/catalog` and `/skirmish`, or Playwright/Chromium headless if needed) and capture screenshots of:
   - `/dev/catalog` enlarged previews for `MMCH`, `STNK`, `NAOBEL`, `MCV`, `GACNST`.
   - `/skirmish` (temperate and snow) showing GDI & Nod units/buildings in isometric view, including `MCV` deploying into `GACNST`, `MMCH` walking/firing, `STNK` cloaked & uncloaked, `NAOBEL` charging/firing, and terrain color fidelity under ACES.
   - Check browser console (`tf_browser_console`) for zero WebGL/loader/runtime errors.

- [ ] **Step 3: Calibrate atmosphere/exposure if needed**

Inspect every screenshot via `read_file`. If models look too bright/washed out, too dark in shadows, or `GroundShader` diverges from Tiberian Sun's moody palette, tune `ENVIRONMENT_INTENSITY`, `TONE_MAPPING_EXPOSURE`, or `environmentPalette` in `app/lib/game/environment.ts`, re-run `pnpm test && pnpm typecheck`, and re-capture screenshots to confirm.

- [ ] **Step 4: Write `docs/superpowers/references/benchmark-rollout-playbook.md` and commit**

Record final metrics table (tri count, GLB size, texture resolution, Higgsfield model used) for all 5 models, lessons learned, and the recommended package order for rolling out the remaining ~85 models after user sign-off.

```bash
git add docs/superpowers/references/benchmark-rollout-playbook.md app/lib/game/environment.ts app/lib/game/battlefield.ts
git commit -m "verify benchmark models in-game and document rollout playbook"
```
