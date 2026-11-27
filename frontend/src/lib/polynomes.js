/** Lit une liste de coefficients (puissances décroissantes de p). "[1 0,4 1]" → [1, 0.4, 1] */
export function lirePolynome(texte) {
  const coefs = texte.replace(/[[\]]/g, ' ').trim().split(/[\s;]+/).filter(Boolean)
    .map((s) => Number(s.replace(',', '.')))
  if (!coefs.length || coefs.some((c) => !Number.isFinite(c))) throw new Error(`Coefficients invalides : « ${texte} »`)
  while (coefs.length > 1 && coefs[0] === 0) coefs.shift() // zéros de tête inutiles
  if (coefs.every((c) => c === 0)) throw new Error('Un polynôme ne peut pas être nul.')
  return coefs
}

/** P(jω) par Horner → [Re, Im] */
function evalJw(coefs, w) {
  let re = 0, im = 0
  for (const c of coefs) [re, im] = [-im * w + c, re * w] // (re + j·im)·jω + c
  return [re, im]
}

/** Nombre de racines en p = 0 (coefficients nuls en fin de liste) */
function racinesNulles(c) {
  let n = 0
  while (n < c.length - 1 && c[c.length - 1 - n] === 0) n++
  return n
}

/** Plage de pulsations (en décades) estimée à partir des rapports de coefficients */
function plageAuto(...polys) {
  const ex = []
  for (const c of polys) {
    const idx = c.map((v, i) => (v ? i : -1)).filter((i) => i >= 0)
    for (let k = 1; k < idx.length; k++) {
      const [j, i] = [idx[k - 1], idx[k]]
      ex.push(Math.log10(Math.abs(c[i] / c[j])) / (i - j))
    }
  }
  if (!ex.length) return [-2, 2]
  return [Math.floor(Math.min(...ex)) - 2, Math.ceil(Math.max(...ex)) + 2]
}

/** Diagramme de Bode de H(p) = N(p)/D(p) */
export function bodePolynome(num, den, n = 600) {
  const [a, b] = plageAuto(num, den)
  const xs = [], gains = [], brutes = []
  for (let k = 0; k < n; k++) {
    const x = a + ((b - a) * k) / (n - 1), w = 10 ** x
    const [nr, ni] = evalJw(num, w), [dr, di] = evalJw(den, w)
    xs.push(x)
    gains.push(20 * Math.log10(Math.hypot(nr, ni) / Math.hypot(dr, di)))
    brutes.push(((Math.atan2(ni, nr) - Math.atan2(di, dr)) * 180) / Math.PI)
  }
  // Déroulement de la phase (supprime les sauts de ±360°)
  const phases = [brutes[0]]
  let decal = 0
  for (let k = 1; k < n; k++) {
    decal -= 360 * Math.round((brutes[k] + decal - phases[k - 1]) / 360)
    phases.push(brutes[k] + decal)
  }
  // Recalage sur la phase basse fréquence théorique : 90°·(zéros − pôles en 0), −180° si gain statique < 0
  const zN = racinesNulles(num), zD = racinesNulles(den)
  const signe = num[num.length - 1 - zN] / den[den.length - 1 - zD]
  const phi0 = 90 * (zN - zD) + (signe < 0 ? -180 : 0)
  const recal = 360 * Math.round((phi0 - phases[0]) / 360)

  const module = [], phase = []
  xs.forEach((x, k) => {
    if (Number.isFinite(gains[k])) module.push({ x, y: gains[k] })
    phase.push({ x, y: phases[k] + recal })
  })
  return { module, phase }
}

/** Affichage lisible : [1, 0.4, 1] → "p² + 0.4p + 1" */
export function textePolynome(c) {
  const exp = ['', '', '²', '³', '⁴', '⁵', '⁶', '⁷', '⁸', '⁹']
  const d = c.length - 1
  return c.map((v, i) => [v, d - i]).filter(([v]) => v !== 0).map(([v, n], i) => {
    const a = Math.abs(v)
    const terme = (n && a === 1 ? '' : String(a)) + (n ? 'p' + (exp[n] ?? '^' + n) : '')
    return i === 0 ? (v < 0 ? '−' : '') + terme : (v < 0 ? ' − ' : ' + ') + terme
  }).join('')
}
