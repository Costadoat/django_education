import { Fragment } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Async, PageTitle } from '../components/Status'
import { CellLien, CellVide, Git, H2, Pdf, Prive, Retour, Carte } from '../components/Ui'
import { useSequenceByNumero } from '../lib/useSequence'

const Fiche = ({ r }) => (r.fiche_id ? <CellLien to={`/fiches/${r.fiche_id}`} icon="far fa-file-alt" /> : <CellVide />)
const Video = ({ r }) => (r.has_videos ? <CellLien to={`/ressource/${r.id}/videos`} icon="fas fa-film" /> : <CellVide />)

/** Page d'une séquence : même structure que l'ancien gabarit sequence.html. */
export default function Sequence() {
  const { numero } = useParams()
  const state = useSequenceByNumero(numero)
  return (
    <Async state={state}>
      {(s) => (
        <>
          <PageTitle>{`Séquence ${s.str_numero} - ${s.nom}`}</PageTitle>
          <Retour to="/si" />
          <br />
          <Carte><p><b> Objectif: </b><br />{s.description}</p></Carte>

          {s.videos_count > 0 && (
            <div className="body">
              <H2>Vidéos</H2>
              <br />
              <p>Pour afficher les vidéos disponibles pour cette séquence, <Link to={`/si/${s.numero}/videos`}>cliquer ici <i className="fas fa-film" /></Link>.</p>
            </div>
          )}

          <div className="row">
            {s.cours.length > 0 && (
              <>
                <H2>Cours</H2><br />
                <table id="cours" className="table ressources"><tbody>
                  {s.cours.map((c) => (
                    <tr key={c.id}>
                      <td className="ten">{c.str_numero}</td><td className="sixtyfive">{c.nom}</td>
                      <Video r={c} /><Fiche r={c} />
                      <Pdf href={c.url_pdf} /><Prive href={c.url_prive} /><Git href={c.url_git} />
                    </tr>
                  ))}
                </tbody></table>
              </>
            )}

            {s.videos_youtube.length > 0 && (
              <>
                <H2>Vidéos</H2><br />
                <table id="youtube" className="table ressources"><tbody>
                  {s.videos_youtube.map((v) => (
                    <tr key={v.id}>
                      <td className="ten">{v.numero}</td><td className="sixtyfive">{v.nom}</td>
                      <td className="five"><a href={v.url}><i className="fas fa-film" /></a></td>
                    </tr>
                  ))}
                </tbody></table>
              </>
            )}

            {s.applications.length > 0 && (
              <>
                <H2>Applications</H2><br />
                <table id="applications" className="table ressources"><tbody>
                  {s.applications.map((a) => (
                    <tr key={a.id}>
                      <td className="ten">{a.str_numero}</td><td className="seventyfive">{a.nom}</td>
                      <CellLien className="fifteen" to={`/si/${s.numero}/app/${a.numero}`} icon="fas fa-drafting-compass" />
                    </tr>
                  ))}
                </tbody></table>
              </>
            )}

            {s.quizzes.length > 0 && (
              <>
                <H2>Quizzes</H2><br />
                <table id="quizzes" className="table ressources"><tbody>
                  {s.quizzes.map((q) => (
                    <tr key={q.id}>
                      <td className="ten"><span style={{ textTransform: 'uppercase' }}>{q.url}</span></td>
                      <td className="seventyfive">{q.title}</td>
                      <CellLien className="fifteen" to={`/q/${q.url}`} icon="fas fa-check-square" />
                    </tr>
                  ))}
                </tbody></table>
              </>
            )}

            {s.tds.length > 0 && (
              <>
                <H2>Travaux Dirigés</H2>
                <table id="td" className="table ressources"><tbody>
                  {s.tds.map((t) => (
                    <tr key={t.id}>
                      <td className="ten">{t.str_numero}</td><td className="seventy">{t.nom}</td>
                      <Fiche r={t} /><Pdf href={t.url_pdf} /><Prive href={t.url_prive} /><Git href={t.url_git} />
                    </tr>
                  ))}
                </tbody></table>
              </>
            )}

            {s.tps.length > 0 && (
              <>
                <H2>Travaux Pratiques</H2>
                <table id="tp" className="table ressources"><tbody>
                  {s.tps.map((t) => (
                    <Fragment key={t.id}>
                      <tr>
                        <td className="ten">{t.str_numero}</td><td className="seventyfive" colSpan="2">{t.nom}</td>
                        <CellVide /><CellVide /><CellVide />
                      </tr>
                      {t.ilots.map((il) => (
                        <tr key={'i' + il.id}>
                          <td className="five" /><td className="five">{il.numero}</td>
                          <td className="seventyfive"><Link to={`/systeme/${il.systeme}`}><small>{il.systeme_nom}</small></Link></td>
                          <Pdf href={il.url_pdf} /><Prive href={il.url_prive} /><Git href={il.url_git} />
                        </tr>
                      ))}
                    </Fragment>
                  ))}
                </tbody></table>
              </>
            )}

            {s.kholes.length > 0 && (
              <>
                <H2>Kholes</H2>
                <table id="khole" className="table ressources"><tbody>
                  {s.kholes.map((k) => (
                    <tr key={k.id}>
                      <td className="ten">{k.str_numero}</td><td className="seventyfive">{k.nom}</td>
                      <Pdf href={k.url_pdf} /><Prive href={k.url_prive} /><Git href={k.url_git} />
                    </tr>
                  ))}
                </tbody></table>
              </>
            )}
          </div>
        </>
      )}
    </Async>
  )
}
