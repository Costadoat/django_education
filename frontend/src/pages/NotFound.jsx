import { Link } from 'react-router-dom'
import { PageTitle } from '../components/Status'

export default function NotFound() {
  return (
    <>
      <PageTitle>Page introuvable</PageTitle>
      <p>Cette page n'existe pas.</p>
      <Link to="/" className="btn btn-primary">Retour à l'accueil</Link>
    </>
  )
}
