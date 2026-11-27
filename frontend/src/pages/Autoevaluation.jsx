import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { put } from '../api/client'
import { useApi } from '../api/useApi'
import { useAuth } from '../auth/AuthContext'
import { Async } from '../components/Status'
import { EnTeteResultats } from './Resultats'

function Ligne({ etudiantId, c, editable }) {
  const [valeur, setValeur] = useState(c.note ?? '')
  const [etat, setEtat] = useState(null)

  const enregistrer = async () => {
    const note = valeur === '' ? null : Number(String(valeur).replace(',', '.'))
    if (note !== null && (Number.isNaN(note) || note < 0 || note > 5)) { setEtat('invalide'); return }
    try {
      await put(`etudiants/${etudiantId}/autoevaluation/${c.id}/`, { note })
      setEtat('ok')
    } catch { setEtat('erreur') }
  }

  return (
    <tr>
      <td><Link to={`/competence/${c.famille_id}/${c.id}`}>{c.reference}</Link></td>
      <td>{c.nom}<br /><small>{c.description}</small></td>
      <td style={{ width: 170 }}>
        {editable ? (
          <>
            <input type="number" min="0" max="5" step="0.5" value={valeur} style={{ width: '5rem', padding: '.25rem .5rem', margin: 0 }}
                   onChange={(e) => { setValeur(e.target.value); setEtat(null) }} onBlur={enregistrer}
                   aria-label={`Note pour ${c.reference}`} /> / 5
          </>
        ) : (c.note ?? '')}
        {etat === 'ok' && <small className="text-success"> Enregistré</small>}
        {etat === 'erreur' && <small className="text-danger"> Échec</small>}
        {etat === 'invalide' && <small className="text-danger"> 0 à 5</small>}
      </td>
    </tr>
  )
}

export default function Autoevaluation() {
  const { etudiantId } = useParams()
  const { user } = useAuth()
  const [sequence, setSequence] = useState('')
  const state = useApi(`etudiants/${etudiantId}/autoevaluation/`, { sequence })
  const editable = user.role === 'student' && String(user.id) === String(etudiantId)
  return (
    <>
      <EnTeteResultats etudiantId={etudiantId} onglet="autoevaluation" etudiant={state.data?.etudiant} />
      <br />
      <Async state={state}>
        {(d) => (
          <>
            <select className="form-select w-auto my-1 me-sm-2" value={sequence || d.sequence_id || ''} onChange={(e) => setSequence(e.target.value)} aria-label="Séquence">
              {d.sequences.map((s) => <option key={s.id} value={s.id}>Séquence {s.numero} - {s.nom}</option>)}
            </select>
            <p>Évaluez votre maîtrise de chaque compétence de 0 à 5.</p>
            <table className="table table-striped"><tbody>
	      {(d.competences ?? []).map((c) => <Ligne key={c.id + '-' + d.sequence_id} etudiantId={etudiantId} c={c} editable={editable} />)}
            </tbody></table>
            {(d.competences ?? []).length === 0 && <p>Aucune compétence associée à cette séquence.</p>}
          </>
        )}
      </Async>
    </>
  )
}
