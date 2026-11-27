/**
 * Calculs des TP interactifs (réponse indicielle et diagramme de Bode).
 * Remplace les anciens endpoints serveur /compute (numpy) : tout est calculé dans le navigateur.
 * Conventions : K sans unité, tau en millisecondes, w0 en rad/s, xi sans unité, échelon E0 = 1.
 */

export function linspace(a, b, n) {
  return Array.from({ length: n }, (_, i) => a + ((b - a) * i) / (n - 1))
}

/** Réponse à un échelon d'un 1er ordre (K, tau en ms) ou d'un 2nd ordre (K, xi, w0). */
export function reponseIndicielle({ ordre, K, tau, xi, w0, duree, n = 1000 }) {
  return linspace(0, duree, n).map((t) => {
    let y
    if (ordre === 1) {
      y = K * (1 - Math.exp((-t * 1000) / tau))
    } else if (xi < 1) {
      const a = Math.sqrt(1 - xi * xi)
      y = K * (1 - (Math.exp(-w0 * xi * t) / a) * Math.sin(w0 * a * t + Math.acos(xi)))
    } else if (xi > 1) {
      const r = Math.sqrt(xi * xi - 1)
      const p1 = -xi * w0 - w0 * r
      const p2 = -xi * w0 + w0 * r
      // NB : l'ancien code serveur omettait le facteur w0 (la réponse ne partait pas de 0)
      y = K * (1 - (w0 / (2 * r)) * (Math.exp(p1 * t) / p1 - Math.exp(p2 * t) / p2))
    } else {
      y = K * (1 - (1 + t * w0) * Math.exp(-t * w0))
    }
    return { x: t, y }
  })
}

/** Module (dB) et phase (°) ; abscisse = log10(ω). 1er ordre : tau en ms. */
export function bode({ ordre, K, tau, xi, w0 }) {
  const wc = ordre === 1 ? 1000 / tau : w0 // pulsation caractéristique en rad/s
  const module = []
  const phase = []
  for (let p = Math.log10(wc) - 3; p < Math.log10(wc) + 3; p += 0.01) {
    const w = 10 ** p
    let re
    let im
    if (ordre === 1) { re = 1; im = w / wc } else { re = 1 - (w / w0) ** 2; im = (2 * xi * w) / w0 }
    module.push({ x: p, y: 20 * Math.log10(K / Math.hypot(re, im)) })
    phase.push({ x: p, y: (-Math.atan2(im, re) * 180) / Math.PI })
  }
  return { module, phase }
}

/** Lit un CSV « t;y » (virgule ou point décimal) pour superposer des mesures. */
export function lireCsv(texte) {
  return texte
    .split(/\r?\n/)
    .map((l) => l.split(/[;\t]/).map((v) => parseFloat(v.replace(',', '.'))))
    .filter((c) => c.length >= 2 && c.every((v) => Number.isFinite(v)))
    .map(([x, y]) => ({ x, y }))
}

const entier = (a, b) => a + Math.floor(Math.random() * (b - a + 1))

/** Système « inconnu » tiré au hasard pour le mode identification. */
export function systemeAleatoire() {
  const ordre = entier(1, 2)
  return {
    ordre,
    K: entier(1, 99) / 10,
    tau: entier(1, 20) * 50,
    w0: entier(1, 100) * 5,
    xi: entier(1, 40) / 20,
  }
}
