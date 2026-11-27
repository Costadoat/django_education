import { Fragment } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useApi } from '../api/useApi'
import { useAuth } from '../auth/AuthContext'
import { Async, PageTitle } from '../components/Status'
import { CourbeNotes } from '../components/Charts'
import { Carte, Git, Pdf, Prive, Retour } from '../components/Ui'
import { asset } from '../lib/assets'

export function Familles() {
  const state = useApi('familles-competences/')
  return (
    <>
      <PageTitle>Compétences</PageTitle>
      <Async state={state}>
        {(familles) => (
          <div className="row">
            {familles.map((f) => (
              <div className="col-lg-4 col-sm-6 portfolio-item" key={f.id}>
                <div className="card h-100">
                  <Link to={`/competences/${f.id}`}><img className="card-img-top" src={asset(`img/${f.image}.webp`)} alt="" /></Link>
                  <div className="card-body">
                    <h4 className="card-title"><Link to={`/competences/${f.id}`}>{f.nom}</Link></h4>
                    <p className="card-text">{f.description}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </Async>
    </>
  )
}

export function Famille() {
  const { familleId } = useParams()
  const state = useApi(`familles-competences/${familleId}/`)
  return (
    <Async state={state}>
      {(f) => (
        <>
          <PageTitle>{f.nom}</PageTitle>
          <Carte><p> Description: {f.description} </p></Carte>
          <br />
          <Retour to="/competences" />
          <br />
          <table id="sequences" className="table table-striped"><tbody>
            {(f.competences ?? []).map((c) => (
              <tr key={c.id}>
                <td />
                <td><Link to={`/competence/${f.id}/${c.id}`}>{c.reference} - {c.nom}</Link></td>
                <td><Link to={`/competence/${f.id}/${c.id}`}><i className="fas fa-angle-right" /></Link></td>
              </tr>
            ))}
          </tbody></table>
        </>
      )}
    </Async>
  )
}

const Lignes = ({ items }) => items.map((r) => (
  <tr key={r.id}>
    <td>{r.type === 'td' || r.type === 'tp' ? `S${String(r.sequence_numero).padStart(2, '0')}-${r.code}${r.str_numero}` : r.str_numero}</td><td>{r.nom}</td>
    <Pdf href={r.url_pdf} /><Prive href={r.url_prive} archive /><Git href={r.url_git} />
  </tr>
))

export function Competence() {
  const { id } = useParams()
  const { isStudent } = useAuth()
  const state = useApi(`competences/${id}/`)
  return (
    <Async state={state}>
      {(c) => (
        <>
          <PageTitle>{c.famille.nom}</PageTitle>
          <Retour to={`/competences/${c.famille.id}`} />
          <br />
          <Carte><h2>{c.reference} - {c.nom}</h2><br /><p>{c.description}</p></Carte>
          <br />
          {isStudent && c.mes_notes?.length > 0 && (
            <>
              <p>Historique des notes pour la compétence {c.reference}</p>
              <CourbeNotes points={c.mes_notes} />
            </>
          )}
          <div className="row">
            {c.cours.length > 0 && <h3 className="my-4"> Cours </h3>}
            <table id="cours" className="table"><tbody><Lignes items={c.cours} /></tbody></table>
            {c.tds.length > 0 && <h3 className="my-4"> Travaux Dirigés </h3>}
            <table id="td" className="table"><tbody><Lignes items={c.tds} /></tbody></table>
            {c.tps.length > 0 && <h3 className="my-4"> Travaux Pratiques </h3>}
            <table id="tp" className="table"><tbody>
              {c.tps.map((t) => (
                <Fragment key={t.id}>
                  <tr><td>{t.code}{t.str_numero}</td><td>{t.nom}</td></tr>
                  {t.ilots.map((il) => (
                    <tr key={'i' + il.id}>
                      <td /><td><small>{il.nom}</small></td>
                      <Pdf href={il.url_pdf} /><Prive href={il.url_prive} archive /><Git href={il.url_git} />
                    </tr>
                  ))}
                </Fragment>
              ))}
            </tbody></table>
            {c.kholes.length > 0 && <h3 className="my-4"> Kholes </h3>}
            <table id="khole" className="table"><tbody><Lignes items={c.kholes} /></tbody></table>
            {c.ds.length > 0 && <h3 className="my-4"> DS </h3>}
            <table id="ds" className="table">
              <tbody>
                <tr><th>Date</th><th>Système support</th><th>Questions</th><th colSpan="3">Ressources</th></tr>
                {c.ds.map(({ ds, questions }) => (
                  <tr key={ds.id}>
                    <td>{new Date(ds.date).toLocaleDateString('fr-FR')}</td><td>{ds.support}</td><td> {questions.join(', ')}</td>
                    <Pdf href={ds.url_pdf} /><Prive href={ds.url_prive} archive /><Git href={ds.url_git} />
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Async>
  )
}
