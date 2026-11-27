import { useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { CourbesXY } from '../components/Charts'
import { PageTitle } from '../components/Status'
import { bode, lireCsv, reponseIndicielle, systemeAleatoire } from '../lib/tp'
import { bodePolynome, lirePolynome, textePolynome } from '../lib/polynomes'

const PARAMS = {
  duree: { label: 'Durée (s)', min: 0.1, max: 5, step: 0.1, init: 1 },
  K: { label: 'K', min: 0.1, max: 20, step: 0.1, init: 1 },
  xi: { label: 'ξ', min: 0.05, max: 10, step: 0.05, init: 1 },
  w0: { label: 'ω₀ (rad/s)', min: 5, max: 500, step: 5, init: 50 },
  tau: { label: 'τ (ms)', min: 50, max: 4950, step: 50, init: 500 },
}

const Curseur = ({ nom, valeur, onChange }) => {
  const p = PARAMS[nom]
  return (
    <div className="slider-row mb-2">
      <label htmlFor={'s-' + nom}>{p.label}</label>
      <input id={'s-' + nom} type="range" className="form-range" min={p.min} max={p.max} step={p.step}
             value={valeur} onChange={(e) => onChange(Number(e.target.value))} />
      <output>{valeur}</output>
    </div>
  )
}

const CourbesBode = ({ module, phase }) => (
  <>
    <CourbesXY series={[{ name: 'Gain (dB)', color: '#4087c4', points: module }]} xLabel="log10(ω)" yLabel="Gain (dB)" height={280} />
    <CourbesXY series={[{ name: 'Phase (°)', color: '#2e9d6b', points: phase }]} xLabel="log10(ω)" yLabel="Phase (°)" height={280} />
  </>
)

/** TP interactifs : réponse temporelle (/si/…/app/1) et diagramme de Bode (/si/…/app/2). */
export default function Application() {
  const { numero, appNumero } = useParams()
  const mode = appNumero === '2' ? 'bode' : appNumero === '1' ? 'temporel' : null
  const [choixBrut, setChoix] = useState('premier')
  const [v, setV] = useState(Object.fromEntries(Object.entries(PARAMS).map(([k, p]) => [k, p.init])))
  const [inconnu, setInconnu] = useState(systemeAleatoire)
  const [montrer, setMontrer] = useState(false)
  const [mesures, setMesures] = useState([])
  const [num, setNum] = useState('1')
  const [den, setDen] = useState('1 0.4 1')
  const set = (k) => (x) => setV((s) => ({ ...s, [k]: x }))

  // Le mode « polynômes » n'existe que pour Bode
  const choix = choixBrut === 'polynome' && mode !== 'bode' ? 'premier' : choixBrut
  const identification = choix === 'identification'
  const polynome = choix === 'polynome'
  const modele = identification ? inconnu : { ordre: choix === 'premier' ? 1 : 2, ...v }

  let polys = null, erreur = null
  if (polynome) {
    try { polys = { num: lirePolynome(num), den: lirePolynome(den) } } catch (e) { erreur = e.message }
  }

  const graphique = useMemo(() => {
    if (mode === 'temporel') {
      const duree = identification ? 1 : v.duree
      const series = [{ name: 'Réponse', color: '#4087c4', points: reponseIndicielle({ ...modele, duree }) }]
      if (mesures.length) series.push({ name: 'Mesures', color: '#e5833b', points: mesures })
      return <CourbesXY series={series} xLabel="t (s)" yLabel="s(t)" />
    }
    if (polynome) {
      if (!polys) return <div className="alert alert-danger">{erreur}</div>
      return <CourbesBode {...bodePolynome(polys.num, polys.den)} />
    }
    return <CourbesBode {...bode(modele)} />
  }, [mode, modele, identification, v.duree, mesures, polynome, num, den]) // eslint-disable-line react-hooks/exhaustive-deps

  if (!mode) return <div className="alert alert-warning">Cette application n'est pas disponible.</div>

  const importer = async (e) => {
    const f = e.target.files[0]
    if (f) setMesures(lireCsv(await f.text()))
  }

  const boutons = [['premier', 'Premier ordre'], ['second', 'Second ordre'], ['identification', 'Identification']]
  if (mode === 'bode') boutons.push(['polynome', 'Polynômes'])

  return (
    <>
      <PageTitle subtitle={`Séquence ${numero}`}>{mode === 'temporel' ? 'Réponse temporelle' : 'Diagramme de Bode'}</PageTitle>
      <div className="row g-4">
        <div className="col-lg-4">
          <div className="btn-group mb-3 w-100" role="group" aria-label="Type de système">
            {boutons.map(([k, l]) => (
              <button key={k} type="button" className={'btn btn-sm ' + (choix === k ? 'btn-primary' : 'btn-outline-secondary')}
                      onClick={() => setChoix(k)}>{l}</button>
            ))}
          </div>
          {identification ? (
            <>
              <p className="small text-muted">Un système inconnu est tracé : retrouvez son ordre et ses paramètres à partir de la courbe.</p>
              <div className="form-check mb-2">
                <input id="show" className="form-check-input" type="checkbox" checked={montrer} onChange={(e) => setMontrer(e.target.checked)} />
                <label htmlFor="show" className="form-check-label">Montrer la réponse</label>
              </div>
              {montrer && (
                <p className="alert alert-info py-2">
                  Ordre {inconnu.ordre}, K = {inconnu.K}
                  {inconnu.ordre === 1 ? `, τ = ${inconnu.tau} ms` : `, ξ = ${inconnu.xi}, ω₀ = ${inconnu.w0} rad/s`}
                </p>
              )}
              <button className="btn btn-outline-secondary btn-sm" onClick={() => { setInconnu(systemeAleatoire()); setMontrer(false) }}>
                Nouveau système
              </button>
            </>
          ) : polynome ? (
            <>
              <p className="small text-muted">
                Coefficients par puissances décroissantes de p, séparés par des espaces ou « ; ».
                Ex. « 1 0.4 1 » → p² + 0,4p + 1 ; « 1 0 » → p.
              </p>
              <label htmlFor="num" className="form-label small mb-1">Numérateur N(p)</label>
              <input id="num" className="form-control form-control-sm font-monospace mb-2" value={num} onChange={(e) => setNum(e.target.value)} />
              <label htmlFor="den" className="form-label small mb-1">Dénominateur D(p)</label>
              <input id="den" className="form-control form-control-sm font-monospace mb-2" value={den} onChange={(e) => setDen(e.target.value)} />
              {polys && (
                <p className="alert alert-light py-2 small mb-0">
                  H(p) = ({textePolynome(polys.num)}) / ({textePolynome(polys.den)})
                </p>
              )}
            </>
          ) : (
            <>
              {mode === 'temporel' && <Curseur nom="duree" valeur={v.duree} onChange={set('duree')} />}
              <Curseur nom="K" valeur={v.K} onChange={set('K')} />
              {choix === 'premier' && <Curseur nom="tau" valeur={v.tau} onChange={set('tau')} />}
              {choix === 'second' && (<><Curseur nom="xi" valeur={v.xi} onChange={set('xi')} /><Curseur nom="w0" valeur={v.w0} onChange={set('w0')} /></>)}
            </>
          )}
          {mode === 'temporel' && (
            <div className="mt-3">
              <label className="form-label small" htmlFor="csv">Superposer des mesures (CSV « t;y »)</label>
              <input id="csv" type="file" accept=".csv,.txt" className="form-control form-control-sm" onChange={importer} />
            </div>
          )}
        </div>
        <div className="col-lg-8">{graphique}</div>
      </div>
      <Link to={`/si/${numero}`} className="btn btn-outline-secondary mt-4">← Retour à la séquence</Link>
    </>
  )
}
