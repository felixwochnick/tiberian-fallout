import * as THREE from 'three'
import type { Theater } from './landscape'

/** Strength of the procedural PMREM environment light on PBR materials */
export const ENVIRONMENT_INTENSITY = 0.75
/** ACES Filmic exposure tuned for the moody Tiberian Sun look */
export const TONE_MAPPING_EXPOSURE = 1.08

/** Default sun direction if none is supplied (matches battlefield sun angle) */
const DEFAULT_SUN_DIRECTION = new THREE.Vector3(-0.5, 0.8, 0.3).normalize()
const FORWARD = new THREE.Vector3(0, 0, 1)

export interface EnvironmentPalette {
  sky: number
  horizon: number
  ground: number
  sun: number
  sunIntensity: number
  fill: number
  fillIntensity: number
}

const PALETTES: Record<Theater, EnvironmentPalette> = {
  temperate: {
    sky: 0x5c6b7a,
    horizon: 0x4a3a26,
    ground: 0x2c2318,
    sun: 0xffe3b8,
    sunIntensity: 4.5,
    fill: 0x7d92a8,
    fillIntensity: 1.6,
  },
  snow: {
    sky: 0x8ca4be,
    horizon: 0x7b8ea3,
    ground: 0x8a96a6,
    sun: 0xe6f0ff,
    sunIntensity: 4.2,
    fill: 0xa6bcd4,
    fillIntensity: 1.8,
  },
}

/** Lighting palette for the given map theater */
export function environmentPalette(theater: Theater): EnvironmentPalette {
  return { ...PALETTES[theater] }
}

function makePanel(
  geometry: THREE.BufferGeometry,
  hex: number,
  intensity: number,
  position: THREE.Vector3,
  normalTowardOrigin?: THREE.Vector3,
): THREE.Mesh {
  const color = new THREE.Color(hex).multiplyScalar(intensity)
  const material = new THREE.MeshBasicMaterial({ color, toneMapped: false })
  const mesh = new THREE.Mesh(geometry, material)
  mesh.position.copy(position)
  const dir = (normalTowardOrigin ?? position.clone().negate()).normalize()
  mesh.quaternion.setFromUnitVectors(FORWARD, dir)
  return mesh
}

/**
 * Builds a self-contained procedural light box scene (overcast sky, dusty/snow ground
 * bounce, horizon enclosure, sun panel, cool fill, and rim panel) for PMREM compilation.
 */
export function createEnvironmentScene(theater: Theater, sunDirection = DEFAULT_SUN_DIRECTION): THREE.Scene {
  const palette = PALETTES[theater]
  const scene = new THREE.Scene()
  scene.background = new THREE.Color(palette.horizon)

  const wallGeo = new THREE.PlaneGeometry(36, 36)
  const sunGeo = new THREE.PlaneGeometry(7, 7)
  const fillGeo = new THREE.PlaneGeometry(12, 8)
  const rimGeo = new THREE.PlaneGeometry(10, 6)

  // Enclosing sky, ground bounce, and four horizon walls
  scene.add(
    makePanel(wallGeo, palette.sky, 1, new THREE.Vector3(0, 18, 0), new THREE.Vector3(0, -1, 0)),
    makePanel(wallGeo, palette.ground, 1, new THREE.Vector3(0, -18, 0), new THREE.Vector3(0, 1, 0)),
    makePanel(wallGeo, palette.horizon, 1, new THREE.Vector3(18, 0, 0)),
    makePanel(wallGeo, palette.horizon, 1, new THREE.Vector3(-18, 0, 0)),
    makePanel(wallGeo, palette.horizon, 1, new THREE.Vector3(0, 0, 18)),
    makePanel(wallGeo, palette.horizon, 1, new THREE.Vector3(0, 0, -18)),
  )

  const sunDir = sunDirection.clone().normalize()
  if (sunDir.lengthSq() === 0) sunDir.copy(DEFAULT_SUN_DIRECTION)

  // Sun, cool overcast fill, and subtle rim panel so dark metal silhouettes separate cleanly
  const fillDir = new THREE.Vector3(-sunDir.x, Math.max(0.35, sunDir.y * 0.6), -sunDir.z).normalize()
  const rimDir = new THREE.Vector3(-sunDir.z, 0.35, sunDir.x).normalize()

  scene.add(
    makePanel(sunGeo, palette.sun, palette.sunIntensity, sunDir.clone().multiplyScalar(12)),
    makePanel(fillGeo, palette.fill, palette.fillIntensity, fillDir.multiplyScalar(13)),
    makePanel(rimGeo, palette.fill, palette.fillIntensity * 0.65, rimDir.multiplyScalar(13)),
  )

  return scene
}

/**
 * Compiles a procedural PMREM environment texture for `theater` and disposes all
 * temporary scene and generator resources. Calling the returned `dispose()` is idempotent.
 */
export function createBattlefieldEnvironment(
  renderer: THREE.WebGLRenderer,
  theater: Theater,
  sunDirection = DEFAULT_SUN_DIRECTION,
): { texture: THREE.Texture, dispose: () => void } {
  const scene = createEnvironmentScene(theater, sunDirection)
  const pmrem = new THREE.PMREMGenerator(renderer)
  let target: THREE.WebGLRenderTarget
  try {
    target = pmrem.fromScene(scene, 0.04)
  }
  finally {
    const geometries = new Set<THREE.BufferGeometry>()
    const materials = new Set<THREE.Material>()
    scene.traverse((obj) => {
      const mesh = obj as THREE.Mesh
      if (!mesh.isMesh) return
      geometries.add(mesh.geometry)
      for (const mat of [mesh.material].flat()) materials.add(mat)
    })
    for (const geometry of geometries) geometry.dispose()
    for (const material of materials) material.dispose()
    pmrem.dispose()
  }

  let disposed = false
  return {
    texture: target.texture,
    dispose: () => {
      if (disposed) return
      disposed = true
      target.dispose()
    },
  }
}
