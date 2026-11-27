import { useState } from 'react'
import { api } from '../api/client'
import { ErrorBox, PageTitle } from '../components/Status'

function telecharger(creds) {
  const lignes = ['email;mot_de_passe;nom;prenom', ...creds.map((c) => [c.email, c.mot_de_passe, c.nom, c.prenom].join(';'))]
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([lignes.join('\n')], { type: 'text/csv;charset=utf-8' }))
  a.download = 'identifiants_eleves.csv'
  a.click()
  URL.revokeObjectURL(a.href)
}

const COULEUR = { cree: 'table-success', maj: 'table-info', inchange: '', erreur: 'table-danger' }
const LIBELLE = { cree: 'Créé', maj: 'Mis à jour', inchange: 'Inchangé', erreur: 'Erreur' }

export default function ImportEleves() {
  const [fichier, setFichier] = useState(null)
  const [dateEffet, setDateEffet] = useState(new Date().toISOString().slice(0, 10))
  const [rapport, setRapport] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  const envoyer = async (apercu) => {
    setBusy(true); setError(null)
    try {
      const form = new FormData()
      form.append('file', fichier)
      form.append('date_effet', dateEffet)
      if (apercu) form.append('apercu', '1')
      setRapport(await api('admin-tools/import-eleves/', { method: 'POST', form }))
    } catch (err) { setError(err); setRapport(null) } finally { setBusy(false) }
  }

  const r = rapport?.resume
  return (
    <>
      <PageTitle subtitle="CSV séparé par des « ; » : Id;Nom;Prénom;Mail;Groupe;Classe;IdGroupe">Importer élèves et groupes</PageTitle>
      <form onSubmit={(e) => { e.preventDefault(); envoyer(true) }} className="row g-3 mb-4">
        <div className="col-12"><ErrorBox error={error} /></div>
        <div className="col-md-6">
          <label className="form-label" htmlFor="csv">Fichier CSV</label>
          <input id="csv" type="file" accept=".csv,text/csv" className="form-control" required
                 onChange={(e) => { setFichier(e.target.files[0]); setRapport(null) }} />
        </div>
        <div className="col-md-3">
          <label className="form-label" htmlFor="effet">Date d'effet des nouveaux groupes</label>
          <input id="effet" type="date" className="form-control" required value={dateEffet}
                 onChange={(e) => { setDateEffet(e.target.value); setRapport(null) }} />
        </div>
        <div className="col-md-3 d-flex align-items-end">
          <button className="btn btn-outline-secondary w-100" disabled={!fichier || busy}>{busy ? 'Analyse…' : 'Analyser (aperçu)'}</button>
        </div>
      </form>

      {rapport && (
        <>
          <div className={'alert ' + (rapport.apercu ? 'alert-info' : 'alert-success')}>
            {rapport.apercu ? <strong>Aperçu — rien n'a encore été enregistré. </strong> : <strong>Import terminé. </strong>}
            {r.crees} créé(s), {r.mis_a_jour} mis à jour, {r.inchanges} inchangé(s), {r.erreurs} erreur(s) ·
            {' '}{r.groupes_crees} groupe(s) créé(s), {r.groupes_renommes} lettre(s) modifiée(s).
          </div>
          {rapport.apercu && (
            <button className="btn btn-primary mb-3" disabled={busy || r.crees + r.mis_a_jour === 0} onClick={() => envoyer(false)}>
              Confirmer l'import{r.erreurs > 0 ? ` (sans les ${r.erreurs} ligne(s) en erreur)` : ''}
            </button>
          )}
          {!rapport.apercu && rapport.identifiants.length > 0 && (
            <div className="alert alert-warning">
              Les mots de passe des nouveaux comptes ne sont affichés <strong>qu'une seule fois</strong>.{' '}
              <button className="btn btn-sm btn-outline-dark" onClick={() => telecharger(rapport.identifiants)}>
                <i className="fas fa-download me-1" />Télécharger les identifiants (CSV)
              </button>
            </div>
          )}
          <div className="table-responsive">
            <table className="table table-sm align-middle">
              <thead><tr><th>Ligne</th><th>E-mail</th><th>Résultat</th><th>Détails</th></tr></thead>
              <tbody>
                {rapport.lignes.map((l) => (
                  <tr key={l.ligne} className={COULEUR[l.action]}>
                    <td>{l.ligne}</td><td>{l.email}</td><td>{LIBELLE[l.action]}</td><td className="small">{l.details.join(' · ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!rapport.apercu && rapport.identifiants.length > 0 && (
            <table className="table table-sm w-auto">
              <thead><tr><th>E-mail (identifiant)</th><th>Mot de passe</th></tr></thead>
              <tbody>{rapport.identifiants.map((c) => <tr key={c.email}><td>{c.email}</td><td><code>{c.mot_de_passe}</code></td></tr>)}</tbody>
            </table>
          )}
        </>
      )}
    </>
  )
}
