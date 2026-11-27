import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { get, post } from '../api/client'
import { useApi } from '../api/useApi'
import { useAuth } from '../auth/AuthContext'
import { Async, ErrorBox, Loading, PageTitle } from '../components/Status'
import { Tex } from '../components/Html'
import { Retour } from '../components/Ui'

const oui = (b) => (b ? 'Oui' : 'Non')

export function QuizListe() {
  const state = useApi('quiz/')
  return (
    <>
      <PageTitle>Quiz</PageTitle>
      <h2>Liste des quiz</h2>
      <Async state={state}>
        {(quiz) => quiz.length === 0 ? <p>Il n'y a aucun quiz disponible.</p> : (
          <table className="table table-bordered table-striped">
            <thead><tr><th>Titre</th><th>Catégorie</th><th>Examen</th><th>Tentative unique</th><th /></tr></thead>
            <tbody>
              {quiz.map((q) => (
                <tr key={q.id}>
                  <td>{q.title}</td><td>{q.category}</td><td>{oui(q.exam_paper)}</td><td>{oui(q.single_attempt)}</td>
                  <td><Link to={`/q/${q.url}`}>Voir le détail</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Async>
    </>
  )
}

const FondCorrection = ({ children }) => <div className="well" style={{ backgroundColor: '#fcf8e3', padding: '.75rem 1rem' }}>{children}</div>

function Correction({ c }) {
  return (
    <>
      <div className={'alert ' + (c.is_correct ? 'alert-success' : 'alert-warning')}>
        <p><small>Votre réponse était </small> <strong>{c.is_correct ? 'correcte' : 'incorrecte'}</strong></p>
      </div>
      <ul className="list-unstyled">
        {c.answers.map((a) => (
          <li key={a.id}>
            <i className={'me-2 fas ' + (a.correct ? 'fa-check text-success' : 'fa-times text-muted')} />
            <Tex as="span" text={a.content} />
            {String(a.id) === c.your_answer && <em> (votre réponse)</em>}
          </li>
        ))}
      </ul>
      {c.explanation && (<><p><strong>Explication :</strong></p><FondCorrection><Tex text={c.explanation} /></FondCorrection></>)}
      <hr />
    </>
  )
}

function Resultat({ etat }) {
  const r = etat.result
  return (
    <div>
      <h2>Résultats</h2>
      <p><small>Quiz : </small><strong>{etat.quiz.title}</strong></p>
      <p className="lead">Vous avez répondu correctement à {r.score} questions sur {r.max_score}, ce qui donne {r.percent} % de réussite.</p>
      {r.message && <><hr /><p className="lead">{r.message}</p><hr /></>}
      {r.questions?.map((q) => (
        <div key={q.id}>
          <p className="lead"><Tex as="span" text={q.content} /></p>
          <Correction c={{ ...q, your_answer: q.your_answer ?? '' }} />
        </div>
      ))}
    </div>
  )
}

/** Détail d'un quiz puis passage question par question (le serveur garde l'état). */
export function QuizPasser() {
  const { url } = useParams()
  const { user } = useAuth()
  const [meta, setMeta] = useState(null)
  const [etat, setEtat] = useState(null)
  const [choix, setChoix] = useState('')
  const [precedent, setPrecedent] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => { get(`quiz/${url}/`).then(setMeta).catch(setError) }, [url])

  const demarrer = async () => {
    setError(null); setPrecedent(null); setBusy(true)
    try { setEtat(await post(`quiz/${url}/sitting/`)); setChoix('') } catch (e) { setError(e) } finally { setBusy(false) }
  }
  const repondre = async (e) => {
    e.preventDefault()
    if (busy || !choix) return
    setBusy(true); setError(null)
    try {
      const suivant = await post(`quiz/${url}/answer/`, { question_id: etat.question.id, answer: choix })
      setPrecedent(suivant.previous); setEtat(suivant); setChoix('')
    } catch (err) {
      setError(err)
      if (err.status === 409) demarrer()
    } finally { setBusy(false) }
  }

  if (error && !meta) return <><PageTitle>Quiz</PageTitle><ErrorBox error={error} /></>
  if (!meta) return <Loading />
  const q = etat?.question
  return (
    <>
      <PageTitle>{etat ? 'Quiz' : meta.title}</PageTitle>
      <ErrorBox error={error} />
      {!etat && (
        <>
          <h3>{meta.title.toUpperCase()}</h3>
          <h4>Catégorie : {meta.category}</h4>
          <p>{meta.description}</p>
          <p>{meta.questions_count} question(s){meta.pass_mark ? ` · seuil de réussite ${meta.pass_mark} %` : ''}.</p>
          {meta.single_attempt && !user && <p>Ce quiz exige une connexion (tentative unique).</p>}
          <button type="button" className="btn btn-link p-0" onClick={demarrer} disabled={busy}>Commencer le quiz</button>
          <br /><br />
          <Retour to="/q">Tous les quiz</Retour>
        </>
      )}
      {etat?.status === 'in_progress' && q && (
        <>
          {precedent && <Correction c={precedent} />}
          <div style={{ float: 'right' }}>Question {etat.progress.answered + 1} sur {etat.progress.total}</div>
          <p><small className="text-muted">Catégorie de la question :</small> <strong>{q.category}</strong></p>
          <p className="lead"><Tex as="span" text={q.content} /></p>
          {q.figure && <img src={q.figure} alt="" className="img-fluid d-block mx-auto mb-3" />}
          <form onSubmit={repondre}>
            {q.type === 'essay' ? (
              <textarea rows="5" style={{ width: '100%' }} value={choix} onChange={(e) => setChoix(e.target.value)} required />
            ) : (
              <ul className="list-group">
                {q.answers.map((a) => (
                  <li className="list-group-item" key={a.id}>
                    <label style={{ marginBottom: 0 }}>
                      <input type="radio" name="reponse" value={a.id} checked={choix === a.id} onChange={() => setChoix(a.id)} required /> <Tex as="span" text={a.content} />
                    </label>
                  </li>
                ))}
              </ul>
            )}
            <input type="submit" value="Vérifier" className="btn btn-large d-block w-100 btn-warning" />
          </form>
        </>
      )}
      {etat?.status === 'complete' && (
        <>
          {precedent && <Correction c={precedent} />}
          <Resultat etat={etat} />
          <br />
          <button type="button" className="btn btn-primary" onClick={demarrer}>Recommencer</button>{' '}
          <Link to="/q" className="btn btn-primary">Tous les quiz</Link>
        </>
      )}
    </>
  )
}

const FOND = { success: '#3dd614', warning: '#ff5733', danger: '#f01547' }

/** Matrice de scores : une ligne par élève (enseignant) ou la seule ligne de l'utilisateur. */
export function QuizResultats() {
  const { isTeacher } = useAuth()
  const state = useApi(isTeacher ? 'quiz/results/' : 'quiz/results/me/')
  return (
    <>
      <PageTitle>Résultats aux quiz de cours</PageTitle>
      <Async state={state}>
        {(d) => (
          <div className="table-responsive">
            <table className="table table-bordered table-striped table-sm">
              <thead><tr><th>NOM</th><th>Prénom</th>{d.categories.map((c) => <th key={c}>{c}</th>)}</tr></thead>
              <tbody>
                {d.eleves.map((e) => (
                  <tr key={e.id}>
                    <td>{e.nom}</td><td>{e.prenom}</td>
                    {e.scores.map((s, i) => (
                      <td key={i} style={{ textAlign: 'center', backgroundColor: s ? FOND[s.niveau] : '#FFFFFF' }}>{s ? `${s.score}/${s.possible}` : '-/-'}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Async>
    </>
  )
}

export function MarkingListe() {
  const [filtre, setFiltre] = useState('')
  const state = useApi('quiz/marking/', { user_filter: filtre })
  return (
    <>
      <PageTitle>Correction des quizzes</PageTitle>
      <input type="text" placeholder="Filtrer par élève…" value={filtre} onChange={(e) => setFiltre(e.target.value)} />
      <br /><br />
      <Async state={state}>
        {(l) => (
          <table className="table table-bordered table-striped"><tbody>
            {l.map((s) => (
              <tr key={s.id}>
                <td><Link to={`/q/marking/${s.id}`}>{s.quiz.title}</Link></td>
                <td>{s.user.nom} {s.user.prenom}</td>
                <td>{s.score}/{s.max_score} ({s.percent} %)</td>
                <td>{new Date(s.end).toLocaleString('fr-FR')}</td>
              </tr>
            ))}
          </tbody></table>
        )}
      </Async>
    </>
  )
}

export function MarkingDetail() {
  const { id } = useParams()
  const state = useApi(`quiz/marking/${id}/`)
  const [maj, setMaj] = useState(null)
  const [error, setError] = useState(null)
  const bascule = async (qid) => {
    try { setMaj(await post(`quiz/marking/${id}/`, { question_id: qid })) } catch (e) { setError(e) }
  }
  return (
    <Async state={state}>
      {(initial) => {
        const d = maj || initial
        return (
          <>
            <PageTitle>{d.quiz.title}</PageTitle>
            <Retour to="/q/marking" />
            <p>{d.user.prenom} {d.user.nom} · {d.score}/{d.max_score}</p>
            <ErrorBox error={error} />
            {d.questions.map((q) => (
              <div className={'card mb-2 ' + (q.is_correct ? 'border-success' : 'border-danger')} key={q.id}>
                <div className="card-body">
                  <Tex text={q.content} />
                  <p className="mb-2 mt-2"><strong>Réponse :</strong> {q.your_answer || '—'}</p>
                  <button className="btn btn-primary btn-sm" onClick={() => bascule(q.id)}>Marquer comme {q.is_correct ? 'incorrecte' : 'correcte'}</button>
                </div>
              </div>
            ))}
          </>
        )
      }}
    </Async>
  )
}
