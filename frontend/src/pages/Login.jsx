import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { asset } from '../lib/assets'

/** Page de connexion : mêmes classes que registration/login.html (animations fadeIn, #formContent…). */
export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ username: '', password: '' })
  const [error, setError] = useState(null)
  useEffect(() => { document.title = 'PTSI/PT Dorian Connexion' }, [])

  const submit = async (e) => {
    e.preventDefault()
    setError(null)
    try {
      await login(form.username, form.password)
      navigate(location.state?.from?.pathname || '/', { replace: true })
    } catch (err) {
      setError(err)
    }
  }

  return (
    <>
      <h1 className="my-4" />
      {error && <p>{error.status === 400 ? "Votre nom d'utilisateur ou mot de passe ne correspondent pas. Merci de réessayer." : error.message}</p>}
      {location.state?.from && <p>Se logger pour accéder à cette page.</p>}
      <div className="wrapper fadeInDown">
        <div id="formContent">
          <div className="fadeIn first">
            <img src={asset('img/male-user.svg')} id="icon" alt="User Icon" height="100" width="100" />
          </div>
          <form onSubmit={submit}>
            <input type="text" name="username" className="fadeIn second" placeholder="Login (e-mail)" autoFocus maxLength="254" required
                   id="id_username" autoComplete="username" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
            <input type="password" className="fadeIn third" placeholder="Mot de passe" name="password" required id="id_password"
                   autoComplete="current-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            <input type="submit" className="fadeIn fourth" value="login" />
          </form>
          <div id="formFooter">
            <Link className="underlineHover" to="/mot-de-passe-oublie">Mot de passe oublié ? </Link>
          </div>
        </div>
      </div>
    </>
  )
}
