import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import * as THREE from 'three'
import { describe, expect, it, vi } from 'vitest'
import {
  ENVIRONMENT_INTENSITY,
  TONE_MAPPING_EXPOSURE,
  createBattlefieldEnvironment,
  createEnvironmentScene,
  environmentPalette,
} from '../app/lib/game/environment'

function collectMeshes(scene: THREE.Scene) {
  const meshes: THREE.Mesh[] = []
  scene.traverse((obj) => {
    if ((obj as THREE.Mesh).isMesh) meshes.push(obj as THREE.Mesh)
  })
  return meshes
}

function colorSignature(meshes: THREE.Mesh[]) {
  return meshes
    .map((mesh) => {
      const mat = mesh.material as THREE.MeshBasicMaterial
      return `${mat.color.r.toFixed(4)},${mat.color.g.toFixed(4)},${mat.color.b.toFixed(4)}`
    })
    .sort()
}

describe('battlefield environment', () => {
  it('provides distinct moody palettes for temperate and snow theaters', () => {
    const temp = environmentPalette('temperate')
    const snow = environmentPalette('snow')
    expect(temp.sky).not.toBe(snow.sky)
    expect(temp.ground).not.toBe(snow.ground)
    expect(temp.horizon).not.toBe(snow.horizon)
    expect(temp.sun).not.toBe(snow.sun)
    expect(temp.fill).not.toBe(snow.fill)
    expect(ENVIRONMENT_INTENSITY).toBeGreaterThanOrEqual(0.5)
    expect(ENVIRONMENT_INTENSITY).toBeLessThanOrEqual(1.0)
    expect(TONE_MAPPING_EXPOSURE).toBeGreaterThanOrEqual(0.95)
    expect(TONE_MAPPING_EXPOSURE).toBeLessThanOrEqual(1.25)
  })

  it('builds a self-contained procedural light box scene for PMREM without external textures', () => {
    const scene = createEnvironmentScene('temperate', new THREE.Vector3(-0.5, 0.8, 0.3).normalize())
    const meshes = collectMeshes(scene)
    expect(meshes.length).toBeGreaterThanOrEqual(4)
    expect(scene.background).toBeInstanceOf(THREE.Color)

    let hasHdrPanel = false
    for (const mesh of meshes) {
      expect(mesh.geometry).toBeInstanceOf(THREE.BufferGeometry)
      expect(mesh.geometry.getAttribute('position')).toBeDefined()
      expect(mesh.material).toBeInstanceOf(THREE.MeshBasicMaterial)
      const mat = mesh.material as THREE.MeshBasicMaterial
      expect(mat.map).toBeNull()
      expect(Number.isFinite(mat.color.r)).toBe(true)
      expect(Number.isFinite(mat.color.g)).toBe(true)
      expect(Number.isFinite(mat.color.b)).toBe(true)
      if (Math.max(mat.color.r, mat.color.g, mat.color.b) > 1) hasHdrPanel = true
    }
    expect(hasHdrPanel).toBe(true)
  })

  it('produces distinct background and panel colors for temperate and snow scenes', () => {
    const sunDir = new THREE.Vector3(-0.5, 0.8, 0.3).normalize()
    const tempScene = createEnvironmentScene('temperate', sunDir)
    const snowScene = createEnvironmentScene('snow', sunDir)

    const tempBg = tempScene.background as THREE.Color
    const snowBg = snowScene.background as THREE.Color
    expect(tempBg).toBeInstanceOf(THREE.Color)
    expect(snowBg).toBeInstanceOf(THREE.Color)
    expect(tempBg.equals(snowBg)).toBe(false)

    const tempMeshes = collectMeshes(tempScene)
    const snowMeshes = collectMeshes(snowScene)
    expect(tempMeshes.length).toBe(snowMeshes.length)
    expect(colorSignature(tempMeshes)).not.toEqual(colorSignature(snowMeshes))
  })

  it('aligns the sun panel with the supplied sunDirection', () => {
    const dirA = new THREE.Vector3(1, 0.5, 0).normalize()
    const dirB = new THREE.Vector3(0, 0.5, -1).normalize()
    const brightest = (scene: THREE.Scene) => {
      return collectMeshes(scene).reduce((best, mesh) => {
        const c = (mesh.material as THREE.MeshBasicMaterial).color
        const bestC = (best.material as THREE.MeshBasicMaterial).color
        return c.r + c.g + c.b > bestC.r + bestC.g + bestC.b ? mesh : best
      })
    }
    const sunA = brightest(createEnvironmentScene('temperate', dirA))
    const sunB = brightest(createEnvironmentScene('temperate', dirB))
    expect(sunA.position.clone().normalize().dot(dirA)).toBeGreaterThan(0.99)
    expect(sunB.position.clone().normalize().dot(dirB)).toBeGreaterThan(0.99)
    expect(sunA.position.distanceTo(sunB.position)).toBeGreaterThan(1)
  })

  it('compiles PMREM texture and disposes temporary resources and render target idempotently', () => {
    const fakeTexture = new THREE.Texture()
    const rtDispose = vi.fn()
    const fromSceneSpy = vi
      .spyOn(THREE.PMREMGenerator.prototype, 'fromScene')
      .mockReturnValue({ texture: fakeTexture, dispose: rtDispose } as unknown as THREE.WebGLRenderTarget)
    const pmremDisposeSpy = vi.spyOn(THREE.PMREMGenerator.prototype, 'dispose')

    try {
      const env = createBattlefieldEnvironment({} as THREE.WebGLRenderer, 'snow')
      expect(fromSceneSpy).toHaveBeenCalledTimes(1)
      expect(fromSceneSpy.mock.calls[0]?.[1]).toBe(0.04)
      expect(pmremDisposeSpy).toHaveBeenCalledTimes(1)
      expect(env.texture).toBe(fakeTexture)

      env.dispose()
      env.dispose()
      expect(rtDispose).toHaveBeenCalledTimes(1)
    }
    finally {
      fromSceneSpy.mockRestore()
      pmremDisposeSpy.mockRestore()
    }
  })

  it('keeps GroundShader toneMapped disabled and wires ACES + IBL in battlefield.ts and model-preview.ts', () => {
    const battlefieldSrc = readFileSync(join(__dirname, '..', 'app', 'lib', 'game', 'battlefield.ts'), 'utf8')
    expect(battlefieldSrc).toContain('ACESFilmicToneMapping')
    expect(battlefieldSrc).toContain('toneMapped: false')
    expect(battlefieldSrc).toContain('createBattlefieldEnvironment')
    expect(battlefieldSrc).toContain('this.environment?.dispose()')

    const previewSrc = readFileSync(join(__dirname, '..', 'app', 'lib', 'game', 'model-preview.ts'), 'utf8')
    expect(previewSrc).toContain('ACESFilmicToneMapping')
    expect(previewSrc).toContain('TONE_MAPPING_EXPOSURE')
    expect(previewSrc).toContain('ENVIRONMENT_INTENSITY')
    expect(previewSrc).toContain('createBattlefieldEnvironment')
  })
})
