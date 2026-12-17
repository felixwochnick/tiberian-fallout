import * as THREE from 'three'

/**
 * The new 3D models (GLB in public/models, built by the scripts in blender/), by the
 * RULES.INI id of the object they show.
 */
export const MODELS: Record<string, string> = {
  GACNST: '/models/GACNST.glb',
  GAPILE: '/models/GAPILE.glb',
  GAPOWR: '/models/GAPOWR.glb',
  GAPOWRUP: '/models/GAPOWRUP.glb',
  PROC: '/models/PROC.glb',
  GASAND: '/models/GASAND.glb',
  E1: '/models/E1.glb',
  E2: '/models/E2.glb',
  E3: '/models/E3.glb',
  ENGINEER: '/models/ENGINEER.glb',
  MCV: '/models/MCV.glb',
  HARV: '/models/HARV.glb',
  SMECH: '/models/SMECH.glb',
  MMCH: '/models/MMCH.glb',
  DSHP: '/models/DSHP.glb',
  BGGY: '/models/BGGY.glb',
  BIKE: '/models/BIKE.glb',
  SAPC: '/models/SAPC.glb',
  TTNK: '/models/TTNK.glb',
  GAWEAP: '/models/GAWEAP.glb',
  GARADR: '/models/GARADR.glb',
  GASILO: '/models/GASILO.glb',
  GATECH: '/models/GATECH.glb',
  GACTWR: '/models/GACTWR.glb',
  GAVULC: '/models/GAVULC.glb',
  GACSAM: '/models/GACSAM.glb',
  GAHPAD: '/models/GAHPAD.glb',
  GAWALL: '/models/GAWALL.glb',
  GAGATE_A: '/models/GAGATE_A.glb',
  GAPAVE: '/models/GAPAVE.glb',
  NAPOWR: '/models/NAPOWR.glb',
  NAHAND: '/models/NAHAND.glb',
  NAWEAP: '/models/NAWEAP.glb',
  NARADR: '/models/NARADR.glb',
  NATECH: '/models/NATECH.glb',
  NALASR: '/models/NALASR.glb',
  NASAM: '/models/NASAM.glb',
  NAPULS: '/models/NAPULS.glb',
  NAHPAD: '/models/NAHPAD.glb',
  NAWALL: '/models/NAWALL.glb',
  NAGATE_A: '/models/NAGATE_A.glb',
  MEDIC: '/models/MEDIC.glb',
  JUMPJET: '/models/JUMPJET.glb',
  CYBORG: '/models/CYBORG.glb',
  APC: '/models/APC.glb',
  LPST: '/models/LPST.glb',
  ART2: '/models/ART2.glb',
  ORCA: '/models/ORCA.glb',
  APACHE: '/models/APACHE.glb',
  GADEPT: '/models/GADEPT.glb',
  GAROCK: '/models/GAROCK.glb',
  GAFIRE: '/models/GAFIRE.glb',
  GAFSDF: '/models/GAFSDF.glb',
  GAPLUG: '/models/GAPLUG.glb',
  GAPLUG2: '/models/GAPLUG2.glb',
  GAPLUG3: '/models/GAPLUG3.glb',
  GAPLUG4: '/models/GAPLUG4.glb',
  GAGATE_B: '/models/GAGATE_B.glb',
  NAGATE_B: '/models/NAGATE_B.glb',
  NAAPWR: '/models/NAAPWR.glb',
  NAPOST: '/models/NAPOST.glb',
  NASTLH: '/models/NASTLH.glb',
  NAOBEL: '/models/NAOBEL.glb',
  NATMPL: '/models/NATMPL.glb',
  NAMISL: '/models/NAMISL.glb',
  NAWAST: '/models/NAWAST.glb',
  HVR: '/models/HVR.glb',
  SONIC: '/models/SONIC.glb',
  JUGG: '/models/JUGG.glb',
  MOBILEMP: '/models/MOBILEMP.glb',
  LIMPET: '/models/LIMPET.glb',
  HMEC: '/models/HMEC.glb',
  MOBWARG: '/models/MOBWARG.glb',
  GHOST: '/models/GHOST.glb',
  ORCAB: '/models/ORCAB.glb',
  TRNSPORT: '/models/TRNSPORT.glb',
  STNK: '/models/STNK.glb',
  REPAIR: '/models/REPAIR.glb',
  SUBTANK: '/models/SUBTANK.glb',
  REAPER: '/models/REAPER.glb',
  SGEN: '/models/SGEN.glb',
  WEED: '/models/WEED.glb',
  MOBWARN: '/models/MOBWARN.glb',
  CYC2: '/models/CYC2.glb',
  MHIJACK: '/models/MHIJACK.glb',
  SCRIN: '/models/SCRIN.glb',
  /** Firestorm's mobile war factories, deployed: they look like the war factories */
  DGWEAP: '/models/GAWEAP.glb',
  DNWEAP: '/models/NAWEAP.glb',
  /** Tiberium on one cell: nodes Stage1A … Stage3C (growth stage 1–3, variant A–C), show one */
  TIB: '/models/TIB.glb',
  /** Rock for the cliffs: nodes Straight0 … 3 (one cell edge), Outer0/1 and Inner0/1 (corners) */
  CLIFF: '/models/CLIFF.glb',
  /** Tiberium tree (TIBTRE01–03): nodes Tree1 … Tree3, show one; clips Idle and Spread (the spore puff) */
  TIBTRE: '/models/TIBTRE.glb',
  /** The landscape's terrain objects: one node per variant (Oak1, Pine1, Rock1, SnowPine1 …), see landscape.ts */
  PROPS: '/models/PROPS.glb',
}

/** Units without a model of their own yet use the light infantry's */
export const UNIT_FALLBACK = MODELS.E1!

/**
 * How far the light camouflage is brightened towards the GDI sand's brightness (0: the
 * plain shade, 1: just as bright); gold is the sand either way, the other colours get
 * darker with less
 */
const LIGHT_CAMO_BRIGHTENING = 0.5

/** The two sides: GDI wears camouflage in shades of the house colour, Nod dark armour */
export type Side = 'gdi' | 'nod'

/**
 * Nod's camouflage shades: near black with a hint of the house colour; the shade's own
 * lightness only sets the blotches apart (sRGB HSL)
 */
const NOD_LIGHTNESS = { base: 0.06, range: 0.22 }
const NOD_SATURATION = 0.3

/**
 * Paints a model's material in the house colour, in three grades like the original:
 *  - "Remap": the colour as it is (accents: bands, shoulder pads);
 *  - extras remapLightness / remapSaturation (set in blender/): a shade of it, e.g. the
 *    strong camouflage of the infantry, the MCV and the harvester (brown-yellow for
 *    gold, red for red);
 *  - with remapLuminance as well: the light camouflage of the buildings and walkers, a
 *    grey pattern (texture) tinted with a pale shade, brightened towards the GDI sand
 *    (red or blue at the gold's lightness look much darker).
 * For Nod the uniform is dark armour, the house colour stays on the accents: materials
 * with the extra nodColour (armour, helmet, packs) take that colour, the shades become
 * near black – but for those with the extra nodAccent (the red blotches in the
 * camouflage of Nod's vehicles), which stay shades of the house colour.
 */
export function applyHouseColour(mat: THREE.MeshStandardMaterial, houseColour: number, side: Side = 'gdi') {
  const shade = mat.userData as { remap?: boolean, remapLightness?: number, remapSaturation?: number, remapLuminance?: number, nodColour?: string, nodAccent?: boolean }
  if (side === 'nod' && shade.nodColour) {
    mat.color.set(shade.nodColour)
    return
  }
  const isRemap = mat.name === 'Remap' || mat.name.startsWith('Remap') || shade.remap === true
  if (!isRemap && shade.remapLightness === undefined) return
  mat.color.set(houseColour)
  if (shade.remapLightness === undefined) return
  // in sRGB like the factors, which were taken from the colour picker's view
  const { h, s, l } = mat.color.getHSL({ h: 0, s: 0, l: 0 }, THREE.SRGBColorSpace)
  const saturation = s * (shade.remapSaturation ?? 1)
  const lightness = l * shade.remapLightness
  if (side === 'nod') {
    // the accent blotches of Nod's vehicles keep their shade of the house colour
    if (!shade.nodAccent) mat.color.setHSL(h, saturation * NOD_SATURATION, NOD_LIGHTNESS.base + lightness * NOD_LIGHTNESS.range, THREE.SRGBColorSpace)
    return
  }
  mat.color.setHSL(h, saturation, lightness, THREE.SRGBColorSpace)
  const target = shade.remapLuminance
  if (target === undefined) return
  // the lightness at which the shade is as bright as the target; the colour is linear
  // here, like the target
  let low = 0
  let high = 1
  for (let i = 0; i < 16; i++) {
    const mid = (low + high) / 2
    mat.color.setHSL(h, saturation, mid, THREE.SRGBColorSpace)
    const luminance = 0.2126 * mat.color.r + 0.7152 * mat.color.g + 0.0722 * mat.color.b
    if (luminance < target) low = mid
    else high = mid
  }
  mat.color.setHSL(h, saturation, THREE.MathUtils.lerp(lightness, (low + high) / 2, LIGHT_CAMO_BRIGHTENING), THREE.SRGBColorSpace)
}

const MATERIAL_TEXTURE_SLOTS = [
  'map',
  'normalMap',
  'roughnessMap',
  'metalnessMap',
  'emissiveMap',
  'aoMap',
  'bumpMap',
  'alphaMap',
] as const

/** Returns every distinct texture attached to a material's PBR map slots (deduplicated, e.g. shared roughness/metalness maps). */
export function materialTextures(mat: THREE.Material): THREE.Texture[] {
  const textures = new Set<THREE.Texture>()
  const record = mat as unknown as Record<string, unknown>
  for (const slot of MATERIAL_TEXTURE_SLOTS) {
    const value = record[slot]
    if (value instanceof THREE.Texture) textures.add(value)
  }
  return [...textures]
}
