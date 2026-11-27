import { Link } from 'react-router-dom'
import { useApi } from '../api/useApi'
import { Async, PageTitle } from '../components/Status'

export default function Sequences() {
  const state = useApi('sequences/')
  return (
    <>
      <PageTitle>Sciences de l'Ingénieur</PageTitle>
      <Async state={state}>
        {(sequences) => (
          <div className="row">
            <table id="sequences" className="table table-striped sequences">
              <tbody>
                {sequences.map((s) => (
                  <tr key={s.id}>
                    <td className="five">{s.str_numero}</td>
                    <td className="ninety"><Link to={`/si/${s.numero}`}>{s.nom}</Link></td>
                    <td className="five"><Link to={`/si/${s.numero}`}><i className="fas fa-angle-right" /></Link></td>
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
