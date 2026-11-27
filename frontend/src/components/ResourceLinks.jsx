import { asset } from '../lib/assets'

const Icon = ({ href, icon, title }) =>
  href ? (
    <a href={href} className="me-3 fs-5 text-brand" title={title} target="_blank" rel="noreferrer">
      <i className={'bi ' + icon} aria-label={title} />
    </a>
  ) : null

/** Icônes d'accès aux versions d'une ressource (PDF, privé, GitHub, Python, Basthon). */
export function ResourceLinks({ r }) {
  return (
    <span className="text-nowrap">
      <Icon href={r.url_pdf} icon="bi-file-earmark-pdf" title="PDF" />
      <Icon href={r.url_prive} icon="bi-eye-slash" title="Version privée" />
      <Icon href={r.url_git} icon="bi-github" title="GitHub" />
      <Icon href={r.url_python} icon="bi-filetype-py" title="Python" />
      {r.basthon && (
        <a href={r.basthon} className="me-3" title="Basthon" target="_blank" rel="noreferrer">
          <img src={asset('img/basthon.svg')} alt="Basthon" height="22" />
        </a>
      )}
    </span>
  )
}
