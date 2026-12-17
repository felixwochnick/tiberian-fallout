import * as THREE from 'three'

/** The uniforms every material on the battlefield shares for the shroud and the fog */
export interface VisionUniforms {
  /** One texel per cell: red = explored, green = seen now (0 … 1, softened over time) */
  visionMap: THREE.IUniform<THREE.Texture | null>
  /** The texture's cells: x0, z0, width, depth */
  visionRect: THREE.IUniform<THREE.Vector4>
  /** From normalized device coordinates to the world (camera.matrixWorld × projectionMatrixInverse) */
  visionUnproject: THREE.IUniform<THREE.Matrix4>
  /** The drawing buffer's size in pixels */
  visionViewport: THREE.IUniform<THREE.Vector2>
  /** 0: no shroud, no fog (the whole map open, the radar's picture of the land) */
  visionOn: THREE.IUniform<number>
}

export function visionUniforms(): VisionUniforms {
  return {
    visionMap: { value: null },
    visionRect: { value: new THREE.Vector4(0, 0, 1, 1) },
    visionUnproject: { value: new THREE.Matrix4() },
    visionViewport: { value: new THREE.Vector2(1, 1) },
    visionOn: { value: 0 },
  }
}

/**
 * The shroud and the fog, after whatever the material draws: the fragment's place on
 * the ground (from its depth, so it works for any material, and for a tall building its
 * own cells) looks up the vision texture. Unexplored: discarded, the black clear colour
 * shows, with a ragged edge that darkens towards it like the original's. Explored but
 * not seen now: darker and greyer; effects (VISION_LIVE: fire, smoke, shots, scorch
 * marks) are not seen there at all, they would give away what goes on in the fog.
 */
const VISION_MAIN = /* glsl */ `
uniform sampler2D visionMap;
uniform vec4 visionRect;
uniform mat4 visionUnproject;
uniform vec2 visionViewport;
uniform float visionOn;
float visionHash(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float visionNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(visionHash(i), visionHash(i + vec2(1, 0)), u.x), mix(visionHash(i + vec2(0, 1)), visionHash(i + vec2(1, 1)), u.x), u.y);
}
void main() {
  visionMain();
  if (visionOn < 0.5) return;
  vec4 world = visionUnproject * vec4(gl_FragCoord.xy / visionViewport * 2.0 - 1.0, gl_FragCoord.z * 2.0 - 1.0, 1.0);
  vec2 xz = world.xz / world.w;
  vec2 seen = texture2D(visionMap, (xz - visionRect.xy) / visionRect.zw).rg;
  float ragged = (visionNoise(xz * 1.7) - 0.5) * 0.35;
  float explored = seen.r + ragged;
  if (explored < 0.45) discard;
#ifdef VISION_LIVE
  if (seen.g + ragged * 0.6 < 0.55) discard;
#endif
  float rim = smoothstep(0.45, 0.85, explored);
  float fog = 1.0 - smoothstep(0.35, 0.75, seen.g + ragged * 0.6);
  vec3 c = gl_FragColor.rgb;
  float lum = dot(c, vec3(0.3, 0.55, 0.15));
  c = mix(c, vec3(lum) * vec3(0.85, 0.9, 1.0), fog * 0.6) * (1.0 - fog * 0.5);
  gl_FragColor.rgb = c * rim;
}
`

/** The materials withVision has patched */
const patched = new WeakSet<THREE.Material>()

/**
 * The fragment shader with its main renamed visionMain, run first by the shroud's and
 * the fog's main; `live`: an effect, gone in the fog
 */
export function patchVisionFragment(source: string, live = false) {
  const mains = [...source.matchAll(/void\s+main\s*\(\s*\)/g)]
  const last = mains[mains.length - 1]
  if (!last) return source
  return `${source.slice(0, last.index)}void visionMain()${source.slice(last.index + last[0].length)}\n${live ? '#define VISION_LIVE\n' : ''}${VISION_MAIN}`
}

/**
 * Lets a material show the shroud and the fog (once; materials shared by many models
 * are patched once for all, a clone of one needs it again). Its own onBeforeCompile
 * (snow on the cliffs …) runs first, and its programs stay apart from the material's
 * unpatched ones. An effect's material (userData.visionLive) is gone in the fog.
 */
export function withVision(material: THREE.Material, uniforms: VisionUniforms) {
  // (not a mark in userData: a clone would take it along, but not the patch)
  if (patched.has(material)) return
  patched.add(material)
  const before = material.onBeforeCompile.bind(material)
  // three's own key is the source of onBeforeCompile, which is ours from now on: keep the old one's
  const own = Object.prototype.hasOwnProperty.call(material, 'customProgramCacheKey')
  const source = material.onBeforeCompile.toString()
  const key = own ? material.customProgramCacheKey.bind(material) : () => source
  const live = material.userData.visionLive === true
  material.onBeforeCompile = (shader, renderer) => {
    before(shader, renderer)
    shader.fragmentShader = patchVisionFragment(shader.fragmentShader, live)
    Object.assign(shader.uniforms, uniforms)
  }
  material.customProgramCacheKey = () => `${key()}|vision${live ? '-live' : ''}`
  material.needsUpdate = true
}
