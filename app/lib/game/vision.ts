import { LOCAL_PLAYER, type Owner } from './players'

/**
 * How much of the map a player sees, like the skirmish setting „Sicht“:
 * 'open' the whole map; 'shroud' black until one of theirs has seen it, then open for
 * good (the original, FogOfWar=no); 'fog' as well, but what nobody of theirs sees now
 * lies in the fog, where they see no enemy units.
 */
export type VisionMode = 'open' | 'shroud' | 'fog'

/** Something that sees: its place (world) and how far it sees (cells, Sight=) */
export interface Sighting { x: number, z: number, radius: number }

/** A rectangle of cells (a building's foundation) */
export interface CellArea { x: number, z: number, w: number, h: number }

interface Layer {
  /** 1 where they have ever seen the cell (ShroudGrow=no: it never closes again) */
  explored: Uint8Array
  /** 1 where they see the cell now */
  visible: Uint8Array
  revision: number
}

/**
 * What each player has explored of the map and what they see now, one byte per cell
 * over a rectangle of cells (row by row, index (z - z0) × width + (x - x0)). A cell is
 * seen from a sighting when its middle is within the sighting's radius. Pure data, so
 * the computer players can see through it just like the human player.
 */
export class Vision {
  private readonly layers = new Map<Owner, Layer>()

  constructor(
    readonly x0: number,
    readonly z0: number,
    readonly width: number,
    readonly depth: number,
    public mode: VisionMode = 'open',
  ) {}

  /** What `viewer` sees now (all their and their allies' sightings): it is explored for good */
  see(viewer: Owner, sightings: Sighting[]) {
    const size = this.width * this.depth
    let layer = this.layers.get(viewer)
    if (!layer) {
      layer = { explored: new Uint8Array(size), visible: new Uint8Array(size), revision: 0 }
      this.layers.set(viewer, layer)
    }
    const visible = new Uint8Array(size)
    for (const { x, z, radius } of sightings) {
      const r2 = radius * radius
      const i0 = Math.max(this.x0, Math.floor(x - radius - 0.5))
      const i1 = Math.min(this.x0 + this.width - 1, Math.ceil(x + radius - 0.5))
      const j0 = Math.max(this.z0, Math.floor(z - radius - 0.5))
      const j1 = Math.min(this.z0 + this.depth - 1, Math.ceil(z + radius - 0.5))
      for (let j = j0; j <= j1; j++) {
        const dz = j + 0.5 - z
        const row = (j - this.z0) * this.width - this.x0
        for (let i = i0; i <= i1; i++) {
          const dx = i + 0.5 - x
          if (dx * dx + dz * dz <= r2) visible[row + i] = 1
        }
      }
    }
    let changed = false
    for (let k = 0; k < size; k++) {
      if (visible[k] !== layer.visible[k]) changed = true
      if (visible[k] && !layer.explored[k]) {
        layer.explored[k] = 1
        changed = true
      }
    }
    layer.visible = visible
    if (changed) layer.revision++
  }

  /** Whether `viewer` has ever seen the cell at (x, z) (world) */
  explored(viewer: Owner, x: number, z: number) {
    if (this.mode === 'open') return true
    const k = this.index(x, z)
    return k !== undefined && this.layers.get(viewer)?.explored[k] === 1
  }

  /** Whether `viewer` sees the cell at (x, z) (world) now; with the shroud only, every explored cell */
  visible(viewer: Owner, x: number, z: number) {
    if (this.mode !== 'fog') return this.explored(viewer, x, z)
    const k = this.index(x, z)
    return k !== undefined && this.layers.get(viewer)?.visible[k] === 1
  }

  /** Whether `viewer` sees any cell of the area now */
  visibleArea(viewer: Owner, area: CellArea) {
    return this.cells(area).some(([x, z]) => this.visible(viewer, x, z))
  }

  /** Whether `viewer` has explored every cell of the area */
  exploredArea(viewer: Owner, area: CellArea) {
    return this.cells(area).every(([x, z]) => this.explored(viewer, x, z))
  }

  /** The viewer's bytes (see the class), for the ground's texture and the radar */
  layer(viewer: Owner): { explored: Uint8Array, visible: Uint8Array } | undefined {
    return this.layers.get(viewer)
  }

  /** Grows whenever what `viewer` explored or sees changes */
  revision(viewer: Owner) {
    return this.layers.get(viewer)?.revision ?? 0
  }

  private index(x: number, z: number) {
    const i = Math.floor(x) - this.x0
    const j = Math.floor(z) - this.z0
    return i >= 0 && i < this.width && j >= 0 && j < this.depth ? j * this.width + i : undefined
  }

  private cells({ x, z, w, h }: CellArea) {
    const cells: [number, number][] = []
    for (let j = z; j < z + h; j++) {
      for (let i = x; i < x + w; i++) cells.push([i, j])
    }
    return cells
  }
}

/** How dark the radar is over a cell for `viewer` (alpha of black): the shroud black, the fog dark, clear where they see */
export function radarShade(vision: Vision, viewer: Owner, x: number, z: number) {
  if (!vision.explored(viewer, x, z)) return 255
  return vision.visible(viewer, x, z) ? 0 : 110
}

/**
 * Whether an order to (x, z) keeps out a unit of `owner` that may not go into the shroud
 * (MoveToShroud=no): only the human player's, where they have not looked; the computer
 * players and a mission's enemy go where they please, like the original's
 */
export function keptOut(vision: Vision, owner: Owner, x: number, z: number) {
  return owner === LOCAL_PLAYER && !vision.explored(owner, x, z)
}
