import { useState } from 'react'
import { post } from '../api/client'
import { ErrorBox } from './Status'

/** Bouton enseignant : génère un nouveau mot de passe pour un élève et l'affiche UNE seule fois. */
export default function ReinitialiserMdp({ etudiantId, nom }) {
  const [resultat, setResultat] = useState(null)
  const [error, setError] = useState(null)
  const [copie, setCopie] = useState(false)

  const lancer = async () => {
    if (!window.confirm(`Générer un nouveau mot de passe pour ${nom} ?\nL'ancien ne fonctionnera plus.`)) return
    setError(null); setCopie(false)
    try { setResultat(await post(`etudiants/${etudiantId}/reinitialiser-mot-de-passe/`)) } catch (err) { setError(err) }
  }
  const copier = async () => {
    try { await navigator.clipboard.writeText(resultat.mot_de_passe); setCopie(true) } catch { /* copie manuelle */ }
  }

  return (
    <div className="my-3">
      <button type="button" className="btn btn-outline-secondary btn-sm" onClick={lancer}>
        <i className="fas fa-key" /> Réinitialiser le mot de passe
      </button>
      <ErrorBox error={error} />
      {resultat && (
        <div className="alert alert-warning mt-2" role="status">
          Nouveau mot de passe de <strong>{nom}</strong> (identifiant : <code>{resultat.identifiant}</code>) :{' '}
          <code style={{ userSelect: 'all', fontSize: '1.1em' }}>{resultat.mot_de_passe}</code>{' '}
          <button type="button" className="btn btn-sm btn-outline-dark" onClick={copier}>{copie ? 'Copié' : 'Copier'}</button>
          <br /><small>Il ne sera plus affiché : communiquez-le à l'élève maintenant.</small>
        </div>
      )}
    </div>
  )
}
