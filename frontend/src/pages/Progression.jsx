import { Link } from 'react-router-dom'
import { useApi } from '../api/useApi'
import { Async, PageTitle } from '../components/Status'

const FOND = { past: '#cccdcd', current: '#03a5f6', future: undefined }
const dateLongue = (iso) => new Date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })

const Seances = ({ items }) => items.map((it) => (
  <span key={it.id}>
    {it.type === 'tp' || !it.url_pdf ? <Link to={`/si/${it.sequence_numero}`}>{it.label}</Link> : <a href={it.url_pdf}>{it.label}</a>}{' '}
  </span>
))

export default function Progression() {
  const state = useApi('progression/')
  return (
    <>
      <PageTitle>Progression en Sciences de l'Ingénieur</PageTitle>
      <Async state={state}>
        {(p) => !p.configuration_complete ? (
          <p>La date de rentrée n'est pas encore renseignée.</p>
        ) : (
          <div className="row">
            <table id="sequences" className="table table-striped responsive sequences table-progression"><tbody>
              <tr>
                <th style={{ width: '2%', textAlign: 'center' }}>#</th>
                <th style={{ width: '17%', textAlign: 'center' }}>Date</th>
                <th style={{ width: '27%', textAlign: 'center' }}>Cours</th>
                <th style={{ width: '27%', textAlign: 'center' }}>TD</th>
                <th style={{ width: '27%', textAlign: 'center' }}>TP</th>
              </tr>
              {p.semaines.map((s) => (
                <tr key={s.index}>
                  <td style={{ width: '2%', textAlign: 'center', backgroundColor: FOND[s.statut] }}>{s.index}</td>
                  <td style={{ width: '17%', textAlign: 'center' }}>{dateLongue(s.date)}</td>
                  {s.vacances ? <td colSpan="3" style={{ textAlign: 'center' }}>Vacances scolaires</td>
                    : s.concours_blanc ? <td colSpan="3" style={{ textAlign: 'center' }}>Concours blanc</td>
                    : (<>
                      <td style={{ width: '27%' }}><Seances items={s.cours} /></td>
                      <td style={{ width: '27%' }}><Seances items={s.tds} /></td>
                      <td style={{ width: '27%' }}><Seances items={s.tps} /></td>
                    </>)}
                </tr>
              ))}
            </tbody></table>
          </div>
        )}
      </Async>
    </>
  )
}
