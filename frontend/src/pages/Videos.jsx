import { useParams } from 'react-router-dom'
import { useApi } from '../api/useApi'
import { Async, PageTitle } from '../components/Status'
import { Retour } from '../components/Ui'

/** /si/:numero/videos (toute la séquence) ou /ressource/:id/videos (une ressource). */
export default function Videos({ parRessource = false }) {
  const { numero, id } = useParams()
  const sequences = useApi(parRessource ? null : 'sequences/')
  const seqId = sequences.data?.find((s) => String(s.numero) === String(numero))?.id
  const path = parRessource ? `ressources/${id}/videos/` : seqId ? `sequences/${seqId}/videos/` : null
  const state = useApi(path)
  const global = !parRessource && sequences.loading ? { loading: true } : state
  return (
    <Async state={global}>
      {(d) => (
        <>
          <PageTitle>{` Vidéos pour ${d.titre} `}</PageTitle>
          <Retour to={`/si/${d.sequence.numero}`} />
          <div className="container">
            {d.videos.length === 0 && <p>Aucune vidéo.</p>}
            {d.videos.map((v) => (
              <div key={v.id}>
                <h4> {v.nom} </h4>
                <div className="row">
                  <div className="col-md-12">
                    <video controls preload="none" style={{ float: 'left', height: '200px', marginRight: '10px' }} src={v.url} />
                    <p> {v.description} </p>
                  </div>
                </div>
                <br />
              </div>
            ))}
          </div>
        </>
      )}
    </Async>
  )
}
