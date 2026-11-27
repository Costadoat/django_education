import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useApi } from '../api/useApi'
import { Async, PageTitle } from '../components/Status'
import { Html } from '../components/Html'
import { Carte, Git, Pdf, Prive, Retour } from '../components/Ui'
import { iconUrl, asset } from '../lib/assets'
import { ComptesRendusSysteme } from './ComptesRendus'

export function Systemes() {
  const navigate = useNavigate()
  const [saisie, setSaisie] = useState({ nom: '', type: '' })
  const [filtre, setFiltre] = useState({ nom: '', type: '' })
  const types = useApi('types-fichiers/')
  const state = useApi('systemes/', { nom: filtre.nom, type_fichier: filtre.type })
  return (
    <>
      <PageTitle>Systèmes</PageTitle>
      <form className="d-flex flex-wrap align-items-center gap-3 responsive mb-2" onSubmit={(e) => { e.preventDefault(); setFiltre(saisie) }}>
        <div className="d-flex flex-column">
          <label htmlFor="nom">Nom</label>
          <input type="text" id="nom" name="nom" value={saisie.nom} onChange={(e) => setSaisie({ ...saisie, nom: e.target.value })} />
        </div>
        <div className="d-flex flex-wrap align-items-center gap-2">
          <label htmlFor="typefichier" className="mb-0">Type de ressource</label>
          <select id="typefichier" value={saisie.type} onChange={(e) => setSaisie({ ...saisie, type: e.target.value })}>
            <option value="">---------</option>
            {types.data?.map((t) => <option key={t.id} value={t.id}>{t.nom}</option>)}
          </select>
          <button type="submit" className="btn btn-primary">Rechercher</button>
        </div>
      </form>
      <Async state={state}>
        {(systemes) => (
          <div className="table-container">
            <div className="table-cell-container center">
              <table className="table"><tbody>
                {systemes.map((s) => (
                  <tr key={s.id} onClick={() => navigate(`/systeme/${s.id}`)} className="table">
                    <th className="col-xs-1" style={{ textAlign: 'left' }}><Link to={`/systeme/${s.id}`}>{s.nom}</Link></th>
                    <td className="col-xs-3" style={{ textAlign: 'center' }}>
                      {s.image && <img src={s.image} height="100" alt="myimage" />}
                    </td>
                  </tr>
                ))}
              </tbody></table>
            </div>
          </div>
        )}
      </Async>
    </>
  )
}

const Lien = ({ u }) => (
  <>
    <td className="five"><a href={u.url_pdf}><i className="fas far fa-file-pdf" /></a></td>
    <td className="five"><a href={u.url_prive}><i className="fas far fa-eye-slash" /></a></td>
    <td className="five"><a href={u.url_git}><i className="fab fa-github" /></a></td>
  </>
)
const NOM_TYPE = { cours: 'Cours ', td: 'TD ', tp: 'TP', khole: 'Khôle', ds: 'DS' }

export function Systeme() {
  const { id } = useParams()
  const navigate = useNavigate()
  const state = useApi(`systemes/${id}/`)
  return (
    <Async state={state}>
      {(s) => (
        <>
          <PageTitle docTitle={s.nom}>
            {s.nom} {s.github_url && <a href={s.github_url}><i className="fab fa-github" /></a>}
          </PageTitle>
          <Retour to="/systemes" />
          <br />
          <Carte>
            {s.image && <img className="rounded mx-auto d-block" src={s.image} width="40%" alt="myimage" />}
            <p><b>Description:</b> {s.description} </p>
          </Carte>

          {s.usage.length > 0 && (
            <>
              <br />
              <p>Ce système est utilisé dans la ressource suivante:</p>
              <table className="table"><tbody>
                {s.usage.map((u, i) => (
                  <tr key={i} onClick={() => navigate(u.sequence_numero ? `/si/${u.sequence_numero}` : '/si/ds')} className="table">
                    <td className="col-xs-1" style={{ textAlign: 'center' }}>{NOM_TYPE[u.type]}</td>
                    <td className="col-xs-5" style={{ textAlign: 'center' }}>{u.label}</td>
                    <Lien u={u} />
                    <td className="five">{u.sequence_numero && <Link to={`/si/${u.sequence_numero}`}>Sequence</Link>}</td>
                  </tr>
                ))}
              </tbody></table>
              <br />
            </>
          )}

          {s.parametres.length > 0 && (
            <>
              <p>Paramètres du système:</p>
              <table className="table"><tbody>
                {s.parametres.map((p, i) => (
                  <tr key={i} className="table">
                    <td className="col-xs-1" style={{ textAlign: 'center' }}><Html html={p.grandeur} /></td>
                    <td className="col-xs-5" style={{ textAlign: 'center' }}>{p.valeur}</td>
                    <td className="col-xs-1" style={{ textAlign: 'center' }}><Html html={p.unite} /></td>
                  </tr>
                ))}
              </tbody></table>
              <br />
            </>
          )}

          {s.fichiers.length > 0 && (
            <>
              <p>Fichiers liés au système:</p>
              <table className="table"><tbody>
                {s.fichiers.map((f) => (
                  <tr key={f.id} onClick={() => { window.location = f.url }} className="table">
                    <td className="ten"><a href={f.url}>{f.type.icone && <img height="50" src={iconUrl(f.type.icone)} alt="" />}</a></td>
                    <td className="ninety" style={{ textAlign: 'center' }}><a href={f.url}> {f.nom}</a></td>
                  </tr>
                ))}
              </tbody></table>
              <br />
            </>
          )}

          {s.sysml && (
            <>
              <p>Modèle Sysml:</p>
              <table className="table"><tbody>
                <tr onClick={() => navigate(`/systeme/${s.id}/sysml`)} className="table">
                  <td className="ten"><Link to={`/systeme/${s.id}/sysml`}><img height="50" src={asset('img/sysml.png')} alt="" /></Link></td>
                  <td className="ninety" style={{ textAlign: 'center' }}><Link to={`/systeme/${s.id}/sysml`}> Diagrammes SysMl</Link></td>
                </tr>
              </tbody></table>
              <br />
            </>
          )}

          {s.images.length > 0 && (
            <>
              <p>Ressources visuelles du système:</p>
              {s.images.map((i) => (
                <div key={i.id}>
                  {i.is_video ? (
                    <>
                      <br />{i.nom}
                      <div className="ratio ratio-16x9"><video controls src={i.url} /></div>
                    </>
                  ) : (
                    <>
                      {i.type}
                      <div className="text-center"><img src={i.url} className="img-fluid" alt={i.nom} /></div>
                    </>
                  )}
                </div>
              ))}
              <br />
            </>
          )}

          <ComptesRendusSysteme systemeId={s.id} />
        </>
      )}
    </Async>
  )
}

/** Le lecteur SysML (application ExtJS) reste rendu par Django et s'intègre via iframe. */
export function SysmlPlayer() {
  const { id } = useParams()
  return (
    <>
      <PageTitle>Modèle SysML</PageTitle>
      <Retour to={`/systeme/${id}`} />
      <br />
      <iframe className="sysml-frame" title="Lecteur SysML" src={`/legacy/systeme/${id}/sysml`} />
    </>
  )
}
