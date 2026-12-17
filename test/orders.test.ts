import * as THREE from 'three'
import { describe, expect, it } from 'vitest'
import { type OrderContext, Orders } from '../app/lib/game/orders'

/** A unit or building on the map, as far as orders look at it */
function thing(netId: number, owner: string, unit = false) {
  const object = new THREE.Object3D()
  object.userData = { netId, owner, ...(unit ? { unit: {} } : {}) }
  return object
}

/** Orders over a few objects; `known` says what the player sees, `attacks` records combat.attack */
function setup(known: (object: THREE.Object3D) => boolean) {
  const shooter = thing(1, 'player', true)
  const target = thing(7, 'ai1', true)
  const attacks: THREE.Object3D[][] = []
  const ctx = {
    battlefield: {
      objectById: (id: number) => [shooter, target].find(o => o.userData.netId === id),
      knows: (_viewer: string, object: THREE.Object3D) => known(object),
      clearWaypoints: () => {},
      heightAt: () => 0,
    },
    combat: { attack: (objects: THREE.Object3D[]) => attacks.push(objects) },
    harvesting: { order: () => {} },
    economy: () => ({}),
    techLevel: () => 10,
    place: () => false,
    deploy: () => false,
    sell: () => false,
    repair: () => false,
  } as unknown as OrderContext
  return { orders: new Orders(ctx), attacks }
}

describe('orders', () => {
  it('will not attack what the player does not see', () => {
    const { orders, attacks } = setup(() => false)
    expect(orders.issue('player', { type: 'attack', units: [1], target: 7 })).toEqual({ ok: false, reason: 'Ziel nicht zu sehen' })
    expect(attacks).toEqual([])
  })

  it('attacks what the player sees', () => {
    const { orders, attacks } = setup(() => true)
    expect(orders.issue('player', { type: 'attack', units: [1], target: 7 })).toEqual({ ok: true })
    expect(attacks).toHaveLength(1)
  })
})
