import { describe, expect, it } from 'vitest'
import { keptOut, radarShade, Vision } from '../app/lib/game/vision'

describe('vision', () => {
  it('sees a disc of cells round a sighting', () => {
    const vision = new Vision(0, 0, 32, 32, 'fog')
    vision.see('player', [{ x: 10.5, z: 10.5, radius: 2 }])
    expect(vision.visible('player', 12.2, 10.7)).toBe(true)
    expect(vision.visible('player', 13, 10)).toBe(false)
    expect(vision.visible('player', 11, 11)).toBe(true)
    expect(vision.visible('ai1', 10, 10)).toBe(false)
  })

  it('keeps what was seen explored, but not visible, in fog', () => {
    const vision = new Vision(0, 0, 32, 32, 'fog')
    vision.see('player', [{ x: 10.5, z: 10.5, radius: 2 }])
    vision.see('player', [])
    expect(vision.explored('player', 10, 10)).toBe(true)
    expect(vision.visible('player', 10, 10)).toBe(false)
  })

  it('shows explored ground as visible with the shroud only', () => {
    const vision = new Vision(0, 0, 32, 32, 'shroud')
    vision.see('player', [{ x: 10.5, z: 10.5, radius: 2 }])
    vision.see('player', [])
    expect(vision.visible('player', 10, 10)).toBe(true)
    expect(vision.visible('player', 20, 20)).toBe(false)
  })

  it('sees everything when open', () => {
    const vision = new Vision(0, 0, 32, 32, 'open')
    expect(vision.visible('ai9', 5, 5)).toBe(true)
    expect(vision.explored('ai9', 5, 5)).toBe(true)
    expect(vision.exploredArea('ai9', { x: 0, z: 0, w: 4, h: 4 })).toBe(true)
  })

  it('answers for areas', () => {
    const vision = new Vision(0, 0, 32, 32, 'fog')
    vision.see('player', [{ x: 5.5, z: 5.5, radius: 1 }])
    expect(vision.visibleArea('player', { x: 6, z: 5, w: 3, h: 1 })).toBe(true)
    expect(vision.visibleArea('player', { x: 8, z: 8, w: 2, h: 2 })).toBe(false)
    expect(vision.exploredArea('player', { x: 5, z: 5, w: 1, h: 1 })).toBe(true)
    expect(vision.exploredArea('player', { x: 5, z: 5, w: 3, h: 1 })).toBe(false)
  })

  it('ignores cells off the grid', () => {
    const vision = new Vision(-4, -4, 8, 8, 'fog')
    expect(() => vision.see('player', [{ x: 3.5, z: 3.5, radius: 3 }])).not.toThrow()
    expect(vision.visible('player', 3, 3)).toBe(true)
    expect(vision.visible('player', 5, 3)).toBe(false)
    expect(vision.visible('player', -100, 0)).toBe(false)
  })

  it('counts revisions only on change', () => {
    const vision = new Vision(0, 0, 32, 32, 'fog')
    expect(vision.revision('player')).toBe(0)
    vision.see('player', [{ x: 10.5, z: 10.5, radius: 2 }])
    const first = vision.revision('player')
    expect(first).toBeGreaterThan(0)
    vision.see('player', [{ x: 10.5, z: 10.5, radius: 2 }])
    expect(vision.revision('player')).toBe(first)
    vision.see('player', [])
    expect(vision.revision('player')).toBeGreaterThan(first)
  })

  it('hands out its layer row by row', () => {
    const vision = new Vision(10, 20, 4, 3, 'fog')
    vision.see('player', [{ x: 12.5, z: 21.5, radius: 0.5 }])
    const layer = vision.layer('player')!
    const index = (21 - 20) * 4 + (12 - 10)
    expect(layer.visible[index]).toBe(1)
    expect([...layer.visible].filter((v, i) => v && i !== index)).toEqual([])
    expect(vision.layer('nobody')).toBeUndefined()
  })

  it('shades the radar: black over the shroud, dark in the fog, clear where seen', () => {
    const vision = new Vision(0, 0, 32, 32, 'fog')
    vision.see('player', [{ x: 10.5, z: 10.5, radius: 2 }])
    vision.see('player', [{ x: 20.5, z: 20.5, radius: 2 }])
    expect(radarShade(vision, 'player', 5, 5)).toBe(255)
    expect(radarShade(vision, 'player', 10, 10)).toBe(110)
    expect(radarShade(vision, 'player', 20, 20)).toBe(0)
    vision.mode = 'shroud'
    expect(radarShade(vision, 'player', 10, 10)).toBe(0)
    vision.mode = 'open'
    expect(radarShade(vision, 'player', 5, 5)).toBe(0)
  })

  it('keeps the human player\'s orders out of the shroud, not the computer players\' or a mission\'s', () => {
    const vision = new Vision(0, 0, 32, 32, 'fog')
    vision.see('player', [{ x: 10.5, z: 10.5, radius: 2 }])
    expect(keptOut(vision, 'player', 25, 25)).toBe(true)
    expect(keptOut(vision, 'player', 10, 10)).toBe(false)
    expect(keptOut(vision, 'ai1', 25, 25)).toBe(false)
    expect(keptOut(vision, 'enemy', 25, 25)).toBe(false)
    vision.mode = 'open'
    expect(keptOut(vision, 'player', 25, 25)).toBe(false)
  })
})
