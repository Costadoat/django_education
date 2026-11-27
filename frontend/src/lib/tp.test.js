import { describe, expect, it } from 'vitest'
import { bode, lireCsv, reponseIndicielle } from './tp'

describe('réponse indicielle', () => {
  it('1er ordre : 63,2 % de K à t = tau', () => {
    const r = reponseIndicielle({ ordre: 1, K: 2, tau: 100, duree: 0.1, n: 2 })
    expect(r[1].y).toBeCloseTo(2 * (1 - Math.exp(-1)), 6)
  })
  it.each([0.3, 1, 2.5])('2nd ordre xi=%s : valeur finale = K, départ à 0', (xi) => {
    const r = reponseIndicielle({ ordre: 2, K: 3, xi, w0: 50, duree: 5, n: 500 })
    expect(r[0].y).toBeCloseTo(0, 6)
    expect(r.at(-1).y).toBeCloseTo(3, 3)
  })
})

describe('Bode', () => {
  it('1er ordre : -3 dB et -45° à w = 1/tau', () => {
    const { module, phase } = bode({ ordre: 1, K: 1, tau: 1000 })
    const i = module.reduce((b, p, k) => (Math.abs(p.x) < Math.abs(module[b].x) ? k : b), 0)
    expect(module[i].y).toBeCloseTo(-3.01, 1)
    expect(phase[i].y).toBeCloseTo(-45, 0)
  })
  it('2nd ordre : phase -90° à w0, gain K en basse fréquence', () => {
    const { module, phase } = bode({ ordre: 2, K: 2, xi: 0.5, w0: 100 })
    const i = module.reduce((b, p, k) => (Math.abs(p.x - 2) < Math.abs(module[b].x - 2) ? k : b), 0)
    expect(phase[i].y).toBeCloseTo(-90, 0)
    expect(module[0].y).toBeCloseTo(20 * Math.log10(2), 2)
  })
})

describe('CSV', () => {
  it('accepte virgule décimale et ignore les en-têtes', () => {
    expect(lireCsv('t;y\n0,5;1,5\n1;2')).toEqual([{ x: 0.5, y: 1.5 }, { x: 1, y: 2 }])
  })
})
