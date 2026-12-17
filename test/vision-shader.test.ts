import * as THREE from 'three'
import { describe, expect, it } from 'vitest'
import { patchVisionFragment, visionUniforms, withVision } from '../app/lib/game/vision-shader'

/** What three hands to onBeforeCompile, as far as the patch needs it */
const fakeShader = (fragmentShader = 'void main() {}') => ({ uniforms: {} as Record<string, THREE.IUniform>, vertexShader: '', fragmentShader })
const compile = (material: THREE.Material, shader: ReturnType<typeof fakeShader>) =>
  material.onBeforeCompile(shader as unknown as THREE.WebGLProgramParametersWithUniforms, undefined as unknown as THREE.WebGLRenderer)
const count = (text: string, part: string) => text.split(part).length - 1

describe('vision shader', () => {
  it('wraps the last main', () => {
    const patched = patchVisionFragment('void helper() {}\nvoid main() { gl_FragColor = vec4(1.0); }')
    expect(patched).toContain('void visionMain() { gl_FragColor')
    expect(count(patched, 'void main()')).toBe(1)
    expect(patched).toContain('visionMain();')
    expect(patched).toContain('discard')
  })

  it('also finds main without a space before the brace', () => {
    expect(patchVisionFragment('void main(){ }')).toContain('void visionMain()')
  })

  it('patches a material once and shares the uniforms', () => {
    const uniforms = visionUniforms()
    const material = new THREE.MeshStandardMaterial()
    withVision(material, uniforms)
    withVision(material, uniforms)
    const shader = fakeShader()
    compile(material, shader)
    expect(shader.uniforms.visionMap).toBe(uniforms.visionMap)
    expect(shader.uniforms.visionOn).toBe(uniforms.visionOn)
    expect(count(shader.fragmentShader, 'void visionMain()')).toBe(1)
  })

  it('keeps an earlier onBeforeCompile and its own cache key', () => {
    const material = new THREE.MeshStandardMaterial()
    material.onBeforeCompile = (shader) => {
      shader.fragmentShader = 'void main() { snow(); }'
    }
    material.customProgramCacheKey = () => 'snow'
    withVision(material, visionUniforms())
    const shader = fakeShader()
    compile(material, shader)
    expect(shader.fragmentShader).toContain('void visionMain() { snow(); }')
    expect(material.customProgramCacheKey()).toBe('snow|vision')
  })

  it('hides effects in the fog instead of dimming them', () => {
    const effect = new THREE.MeshBasicMaterial()
    effect.userData.visionLive = true
    withVision(effect, visionUniforms())
    const shader = fakeShader()
    compile(effect, shader)
    expect(shader.fragmentShader).toContain('#define VISION_LIVE')
    expect(effect.customProgramCacheKey()).toMatch(/\|vision-live$/)
    const plain = new THREE.MeshBasicMaterial()
    withVision(plain, visionUniforms())
    const plainShader = fakeShader()
    compile(plain, plainShader)
    expect(plainShader.fragmentShader).not.toContain('#define VISION_LIVE')
  })

  it('patches a clone of a patched material too', () => {
    const uniforms = visionUniforms()
    const original = new THREE.MeshStandardMaterial()
    withVision(original, uniforms)
    const copy = original.clone()
    withVision(copy, uniforms)
    const shader = fakeShader()
    compile(copy, shader)
    expect(shader.fragmentShader).toContain('void visionMain()')
  })

  it('keeps materials apart that differ only in their onBeforeCompile', () => {
    const plain = new THREE.MeshStandardMaterial()
    const snowy = new THREE.MeshStandardMaterial()
    snowy.onBeforeCompile = (shader) => {
      shader.fragmentShader += '// snow'
    }
    const uniforms = visionUniforms()
    withVision(plain, uniforms)
    withVision(snowy, uniforms)
    expect(plain.customProgramCacheKey()).not.toBe(snowy.customProgramCacheKey())
  })
})
