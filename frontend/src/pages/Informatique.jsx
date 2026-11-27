import { Link } from 'react-router-dom'
import { useApi } from '../api/useApi'
import { Async, PageTitle } from '../components/Status'
import { CellLien, Git, H2, Pdf, Prive, Python } from '../components/Ui'
import { asset } from '../lib/assets'

const Table = ({ id, items }) => (
  <table id={id} className="table ressources"><tbody>
    {items.map((r) => (
      <tr key={r.id}>
        <td className="ten">{r.str_numero}</td><td className="seventy">{r.nom}</td>
        <Pdf href={r.url_pdf} /><Prive href={r.url_prive} /><Git href={r.url_git} /><Python href={r.url_python} />
        {r.basthon && <td className="five"><a href={r.basthon}><img src={asset('img/basthon.svg')} alt="Basthon" height="20" /></a></td>}
      </tr>
    ))}
  </tbody></table>
)

export default function Informatique() {
  const state = useApi('informatique/')
  return (
    <>
      <PageTitle>Informatique</PageTitle>
      <Async state={state}>
        {(d) => (
          <>
            <br />
            <div className="row">
              {d.cours.length > 0 && (<><H2>Cours</H2><br /><Table id="cours" items={d.cours} /></>)}
              {d.quizzes.length > 0 && (
                <>
                  <H2>Quizzes</H2><br />
                  <table id="quizzes" className="table ressources"><tbody>
                    {d.quizzes.map((q) => (
                      <tr key={q.id}>
                        <td className="ten"><span style={{ textTransform: 'uppercase' }}>{q.url}</span></td>
                        <td className="seventyfive">{q.title}</td>
                        <CellLien className="fifteen" to={`/q/${q.url}`} icon="fas fa-check-square" />
                      </tr>
                    ))}
                  </tbody></table>
                </>
              )}
              {d.tds.length > 0 && (<><H2>Travaux Dirigés</H2><Table id="td" items={d.tds} /></>)}
              {d.tps.length > 0 && (<><H2>Travaux Pratiques</H2><Table id="tp" items={d.tps} /></>)}
            </div>
            <p className="d-none"><Link to="/">.</Link></p>
          </>
        )}
      </Async>
    </>
  )
}
