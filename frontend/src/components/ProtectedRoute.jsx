import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { Loading } from './Status'

/** Redirige vers la connexion si besoin ; `role="teacher"` restreint aux enseignants. */
export default function ProtectedRoute({ role, children }) {
  const { user, ready, isTeacher } = useAuth()
  const location = useLocation()
  if (!ready) return <Loading />
  if (!user) return <Navigate to="/accounts/login" state={{ from: location }} replace />
  if (role === 'teacher' && !isTeacher) {
    return <div className="alert alert-warning">Cette page est réservée aux enseignants.</div>
  }
  return children
}
