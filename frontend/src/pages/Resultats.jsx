import { Link, Navigate, useNavigate, useParams } from 'react-router-dom'
import { useApi } from '../api/useApi'
import { useAuth } from '../auth/AuthContext'
import { Async, PageTitle } from '../components/Status'
import { BarresComparaison, RadarComparaison } from '../components/Charts'
import ReinitialiserMdp from '../components/ReinitialiserMdp'

const ONGLETS = [['general', 'Général', ''], ['details', 'Détails', '/details'], ['ds', 'DS', '/ds'], ['autoevaluation', 'Auto évaluation', '/autoevaluation']]

/** Titre, sélecteur d'élève (enseignants) et onglets : même en-tête que resultats.html. */
export function EnTeteResultats({ etudiantId, onglet, etudiant }) {
  const { isTeacher } = useAuth()
  const navigate = useNavigate()
  const eleves = useApi(isTeacher ? 'etudiants/' : null)
  const suffixe = ONGLETS.find((o) => o[0] === onglet)[2]
  return (
    <>
      <PageTitle>{`Résultats${isTeacher && etudiant ? ` de ${etudiant.nom} ${etudiant.prenom}` : ''}`}</PageTitle>
      {isTeacher && (
        <select className="form-select w-auto my-1 me-sm-2" value={etudiantId} aria-label="Élève"
                onChange={(e) => navigate(`/resultats/${e.target.value}${suffixe}`)}>
          {eleves.data?.map((e) => <option key={e.id} value={e.id}>{e.nom} {e.prenom}</option>)}
        </select>
      )}
      {isTeacher && etudiant && <ReinitialiserMdp key={etudiantId} etudiantId={etudiantId} nom={`${etudiant.prenom} ${etudiant.nom}`} />}
      <ul className="nav nav-tabs">
        {ONGLETS.map(([cle, libelle, chemin]) => (
          <li className="nav-item" key={cle}>
            <Link className={'nav-link ' + (cle === onglet ? 'active' : '')} to={`/resultats/${etudiantId}${chemin}`}>{libelle}</Link>
          </li>
        ))}
      </ul>
    </>
  )
}

/** /resultats : un élève est redirigé vers ses résultats, un enseignant vers le premier élève. */
export function ResultatsAccueil() {
  const { user, isTeacher } = useAuth()
  const eleves = useApi(isTeacher ? 'etudiants/' : null)
  if (!isTeacher) return <Navigate to={`/resultats/${user.id}`} replace />
  return (
    <Async state={eleves}>
      {(l) => (l.length ? <Navigate to={`/resultats/${l[0].id}`} replace /> : <><PageTitle>Résultats</PageTitle><p>Aucun élève.</p></>)}
    </Async>
  )
}

const COULEUR = { success: 'table-success', warning: 'table-warning', danger: 'table-danger' }
const fmt = (v) => (v === null || v === undefined ? '' : v.toFixed(1))
const ordinal = (n) => `${n}${n === 1 ? 'er' : 'e'}`

export function Resultats({ onglet = 'general' }) {
  const { etudiantId } = useParams()
  const type = { general: 'general', details: 'competences', ds: 'ds' }[onglet]
  const state = useApi(`etudiants/${etudiantId}/resultats/${type}/`)
  return (
    <>
      <EnTeteResultats etudiantId={etudiantId} onglet={onglet} etudiant={state.data?.etudiant} />
      <br />
      <Async state={state}>
        {(d) => {
          if (onglet === 'general') {
            return d.labels.length ? (
              <><p> Résultats par famille de compétences </p><RadarComparaison data={d} /></>
            ) : <p>Aucune note pour le moment.</p>
          }
          if (onglet === 'details') {
            return d.labels.length === 0 ? <p>Aucune note pour le moment.</p> : (
              <>
                <p> Résultats pour chaque compétences </p>
                <BarresComparaison data={d} />
                <table className="table table-hover">
                  <thead><tr><th scope="col">Id</th><th scope="col">Référence</th><th scope="col">Nom</th><th scope="col">Note</th></tr></thead>
                  <tbody>
                    {(d.competences ?? []).map((c) => (
                      <tr key={c.id} className={COULEUR[c.niveau] || ''}>
                        <td>{c.id}</td>
                        <td><Link to={`/competence/${c.famille_id}/${c.id}`}>{c.reference}</Link></td>
                        <td>{c.nom}</td><td>{fmt(c.moyenne)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            )
          }
          return d.ds.length === 0 ? <p>Aucun DS noté.</p> : d.ds.map((r) => (
            <div key={r.ds.id}>
              <h3 className="my-4">{r.ds.label} <small className="text-muted">({new Date(r.ds.date).toLocaleDateString('fr-FR')})</small></h3>
              <p>
                {r.note !== null ? <b>Note : {r.note.toFixed(1)} / 20</b> : <i>Note non calculable</i>}
                {' '}— {r.taux_traitement} % des questions traitées.
              </p>
              {r.classement && (
                <p>
                  Classement : <b>{ordinal(r.classement.rang)}</b> sur {r.classement.effectif} · moyenne de la classe : <b>{r.classement.moyenne_classe.toFixed(1)} / 20</b>
                </p>
              )}
              <div className="table-responsive">
                <table className="table table-bordered table-sm text-center">
                  <thead><tr><th>Question</th>{r.notes.map((_, i) => <th key={i}>{i + 1}</th>)}</tr></thead>
                  <tbody>
                    <tr><th>Note /5</th>{r.notes.map((n, i) => <td key={i}>{n === null ? 'X' : n}</td>)}</tr>
                    {r.coefficients.length > 0 && <tr><th>Coef.</th>{r.coefficients.map((c, i) => <td key={i}>{c}</td>)}</tr>}
                  </tbody>
                </table>
              </div>
            </div>
          ))
        }}
      </Async>
    </>
  )
}
