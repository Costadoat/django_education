import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { post } from '../api/client'
import { useApi } from '../api/useApi'
import { fieldErrors, FormError } from '../components/Forms'
import { Async, PageTitle } from '../components/Status'
import ReinitialiserMdp from '../components/ReinitialiserMdp'

export default function Suivi() {
  const { etudiantId } = useParams()
  const navigate = useNavigate()
  const eleves = useApi('etudiants/')
  const state = useApi(`etudiants/${etudiantId}/suivi/`)
  const [form, setForm] = useState({ date: new Date().toISOString().slice(0, 10), note: '' })
  const [error, setError] = useState(null)

  const ajouter = async (e) => {
    e.preventDefault()
    setError(null)
    try {
      await post(`etudiants/${etudiantId}/suivi/`, form)
      setForm({ ...form, note: '' })
      state.reload()
    } catch (err) { setError(err) }
  }

  return (
    <>
      <PageTitle> Fiche suivi </PageTitle>
      <select className="form-select w-auto my-1 me-sm-2" value={etudiantId} aria-label="Élève" onChange={(e) => navigate(`/suivi/${e.target.value}`)}>
        {eleves.data?.map((e) => <option key={e.id} value={e.id}>{e.nom} {e.prenom}</option>)}
      </select>
      <Async state={state}>
        {(d) => (
          <>
            <ReinitialiserMdp key={etudiantId} etudiantId={etudiantId} nom={`${d.etudiant.prenom} ${d.etudiant.nom}`} />
            <form onSubmit={ajouter}>
              <FormError error={error} />
              <table><tbody>
                <tr><th><label htmlFor="date">Date :</label></th><td><input type="date" id="date" required value={form.date} style={{ width: 'auto' }}
                                                                                    onChange={(e) => setForm({ ...form, date: e.target.value })} />{fieldErrors(error, 'date')}</td></tr>
                <tr><th><label htmlFor="note">Note :</label></th><td><textarea id="note" rows="4" cols="60" required value={form.note}
                                                                                     onChange={(e) => setForm({ ...form, note: e.target.value })} />{fieldErrors(error, 'note')}</td></tr>
              </tbody></table>
              <input type="submit" value="Envoyer" />
            </form>
            {d.notes.map((n) => (
              <div className="card" style={{ width: '18rem' }} key={n.id}>
                <div className="card-body">
                  <h5 className="card-title">{new Date(n.date).toLocaleDateString('fr-FR')}</h5>
                  <p className="card-text">{n.note}</p>
                </div>
              </div>
            ))}
          </>
        )}
      </Async>
    </>
  )
}
