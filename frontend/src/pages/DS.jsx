import { Fragment } from 'react'
import { useApi } from '../api/useApi'
import { Async, PageTitle } from '../components/Status'
import { Git, Pdf, Prive } from '../components/Ui'

const dateLongue = (iso) => new Date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })

export default function DS() {
  const state = useApi('ds/')
  return (
    <>
      <PageTitle>Annales des DS</PageTitle>
      <Async state={state}>
        {(liste) => {
          const parAnnee = {}
          liste.forEach((d) => (parAnnee[d.annee] = [...(parAnnee[d.annee] || []), d]))
          return (
            <div className="table-container">
              <div className="table-cell-container center">
                <table className="table"><tbody>
                  {Object.keys(parAnnee).sort().reverse().map((annee) => (
                    <Fragment key={annee}>
                      <tr className="table"><th colSpan="5" style={{ textAlign: 'center' }}>{annee}</th></tr>
                      {parAnnee[annee].map((d) => (
                        <tr key={d.id} className="table">
                          <td className="five" style={{ textAlign: 'left' }}> {d.type_de_ds}{String(d.numero).padStart(2, '0')}</td>
                          <td className="twenty" style={{ textAlign: 'center' }}> {dateLongue(d.date)}</td>
                          <td className="fifty" style={{ textAlign: 'center' }}> {d.support}</td>
                          <Pdf href={d.url_pdf} /><Prive href={d.url_prive} /><Git href={d.url_git} />
                        </tr>
                      ))}
                    </Fragment>
                  ))}
                </tbody></table>
              </div>
            </div>
          )
        }}
      </Async>
    </>
  )
}
