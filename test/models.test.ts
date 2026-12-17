import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import * as THREE from 'three'
import { describe, expect, it, vi } from 'vitest'
import { applyHouseColour, materialTextures } from '../app/lib/game/models'

/**
 * The clips of a building play at the same time: Build holds its last frame, Idle loops
 * over it, Fire/Open/Deliver run once in between. A channel (node + property) driven by
 * two of them is averaged by three.js – lamps end up at half their size, parts halfway
 * between two places. So every channel belongs to one clip only.
 */
const MODELS = join(__dirname, '..', 'public', 'models')

interface Gltf {
  nodes: { name?: string, extras?: Record<string, unknown>, translation?: number[], scale?: number[] }[]
  meshes?: { primitives: { mode?: number, indices?: number, attributes: Record<string, number> }[] }[]
  materials?: {
    name?: string
    alphaMode?: string
    normalTexture?: unknown
    pbrMetallicRoughness?: { baseColorTexture?: unknown, metallicRoughnessTexture?: unknown }
  }[]
  animations?: { name: string, channels: { sampler: number, target: { node: number, path: string } }[], samplers: { output: number }[] }[]
  accessors: { bufferView: number, byteOffset?: number, count: number, type: string }[]
  bufferViews: { byteOffset?: number }[]
  /** The binary chunk */
  bin: Buffer
}

function gltf(file: string): Gltf {
  const bytes = readFileSync(join(MODELS, file))
  const length = bytes.readUInt32LE(12)
  return { ...JSON.parse(bytes.subarray(20, 20 + length).toString()), bin: bytes.subarray(20 + length + 8) }
}

/** The float values of an accessor */
function floats(model: Gltf, index: number) {
  const accessor = model.accessors[index]!
  const offset = (model.bufferViews[accessor.bufferView]!.byteOffset ?? 0) + (accessor.byteOffset ?? 0)
  const size = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[accessor.type] ?? 1
  return Array.from({ length: accessor.count * size }, (_, i) => model.bin.readFloatLE(offset + i * 4))
}

/** No part is ever scaled up this much: a sign of the exporter making up for a parent scaled down to nothing */
const MAX_SCALE = 20

/** Clips that play together on a building (units switch between their clips instead) */
const LAYERED = ['Build', 'Idle', 'Fire', 'Open', 'Deliver']

const buildings = readdirSync(MODELS).filter(file => file.endsWith('.glb')).filter((file) => {
  const names = (gltf(file).animations ?? []).map(a => a.name)
  return names.includes('Build')
})

describe('all models', () => {
  const all = readdirSync(MODELS).filter(file => file.endsWith('.glb'))
  it.each(all)('%s: no part is blown up at rest', (file) => {
    const model = gltf(file) as Gltf & { nodes: { name?: string, scale?: number[] }[] }
    const blown = model.nodes.filter(node => Math.max(...(node.scale ?? [1]).map(Math.abs)) > MAX_SCALE).map(node => node.name)
    expect(blown).toEqual([])
  })
  it.each(all)('%s: no clip blows a part up', (file) => {
    const model = gltf(file)
    const blown: string[] = []
    for (const clip of model.animations ?? []) {
      for (const channel of clip.channels) {
        if (channel.target.path !== 'scale') continue
        const largest = Math.max(...floats(model, clip.samplers[channel.sampler]!.output).map(Math.abs))
        if (largest > MAX_SCALE) blown.push(`${clip.name} ${model.nodes[channel.target.node]?.name}: ${largest}`)
      }
    }
    expect(blown).toEqual([])
  })
})

describe('building models', () => {
  it.each(buildings)('%s: no channel is driven by two clips that play together', (file) => {
    const model = gltf(file)
    const owner = new Map<string, string>()
    const shared: string[] = []
    for (const clip of model.animations ?? []) {
      if (!LAYERED.includes(clip.name)) continue
      for (const { target } of clip.channels) {
        const key = `${model.nodes[target.node]?.name ?? target.node}:${target.path}`
        const first = owner.get(key)
        if (first && first !== clip.name) shared.push(`${key} (${first}, ${clip.name})`)
        else owner.set(key, clip.name)
      }
    }
    expect(shared).toEqual([])
  })
})

describe('applyHouseColour', () => {
  it('tints Remap* prefix and userData.remap materials while keeping PBR maps', () => {
    const map = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1)
    const normalMap = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1)
    const roughnessMap = new THREE.DataTexture(new Uint8Array([180, 180, 180, 255]), 1, 1)
    const metalnessMap = new THREE.DataTexture(new Uint8Array([200, 200, 200, 255]), 1, 1)
    const legacy = new THREE.MeshStandardMaterial({ name: 'Remap' })
    const metal = new THREE.MeshStandardMaterial({
      name: 'RemapMetal',
      map,
      normalMap,
      roughnessMap,
      metalnessMap,
    })
    const crystal = new THREE.MeshStandardMaterial({ name: 'ObeliskCrystal' })
    crystal.userData = { remap: true }
    const plain = new THREE.MeshStandardMaterial({ name: 'Steel', color: 0x444444 })

    applyHouseColour(legacy, 0x2266cc, 'gdi')
    applyHouseColour(metal, 0x2266cc, 'gdi')
    applyHouseColour(crystal, 0xc42a1c, 'nod')
    applyHouseColour(plain, 0x2266cc, 'gdi')

    expect(legacy.color.getHex()).toBe(0x2266cc)
    expect(metal.color.getHex()).toBe(0x2266cc)
    expect(metal.map).toBe(map)
    expect(metal.normalMap).toBe(normalMap)
    expect(metal.roughnessMap).toBe(roughnessMap)
    expect(metal.metalnessMap).toBe(metalnessMap)
    expect(crystal.color.getHex()).toBe(0xc42a1c)
    expect(plain.color.getHex()).toBe(0x444444)
  })

  it('preserves nodColour priority over Remap and keeps remapLightness behavior', () => {
    const nodDark = new THREE.MeshStandardMaterial({ name: 'NodPlate' })
    nodDark.userData = { nodColour: '#3c3d42' }
    applyHouseColour(nodDark, 0x2266cc, 'nod')
    expect(nodDark.color.getHex()).toBe(0x3c3d42)

    const nodRemap = new THREE.MeshStandardMaterial({ name: 'RemapPlate' })
    nodRemap.userData = { nodColour: '#3c3d42' }
    applyHouseColour(nodRemap, 0x2266cc, 'nod')
    expect(nodRemap.color.getHex()).toBe(0x3c3d42)

    const shaded = new THREE.MeshStandardMaterial({ name: 'Camo_Torso' })
    shaded.userData = { remapLightness: 0.7, remapSaturation: 0.5, remapLuminance: 0.45 }
    applyHouseColour(shaded, 0xd8b43a, 'gdi')
    expect(shaded.color.getHex()).not.toBe(0xffffff)
  })
})

describe('materialTextures', () => {
  it('collects all attached PBR maps and deduplicates shared roughness/metalness textures', () => {
    const map = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1)
    const normalMap = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1)
    const metallicRoughness = new THREE.DataTexture(new Uint8Array([180, 200, 120, 255]), 1, 1)
    const emissiveMap = new THREE.DataTexture(new Uint8Array([255, 0, 0, 255]), 1, 1)
    const aoMap = new THREE.DataTexture(new Uint8Array([220, 220, 220, 255]), 1, 1)
    const bumpMap = new THREE.DataTexture(new Uint8Array([128, 128, 128, 255]), 1, 1)
    const alphaMap = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1)

    const mat = new THREE.MeshStandardMaterial({
      map,
      normalMap,
      roughnessMap: metallicRoughness,
      metalnessMap: metallicRoughness,
      emissiveMap,
      aoMap,
      bumpMap,
      alphaMap,
    })

    const collected = materialTextures(mat)
    expect(collected).toHaveLength(7)
    expect(collected).toEqual(expect.arrayContaining([
      map,
      normalMap,
      metallicRoughness,
      emissiveMap,
      aoMap,
      bumpMap,
      alphaMap,
    ]))

    const spies = collected.map(tex => vi.spyOn(tex, 'dispose'))
    for (const tex of collected) tex.dispose()
    for (const spy of spies) expect(spy).toHaveBeenCalledTimes(1)
  })
})

function triangleCount(model: Gltf): number {
  let tris = 0
  for (const mesh of model.meshes ?? []) {
    for (const prim of mesh.primitives) {
      const mode = prim.mode ?? 4
      const count = prim.indices !== undefined
        ? model.accessors[prim.indices]!.count
        : prim.attributes.POSITION !== undefined
          ? model.accessors[prim.attributes.POSITION]!.count
          : 0
      if (mode === 4) tris += Math.floor(count / 3)
      else if (mode === 5 || mode === 6) tris += Math.max(0, count - 2)
    }
  }
  return tris
}

describe('benchmark model contracts', () => {
  it('MMCH.glb satisfies hybrid PBR, rig, animation, and budget contracts', () => {
    const file = 'MMCH.glb'
    const model = gltf(file)
    const byteSize = statSync(join(MODELS, file)).size
    const nodeNames = model.nodes.map(n => n.name).filter((n): n is string => Boolean(n))
    const animNames = (model.animations ?? []).map(a => a.name)
    const materials = model.materials ?? []

    expect(nodeNames).toEqual(expect.arrayContaining(['Body', 'Cannon', 'Flash']))
    expect(animNames).toEqual(expect.arrayContaining(['Idle', 'Walk', 'Fire']))

    const flash = model.nodes.find(n => n.name === 'Flash')
    expect(Math.max(...(flash?.scale ?? [1]))).toBeLessThan(0.01)

    const cannon = model.nodes.find(n => n.name === 'Cannon')
    expect(cannon?.translation?.[2] ?? 0).toBeGreaterThan(0.09)

    const body = model.nodes.find(n => n.name === 'Body')
    expect(body?.translation ?? [0, 0, 0]).toEqual([0, 0, 0])

    const walkSpeeds = model.nodes
      .map(n => n.extras?.walkSpeed)
      .filter((v): v is number => typeof v === 'number')
    expect(walkSpeeds.some(v => v > 0)).toBe(true)

    expect(materials.some(m => (m.name ?? '').startsWith('Remap'))).toBe(true)
    expect(
      materials.some(m => Boolean(m.normalTexture || m.pbrMetallicRoughness?.metallicRoughnessTexture)),
    ).toBe(true)

    const tris = triangleCount(model)
    expect(tris).toBeGreaterThanOrEqual(6000)
    expect(tris).toBeLessThanOrEqual(14000)
    expect(byteSize).toBeLessThanOrEqual(2.5 * 1024 * 1024)
  })

  it('STNK.glb satisfies hybrid PBR, rig, cloak-safety, animation, and budget contracts', () => {
    const file = 'STNK.glb'
    const model = gltf(file)
    const byteSize = statSync(join(MODELS, file)).size
    const nodeNames = model.nodes.map(n => n.name).filter((n): n is string => Boolean(n))
    const animNames = (model.animations ?? []).map(a => a.name)
    const materials = model.materials ?? []

    expect(nodeNames).toEqual(expect.arrayContaining(['Body', 'Turret', 'Cannon', 'FlashL', 'FlashR']))
    expect(animNames).toEqual(expect.arrayContaining(['Idle', 'Walk', 'Fire']))

    // Turret and Cannon must remain un-keyed so gameplay traverse/elevate works freely
    const keyedNodes = new Set(
      (model.animations ?? []).flatMap(clip =>
        clip.channels.map(ch => model.nodes[ch.target.node]?.name).filter((n): n is string => Boolean(n)),
      ),
    )
    expect(keyedNodes.has('Turret')).toBe(false)
    expect(keyedNodes.has('Cannon')).toBe(false)

    for (const flashName of ['FlashL', 'FlashR']) {
      const flash = model.nodes.find(n => n.name === flashName)
      expect(Math.max(...(flash?.scale ?? [1]))).toBeLessThan(0.01)
    }

    const body = model.nodes.find(n => n.name === 'Body')
    expect(body?.translation ?? [0, 0, 0]).toEqual([0, 0, 0])

    const walkSpeeds = model.nodes
      .map(n => n.extras?.walkSpeed)
      .filter((v): v is number => typeof v === 'number')
    expect(walkSpeeds.some(v => v > 0)).toBe(true)

    expect(materials.some(m => (m.name ?? '').startsWith('Remap'))).toBe(true)
    expect(
      materials.some(m => Boolean(m.normalTexture || m.pbrMetallicRoughness?.metallicRoughnessTexture)),
    ).toBe(true)

    // Cloak safety: only additive Glow* materials may use BLEND alphaMode
    const nonGlowBlend = materials.filter(
      m => !(m.name ?? '').startsWith('Glow') && m.alphaMode === 'BLEND',
    )
    expect(nonGlowBlend).toEqual([])

    const tris = triangleCount(model)
    expect(tris).toBeGreaterThanOrEqual(6000)
    expect(tris).toBeLessThanOrEqual(14000)
    expect(byteSize).toBeLessThanOrEqual(2.5 * 1024 * 1024)
  })

  it('NAOBEL.glb satisfies hybrid PBR, rig, animation, and budget contracts', () => {
    const file = 'NAOBEL.glb'
    const model = gltf(file)
    const byteSize = statSync(join(MODELS, file)).size
    const nodeNames = model.nodes.map(n => n.name).filter((n): n is string => Boolean(n))
    const animNames = (model.animations ?? []).map(a => a.name)
    const materials = model.materials ?? []

    expect(nodeNames).toEqual(expect.arrayContaining(['Flash', 'Blade', 'TowerLift', 'CrystalGlow', 'ChargeGlow', 'BandGlow']))
    expect(animNames).toEqual(expect.arrayContaining(['Build', 'Idle', 'Fire']))

    for (const hiddenAtRest of ['Flash', 'ChargeGlow']) {
      const node = model.nodes.find(n => n.name === hiddenAtRest)
      expect(Math.max(...(node?.scale ?? [1]))).toBeLessThan(0.01)
    }

    const materialNames = materials.map(m => m.name ?? '')
    expect(materialNames.some(name => name.startsWith('Remap'))).toBe(true)
    expect(materialNames).toEqual(expect.arrayContaining(['RemapCrystal', 'RemapDelta']))
    expect(
      materials.some(m => Boolean(m.normalTexture || m.pbrMetallicRoughness?.metallicRoughnessTexture)),
    ).toBe(true)

    const tris = triangleCount(model)
    expect(tris).toBeGreaterThanOrEqual(6000)
    expect(tris).toBeLessThanOrEqual(14000)
    expect(byteSize).toBeLessThanOrEqual(2.5 * 1024 * 1024)
  })

  it('MCV.glb satisfies hybrid PBR, rig, animation, and budget contracts', () => {
    const file = 'MCV.glb'
    const model = gltf(file)
    const byteSize = statSync(join(MODELS, file)).size
    const animNames = (model.animations ?? []).map(a => a.name)
    const materials = model.materials ?? []

    expect(animNames).toEqual(expect.arrayContaining(['Idle', 'Walk']))

    const walkSpeeds = model.nodes
      .map(n => n.extras?.walkSpeed)
      .filter((v): v is number => typeof v === 'number')
    expect(walkSpeeds.some(v => v > 0)).toBe(true)

    expect(materials.some(m => (m.name ?? '').startsWith('Remap'))).toBe(true)
    expect(
      materials.some(m => Boolean(m.normalTexture || m.pbrMetallicRoughness?.metallicRoughnessTexture)),
    ).toBe(true)

    const tris = triangleCount(model)
    expect(tris).toBeGreaterThanOrEqual(6000)
    expect(tris).toBeLessThanOrEqual(14000)
    expect(byteSize).toBeLessThanOrEqual(2.5 * 1024 * 1024)
  })

  it('GACNST.glb satisfies hybrid PBR, animation, and budget contracts', () => {
    const file = 'GACNST.glb'
    const model = gltf(file)
    const byteSize = statSync(join(MODELS, file)).size
    const animNames = (model.animations ?? []).map(a => a.name)
    const materials = model.materials ?? []

    expect(animNames).toEqual(expect.arrayContaining(['Build', 'Idle', 'Deliver']))

    expect(materials.some(m => (m.name ?? '').startsWith('Remap'))).toBe(true)
    expect(
      materials.some(m => Boolean(m.normalTexture || m.pbrMetallicRoughness?.metallicRoughnessTexture)),
    ).toBe(true)

    const tris = triangleCount(model)
    expect(tris).toBeLessThanOrEqual(20000)
    expect(byteSize).toBeLessThanOrEqual(3.0 * 1024 * 1024)
  })
})
