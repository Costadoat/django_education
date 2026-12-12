import { useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, del, post } from '../api/client'
import { useApi } from '../api/useApi'
import { useAuth } from '../auth/AuthContext'
import { Async, ErrorBox, PageTitle } from '../components/Status'

const fichierUrl = (id) => `/api/v1/comptes-rendus/${id}/fichier/`
/** Lecteur PDF.js (avec outils d'annotation) servi depuis /pdfjs/ : même origine que l'API. */
const lecteurUrl = (id) => `/pdfjs/web/viewer.html?file=${encodeURIComponent(fichierUrl(id))}`
const date = (iso) => new Date(iso).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })
const taille = (o) => (o > 1048576 ? (o / 1048576).toFixed(1) + ' Mo' : Math.max(1, Math.round(o / 1024)) + ' Ko')

/** Regroupe une liste d'éléments par TP, dans l'ordre séquence → TP. `ilotDe` donne l'ilot d'un élément. */
function grouperParTp(elements, ilotDe = (x) => x) {
  const groupes = new Map()
  for (const e of elements) {
    const i = ilotDe(e)
    if (!groupes.has(i.tp_id)) groupes.set(i.tp_id, { id: i.tp_id, nom: i.tp_nom, cle: [i.sequence_numero, i.tp_numero], elements: [] })
    groupes.get(i.tp_id).elements.push(e)
  }
  return [...groupes.values()].sort((a, b) => a.cle[0] - b.cle[0] || a.cle[1] - b.cle[1])
}

function Statut({ cr }) {
  if (cr.note === undefined) return null
  if (cr.note === null && !cr.commentaire && !cr.annote_le) return <span className="text-muted">Pas encore corrigé</span>
  return (
    <div>
      {cr.note !== null && <span className="badge bg-primary fs-6">{cr.note} / 20</span>}
      {cr.commentaire && <div className="small mt-1" style={{ whiteSpace: 'pre-wrap' }}>{cr.commentaire}</div>}
      {cr.corrige_par && <div className="small text-muted">par {cr.corrige_par}, le {date(cr.corrige_le)}</div>}
      {cr.annote_le && <div className="small text-success">PDF annoté{cr.annote_par && <> par {cr.annote_par}</>} le {date(cr.annote_le)}</div>}
    </div>
  )
}

/** Dépôt, remplacement et suppression des comptes rendus de mon groupe (élèves). */
export function MesComptesRendus() {
  const state = useApi('comptes-rendus/mes/')
  const [tp, setTp] = useState('')
  const [ilot, setIlot] = useState('')
  const [fichier, setFichier] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  const deposer = async (e) => {
    e.preventDefault()
    setBusy(true); setError(null)
    try {
      const form = new FormData()
      form.append('ilot', ilot)
      form.append('fichier', fichier)
      await api('comptes-rendus/', { method: 'POST', form })
      setTp(''); setIlot(''); setFichier(null); e.target.reset()
      state.reload()
    } catch (err) { setError(err) } finally { setBusy(false) }
  }

  const remplacer = async (id, f) => {
    if (!f) return
    setError(null)
    try {
      const form = new FormData()
      form.append('fichier', f)
      await api(`comptes-rendus/${id}/`, { method: 'PUT', form })
      state.reload()
    } catch (err) { setError(err) }
  }

  const supprimer = async (cr) => {
    if (!window.confirm(`Supprimer le compte rendu « ${cr.ilot.nom_tp} » ?`)) return
    setError(null)
    try { await del(`comptes-rendus/${cr.id}/`); state.reload() } catch (err) { setError(err) }
  }

  return (
    <>
      <PageTitle subtitle="Un compte rendu (PDF) par groupe et par ilot">Mes comptes rendus de TP</PageTitle>
      <Async state={state}>
        {(d) => (
          <>
            {!d.groupe ? (
              <div className="alert alert-warning">Vous n'appartenez à aucun groupe pour le moment : contactez votre enseignant.</div>
            ) : (
              <>
                <p className="mb-4">
                  <strong>Groupe {d.groupe.lettre}</strong> ({d.groupe.annee}) — {d.groupe.membres.join(', ')}
                </p>
                <form onSubmit={deposer} className="card card-body mb-4">
                  <h2 className="h5">Déposer un compte rendu</h2>
                  <ErrorBox error={error} />
                  <div className="row g-2 align-items-end">
                    <div className="col-md-4">
                      <label className="form-label" htmlFor="tp">TP</label>
                      <select id="tp" className="form-select" required value={tp}
                              onChange={(e) => { setTp(e.target.value); setIlot('') }}>
                        <option value="">Choisir…</option>
                        {grouperParTp(d.ilots).map((t) => {
                          const complet = t.elements.every((i) => i.deja_depose)
                          return (
                            <option key={t.id} value={t.id} disabled={complet}>
                              {t.nom}{complet ? ' (déjà déposé)' : ''}
                            </option>
                          )
                        })}
                      </select>
                    </div>
                    <div className="col-md-3">
                      <label className="form-label" htmlFor="ilot">Ilot</label>
                      <select id="ilot" className="form-select" required value={ilot} disabled={!tp}
                              onChange={(e) => setIlot(e.target.value)}>
                        <option value="">{tp ? 'Choisir…' : "Choisissez d'abord le TP"}</option>
                        {d.ilots.filter((i) => String(i.tp_id) === tp).map((i) => (
                          <option key={i.id} value={i.id} disabled={i.deja_depose}>
                            Ilot {String(i.numero).padStart(2, '0')} — {i.systeme_nom}{i.deja_depose ? ' (déjà déposé)' : ''}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="col-md-3">
                      <label className="form-label" htmlFor="pdf">Fichier PDF (20 Mo max.)</label>
                      <input id="pdf" type="file" accept="application/pdf,.pdf" className="form-control" required
                             onChange={(e) => setFichier(e.target.files[0])} />
                    </div>
                    <div className="col-md-2"><button className="btn btn-primary w-100" disabled={busy || !ilot || !fichier}>{busy ? 'Envoi…' : 'Déposer'}</button></div>
                  </div>
                  <p className="small text-muted mt-2 mb-0">
                    Les comptes rendus déposés ne sont visibles des autres groupes qu'à partir de lundi prochain.
                  </p>
                </form>
              </>
            )}
            {!d.groupe && <ErrorBox error={error} />}
            <h2 className="h5">Comptes rendus de mon groupe</h2>
            {d.comptes_rendus.length === 0 ? <p className="text-muted">Aucun compte rendu déposé.</p> : (
              <div className="table-responsive">
                <table className="table align-middle">
                  <thead><tr><th>TP / ilot</th><th>Groupe</th><th>Dépôt</th><th>Correction</th><th /></tr></thead>
                  <tbody>
                    {d.comptes_rendus.map((cr) => (
                      <tr key={cr.id}>
                        <td><Link to={`/systeme/${cr.ilot.systeme_id}`}>{cr.ilot.nom_tp}</Link>
                          <div className="small text-muted">{cr.nom_original} · {taille(cr.taille)}</div></td>
                        <td>{cr.groupe.lettre}</td>
                        <td className="small">{date(cr.cree_le)}{cr.modifie_le !== cr.cree_le && <div className="text-muted">modifié {date(cr.modifie_le)}</div>}</td>
                        <td><Statut cr={cr} />{cr.verrouille && <span className="badge bg-secondary mt-1"><i className="fas fa-lock" /> Verrouillé</span>}</td>
                        <td className="text-end text-nowrap">
                          <a className="btn btn-sm btn-outline-secondary me-1" href={fichierUrl(cr.id)} target="_blank" rel="noreferrer">Ouvrir</a>
                          {cr.peut_modifier && (
                            <label className="btn btn-sm btn-outline-secondary me-1 mb-0">
                              Remplacer
                              <input type="file" accept="application/pdf,.pdf" hidden onChange={(e) => remplacer(cr.id, e.target.files[0])} />
                            </label>
                          )}
                          {cr.peut_supprimer && <button className="btn btn-sm btn-outline-danger" onClick={() => supprimer(cr)}>Supprimer</button>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </Async>
    </>
  )
}

/** Section de la page d'un système : comptes rendus consultables (connectés uniquement). */
export function ComptesRendusSysteme({ systemeId }) {
  const { user, isStudent } = useAuth()
  const state = useApi(user ? `systemes/${systemeId}/comptes-rendus/` : null)
  return (
    <section className="mb-4">
      <h2 className="h4">Comptes rendus de TP</h2>
      {!user ? (
        <p className="text-muted"><Link to="/accounts/login" state={{ from: { pathname: `/systeme/${systemeId}` } }}>Connectez-vous</Link> pour consulter les comptes rendus.</p>
      ) : (
        <Async state={state}>
          {(liste) => (
            <>
              {liste.length === 0 ? <p className="text-muted">Aucun compte rendu consultable pour l'instant.</p> : (
                <table className="table table-sm align-middle">
                  <tbody>
                    {liste.map((cr) => (
                      <tr key={cr.id}>
                        <td>{cr.ilot.nom_tp}</td>
                        <td>Groupe {cr.groupe.lettre} ({cr.groupe.annee}){cr.mine && <span className="badge bg-primary ms-2">Le vôtre</span>}</td>
                        <td className="text-muted small">{new Date(cr.cree_le).toLocaleDateString('fr-FR')}</td>
                        <td className="text-end"><a href={fichierUrl(cr.id)} target="_blank" rel="noreferrer"><i className="fas fa-file-pdf fa-lg" title="Ouvrir le PDF" /></a></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
              <p className="small text-muted mb-0">
                Les comptes rendus des autres groupes sont visibles à partir de la semaine suivant leur dépôt.
                {isStudent && <> <Link to="/comptes-rendus">Déposer le vôtre</Link>.</>}
              </p>
            </>
          )}
        </Async>
      )}
    </section>
  )
}

const jour = (iso) => new Date(iso + 'T00:00').toLocaleDateString('fr-FR', { weekday: 'short', day: '2-digit', month: '2-digit' })

/** Groupes n'ayant déposé aucun compte rendu, par semaine (lundi → vendredi, date limite le vendredi). */
function ComptesRendusManquants() {
  const state = useApi('comptes-rendus/manquants/')
  const [tout, setTout] = useState(false)
  // Par défaut : semaine en cours et semaine précédente (à partir du lundi d'il y a une semaine)
  const lundiPrecedent = new Date()
  lundiPrecedent.setDate(lundiPrecedent.getDate() - ((lundiPrecedent.getDay() + 6) % 7) - 7)
  const limite = lundiPrecedent.toLocaleDateString('sv-SE') // AAAA-MM-JJ, heure locale
  return (
    <Async state={state}>
      {(liste) => {
        if (liste.length === 0) return null
        const recentes = liste.filter((s) => s.debut >= limite)
        const anciennes = liste.length - recentes.length
        return (
          <div className="card card-body mb-4">
            <h2 className="h6 mb-2">Dépôt des comptes rendus</h2>
            <ul className="list-unstyled mb-0">
              {(tout ? liste : recentes).map((s) => (
                <li key={`${s.annee}-${s.debut}`} className="mb-1">
                  <strong>Semaine du {jour(s.debut)} au {jour(s.fin)}</strong>
                  {s.en_cours && <span className="badge bg-info text-dark ms-1">en cours</span>} :{' '}
                  {s.groupes.length === 0 ? (
                    <span className="text-success"><i className="fas fa-check me-1" />Tous les groupes ont déposé un compte rendu.</span>
                  ) : (
                    <>
                      <span className="text-muted small me-1">pas de CR :</span>
                      {s.groupes.map((g) => (
                        <span key={g.id} className="badge bg-warning text-dark me-1" title={g.membres.join(', ')}>
                          Groupe {g.lettre}
                        </span>
                      ))}
                    </>
                  )}
                </li>
              ))}
            </ul>
            {anciennes > 0 && (
              <button type="button" className="btn btn-link btn-sm px-0 align-self-start" onClick={() => setTout(!tout)}>
                {tout ? 'Réduire' : `Voir les semaines plus anciennes (${anciennes})`}
              </button>
            )}
          </div>
        )
      }}
    </Async>
  )
}

/** File de correction (enseignants). */
const cleGroupe = (g) => `${g.lettre}|${g.annee}`

export function CorrectionsListe() {
  const [filtre, setFiltre] = useState('0')
  const [groupe, setGroupe] = useState('')
  const [systeme, setSysteme] = useState('')
  const state = useApi('comptes-rendus/', { corrige: filtre })
  return (
    <>
      <PageTitle>Correction des comptes rendus</PageTitle>
      <ComptesRendusManquants />
      <div className="btn-group mb-3" role="group" aria-label="Filtre">
        {[['0', 'À corriger'], ['1', 'Corrigés'], ['', 'Tous']].map(([v, l]) => (
          <button key={v} className={'btn btn-sm ' + (filtre === v ? 'btn-primary' : 'btn-outline-secondary')} onClick={() => setFiltre(v)}>{l}</button>
        ))}
      </div>
      <Async state={state}>
        {(tous) => {
          // Options des menus construites à partir des CR chargés
          const groupes = [...new Map(tous.map((cr) => [cleGroupe(cr.groupe), cr.groupe])).entries()]
            .sort(([, a], [, b]) => String(b.annee).localeCompare(String(a.annee)) || a.lettre.localeCompare(b.lettre, 'fr'))
          const systemes = [...new Map(tous.map((cr) => [String(cr.ilot.systeme_id), cr.ilot.systeme_nom])).entries()]
            .sort(([, a], [, b]) => a.localeCompare(b, 'fr'))
          const liste = tous.filter((cr) =>
            (!groupe || cleGroupe(cr.groupe) === groupe) && (!systeme || String(cr.ilot.systeme_id) === systeme))
          return (
            <>
              <div className="row g-2 mb-3 align-items-end">
                <div className="col-sm-4 col-md-3">
                  <label className="form-label small mb-1" htmlFor="filtre-groupe">Groupe</label>
                  <select id="filtre-groupe" className="form-select form-select-sm" value={groupe} onChange={(e) => setGroupe(e.target.value)}>
                    <option value="">Tous les groupes</option>
                    {groupes.map(([cle, g]) => <option key={cle} value={cle}>Groupe {g.lettre} ({g.annee})</option>)}
                  </select>
                </div>
                <div className="col-sm-5 col-md-4">
                  <label className="form-label small mb-1" htmlFor="filtre-systeme">Système</label>
                  <select id="filtre-systeme" className="form-select form-select-sm" value={systeme} onChange={(e) => setSysteme(e.target.value)}>
                    <option value="">Tous les systèmes</option>
                    {systemes.map(([id, nom]) => <option key={id} value={id}>{nom}</option>)}
                  </select>
                </div>
                {(groupe || systeme) && (
                  <div className="col-auto">
                    <button type="button" className="btn btn-sm btn-link" onClick={() => { setGroupe(''); setSysteme('') }}>Réinitialiser</button>
                  </div>
                )}
              </div>
              {liste.length === 0 ? <p className="text-muted">Aucun compte rendu.</p> : (
          grouperParTp(liste, (cr) => cr.ilot).map((t) => {
            const aCorriger = t.elements.filter((cr) => cr.note === null && !cr.commentaire).length
            const tries = [...t.elements].sort((a, b) =>
              a.ilot.numero - b.ilot.numero || a.groupe.lettre.localeCompare(b.groupe.lettre, 'fr'))
            return (
              <section key={t.id} className="mb-4">
                <h2 className="h5 d-flex align-items-center gap-2">
                  {t.nom}
                  <span className="badge bg-secondary">{t.elements.length} CR</span>
                  {aCorriger > 0 && <span className="badge bg-warning text-dark">{aCorriger} à corriger</span>}
                </h2>
                <table className="table table-hover table-sm align-middle">
                  <thead><tr><th>Groupe</th><th>Ilot</th><th>Déposé</th><th>Note</th><th>Corrigé par</th></tr></thead>
                  <tbody>
                    {tries.map((cr) => (
                      <tr key={cr.id}>
                        <td><Link to={`/corrections/${cr.id}`}>{cr.groupe.lettre} ({cr.groupe.annee})</Link>
                          <div className="small text-muted">{cr.groupe.membres.join(', ')}</div></td>
                        <td>Ilot {String(cr.ilot.numero).padStart(2, '0')} — {cr.ilot.systeme_nom}</td>
                        <td className="small">{date(cr.cree_le)}</td>
                        <td>{cr.note ?? '—'}</td>
                        <td className="small">{cr.corrige_par || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </section>
            )
          })
              )}
            </>
          )
        }}
      </Async>
    </>
  )
}

/** PDF à gauche, note /20 et commentaire à droite. */
export function CorrectionDetail() {
  const { id } = useParams()
  const state = useApi(`comptes-rendus/${id}/`)
  return (
    <Async state={state}>
      {(cr) => <Correcteur key={cr.id} initial={cr} />}
    </Async>
  )
}

function Correcteur({ initial }) {
  const [cr, setCr] = useState(initial)
  const [note, setNote] = useState(initial.note ?? '')
  const [commentaire, setCommentaire] = useState(initial.commentaire || '')
  const [notifier, setNotifier] = useState(true)
  const [message, setMessage] = useState(null)
  const [error, setError] = useState(null)
  const frameRef = useRef(null)
  const [envoiPdf, setEnvoiPdf] = useState(false)

  const enregistrerAnnotations = async () => {
    const app = frameRef.current?.contentWindow?.PDFViewerApplication
    if (!app?.pdfDocument) { setError(new Error("Le PDF n'est pas encore chargé.")); return }
    setEnvoiPdf(true); setError(null); setMessage(null)
    try {
      // Termine l'annotation en cours (équivalent de « Échap ») pour qu'elle soit bien incluse
      app.eventBus.dispatch('switchannotationeditormode', { source: null, mode: 0 })
      await new Promise((r) => setTimeout(r, 300))
      if (app.pdfDocument.annotationStorage.size === 0) {
        throw new Error("Aucune annotation détectée : ajoutez-en une avec les outils en haut à droite du PDF, puis réessayez.")
      }
      const octets = await app.pdfDocument.saveDocument() // PDF d'origine + annotations
      const form = new FormData()
      form.append('fichier', new Blob([octets], { type: 'application/pdf' }), cr.nom_original || `cr-${cr.id}.pdf`)
      setCr(await api(`comptes-rendus/${cr.id}/annotations/`, { method: 'PUT', form }))
      setMessage('Annotations enregistrées dans le PDF.')
    } catch (err) { setError(err) } finally { setEnvoiPdf(false) }
  }

  const enregistrer = async (e) => {
    e.preventDefault()
    setError(null); setMessage(null)
    try {
      const corps = { note: note === '' ? null : Number(String(note).replace(',', '.')), commentaire, notifier }
      const r = await api(`comptes-rendus/${cr.id}/correction/`, { method: 'PATCH', body: corps })
      setCr(r)
      setMessage(r.mails_envoyes > 0 ? `Enregistré — ${r.mails_envoyes} e-mail(s) envoyé(s).` : 'Enregistré.')
    } catch (err) { setError(err) }
  }

  const verrou = async (verrouille) => {
    setError(null)
    try { setCr(await post(`comptes-rendus/${cr.id}/verrou/`, { verrouille })) } catch (err) { setError(err) }
  }

  return (
    <>
      <PageTitle subtitle={`Groupe ${cr.groupe.lettre} (${cr.groupe.annee}) — ${cr.groupe.membres.join(', ')}`}>{cr.ilot.nom_tp}</PageTitle>
      <div className="row g-4">
        <div className="col-lg-8">
          <iframe ref={frameRef} className="sysml-frame" title="Compte rendu" src={lecteurUrl(cr.id)} />
          <div className="d-flex justify-content-between align-items-center mt-2">
            <a href={fichierUrl(cr.id)} target="_blank" rel="noreferrer" className="small">Ouvrir dans un nouvel onglet</a>
            <button type="button" className="btn btn-sm btn-success" disabled={envoiPdf} onClick={enregistrerAnnotations}>
              {envoiPdf ? 'Envoi…' : 'Enregistrer les annotations'}
            </button>
          </div>
          {cr.annote_le && <p className="small text-muted mt-1 mb-0">Dernière annotation{cr.annote_par && <> par {cr.annote_par}</>} le {date(cr.annote_le)}.</p>}
        </div>
        <div className="col-lg-4">
          <p className="small text-muted">
            Déposé le {date(cr.cree_le)}{cr.depose_par && <> par {cr.depose_par}</>}<br />
            Fichier modifié le {date(cr.modifie_le)} · {taille(cr.taille)}
          </p>
          <form onSubmit={enregistrer}>
            <ErrorBox error={error} />
            {message && <div className="alert alert-success py-2">{message}</div>}
            <label className="form-label" htmlFor="note">Note (sur 20)</label>
            <input id="note" type="number" min="0" max="20" step="0.25" className="form-control mb-3" value={note}
                   onChange={(e) => setNote(e.target.value)} />
            <label className="form-label" htmlFor="commentaire">Commentaire</label>
            <textarea id="commentaire" className="form-control mb-3" rows="8" maxLength="5000" value={commentaire}
                      onChange={(e) => setCommentaire(e.target.value)} />
            <div className="form-check mb-3">
              <input id="notifier" type="checkbox" className="form-check-input" checked={notifier} onChange={(e) => setNotifier(e.target.checked)} />
              <label htmlFor="notifier" className="form-check-label">Prévenir le groupe par e-mail</label>
            </div>
            <button className="btn btn-primary w-100">Enregistrer</button>
          </form>
          {cr.corrige_par && <p className="small text-muted mt-3 mb-0">Dernière modification de la correction par <strong>{cr.corrige_par}</strong>, le {date(cr.corrige_le)}.</p>}
          <hr />
          <div className="d-flex justify-content-between align-items-center">
            <span>{cr.verrouille ? <><i className="fas fa-lock" /> Verrouillé</> : <><i className="fas fa-unlock" /> Modifiable par le groupe</>}</span>
            <button className="btn btn-sm btn-outline-secondary" onClick={() => verrou(!cr.verrouille)}>{cr.verrouille ? 'Déverrouiller' : 'Verrouiller'}</button>
          </div>
          <Link to="/corrections" className="btn btn-link px-0 mt-3">← File de correction</Link>
        </div>
      </div>
    </>
  )
}
