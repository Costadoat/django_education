import { Link } from 'react-router-dom'

/** Bouton « Retour » aligné à droite, en haut des pages de détail (comme avant). */
export function Retour({ to, children = 'Retour' }) {
  return (
    <div align="right">
      <Link to={to} className="btn btn-primary"><i className="fas fa-angle-left" /> {children}</Link>
    </div>
  )
}

/** Bandeau « Objectif » / « Description » : <div class="card"><div class="card-body">…</div></div>. */
export function Carte({ children }) {
  return <div className="card"><div className="card-body">{children}</div></div>
}

// Cellules d'icônes des tableaux de ressources (une colonne de 5 % chacune).
const Cell = ({ href, icon, className = 'five' }) => (
  <td className={className}><a href={href}><i className={icon} /></a></td>
)
export const Pdf = ({ href }) => <Cell href={href} icon="fas far fa-file-pdf" />
export const Prive = ({ href, archive = false }) => <Cell href={href} icon={archive ? 'fas far fa-file-archive' : 'fas far fa-eye-slash'} />
export const Git = ({ href }) => <Cell href={href} icon="fab fa-github" />
export const Python = ({ href }) => <Cell href={href} icon="fab fa-python" />

/** Lien interne dans une cellule d'icône. */
export const CellLien = ({ to, icon, className = 'five' }) => (
  <td className={className}><Link to={to}><i className={icon} /></Link></td>
)
export const CellVide = ({ className = 'five' }) => <td className={className} />

/** Titre de section : <h2 class="my-4"> (centré, en majuscules via la feuille d'origine). */
export const H2 = ({ children }) => <h2 className="my-4"> {children} </h2>
