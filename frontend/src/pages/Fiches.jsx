import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { put } from '../api/client'
import { useApi } from '../api/useApi'
import { useAuth } from '../auth/AuthContext'
import { fieldErrors, FormError } from '../components/Forms'
import { Tex } from '../components/Html'
import { Async, PageTitle } from '../components/Status'

const libelle = (f) => `${f.nom_court} - ${f.ressource_nom}`

export function FicheSuivi() {
  const state = useApi('fiches/suivi/')
  return (
    <>
      <PageTitle>Liste des fiches</PageTitle>
      <Async state={state}>
        {({ fiches, eleves }) => (
          <div className="row">
            <table id="fiches" className="table table-striped table-bordered fiches"><tbody>
              <tr>
                <th>Eleve</th>
                {fiches.map((f) => <th key={f.id} className="rotate"><Link to={`/fiches/${f.id}`}>{f.reference}</Link></th>)}
              </tr>
              {eleves.map((e) => (
                <tr key={e.id}>
                  <td>{e.nom} {e.prenom}</td>
                  {fiches.map((f) => (
                    <td key={f.id}>
                      {e.fiches_remplies.includes(f.id) ? <Link to={`/fiches/${f.id}?etudiant=${e.id}`}><i className="far fa-file-alt" /></Link> : 'x'}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody></table>
          </div>
        )}
      </Async>
    </>
  )
}

export function FichesListe() {
  const { isTeacher } = useAuth()
  const state = useApi(isTeacher ? null : 'fiches/')
  if (isTeacher) return <FicheSuivi />
  return (
    <>
      <PageTitle>Liste des fiches</PageTitle>
      <Async state={state}>
        {(fiches) => (
          <div className="row">
            <table id="fiches" className="table table-striped sequences"><tbody>
              {fiches.map((f) => (
                <tr key={f.id}>
                  <td className={'ninety ' + (f.rempli ? 'bg-primary' : 'bg-danger')}>
                    <Link to={`/fiches/${f.id}`} className="text-white">{libelle(f)}</Link>
                  </td>
                </tr>
              ))}
            </tbody></table>
          </div>
        )}
      </Async>
    </>
  )
}

export function FicheDetail() {
  const { id } = useParams()
  const { isTeacher } = useAuth()
  const [params] = useSearchParams()
  const etudiant = params.get('etudiant')
  const state = useApi(`fiches/${id}/`, { etudiant })
  const [edition, setEdition] = useState(false)
  const [reponses, setReponses] = useState({})
  const [error, setError] = useState(null)

  useEffect(() => {
    if (state.data) setReponses(Object.fromEntries(state.data.items.map((i) => [i.id, i.reponse])))
  }, [state.data])

  const enregistrer = async (e) => {
    e.preventDefault()
    setError(null)
    try {
      await put(`fiches/${id}/reponses/` + (etudiant ? `?etudiant=${etudiant}` : ''), { reponses })
      setEdition(false)
      state.reload()
    } catch (err) { setError(err) }
  }

  return (
    <Async state={state}>
      {({ fiche, etudiant: eleve, modifiable, items }) => (
        <>
          <PageTitle>{`Fiche synthèse ${fiche.reference} ${fiche.ressource_nom}${eleve && isTeacher ? ` — ${eleve.prenom} ${eleve.nom}` : ''}`}</PageTitle>
          <div align="right"><Link to={`/si/${fiche.sequence_numero}`} className="btn btn-primary">Sequence</Link></div>
          <br />
          <form onSubmit={enregistrer}>
            <FormError error={error} />
            {items.map((it) => (
              <div key={it.id}>
                <div className="card">
                  <div className={'card-header ' + (it.couleur?.includes('bg-') ? it.couleur : '')}>Question {it.numero}</div>
                  <div className="card-body">
                    <Tex text={it.question} />
                    {it.image && <img src={it.image} alt="" className="img-fluid my-2" style={{ maxHeight: 220 }} />}
                    {edition && modifiable ? (
                      <textarea rows="3" cols="60" maxLength="1000" style={{ width: '100%' }} value={reponses[it.id] ?? ''}
                                onChange={(e) => setReponses({ ...reponses, [it.id]: e.target.value })} aria-label={`Réponse à la question ${it.numero}`} />
                    ) : (
                      <p className="mt-2 mb-0"><Tex as="span" text={modifiable ? it.reponse : it.reponse_modele} /></p>
                    )}
                    {fieldErrors(error, 'reponses')}
                  </div>
                </div>
                <br />
              </div>
            ))}
            {edition && modifiable ? (
              <>
                <button type="submit" className="btn btn-primary">Enregistrer</button>{' '}
                <button type="button" className="btn btn-primary" onClick={() => setEdition(false)}>Annuler</button>{' '}
              </>
            ) : (
              modifiable && <><button type="button" className="btn btn-primary" onClick={() => setEdition(true)}>Edit</button>{' '}</>
            )}
            <a className="btn btn-primary" href={`/api/v1/fiches/${id}/pdf/` + (etudiant ? `?etudiant=${etudiant}` : '')}>PDF (peut être long !)</a>
          </form>
        </>
      )}
    </Async>
  )
}
