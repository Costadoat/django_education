import { Link } from 'react-router-dom'
import { ResourceLinks } from './ResourceLinks'

/** Tableau de ressources (cours, TD, TP, khôlles) d'une séquence. */
export default function ResourceTable({ titre, items, numeroSequence, avecIlots = false }) {
  if (!items?.length) return null
  return (
    <section className="mb-4">
      <h2 className="h4">{titre}</h2>
      <div className="table-responsive">
        <table className="table table-hover align-middle">
          <tbody>
            {items.map((r) => (
              <FragmentLigne key={r.id} r={r} numeroSequence={numeroSequence} avecIlots={avecIlots} />
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

function FragmentLigne({ r, numeroSequence, avecIlots }) {
  return (
    <>
      <tr>
        <td style={{ width: '4rem' }} className="text-muted">{r.code}{r.str_numero}</td>
        <td>
          <strong>{r.nom}</strong>
          {r.description && <div className="small text-muted">{r.description}</div>}
        </td>
        <td className="text-end text-nowrap">
          {r.fiche_id && (
            <Link to={`/fiches/${r.fiche_id}`} className="me-3 fs-5 text-brand" title="Fiche de synthèse">
              <i className="bi bi-journal-check" />
            </Link>
          )}
          {r.has_videos && (
            <Link to={`/ressource/${r.id}/videos`} className="me-3 fs-5 text-brand" title="Vidéos">
              <i className="bi bi-play-btn" />
            </Link>
          )}
          <ResourceLinks r={r} />
        </td>
      </tr>
      {avecIlots && r.ilots?.map((il) => (
        <tr key={'i' + il.id} className="table-light">
          <td />
          <td className="ps-4">
            <i className="bi bi-arrow-return-right me-2" />
            {il.nom} — <Link to={`/systeme/${il.systeme}`}>{il.systeme_nom}</Link>
          </td>
          <td className="text-end"><ResourceLinks r={il} /></td>
        </tr>
      ))}
    </>
  )
}
