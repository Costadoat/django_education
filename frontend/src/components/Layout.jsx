import { useEffect } from 'react'
import { Collapse } from 'bootstrap'
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { asset } from '../lib/assets'

const Menu = ({ titre, children }) => (
  <li className="nav-item dropdown">
    <a className="nav-link dropdown-toggle dropbtn" href="#" role="button" data-bs-toggle="dropdown" aria-haspopup="true" aria-expanded="false">
      {' '}{titre}{' '}
    </a>
    <div className="dropdown-menu dropdown-menu-end dropdown-content">{children}</div>
  </li>
)
const Item = ({ to, children, ...rest }) => (
  to.startsWith('http') || to.startsWith('/admin')
    ? <a className="dropdown-item" href={to} {...rest}>{children}</a>
    : <Link className="dropdown-item" to={to} {...rest}>{children}</Link>
)

/** Barre de navigation et pied de page identiques à l'ancien gabarit base1.html. */
export default function Layout() {
  const { user, logout, isTeacher, isStudent } = useAuth()
  const { pathname } = useLocation()
  const navigate = useNavigate()

  useEffect(() => { // referme le menu mobile à chaque changement de page
    const el = document.getElementById('navbarResponsive')
    if (el) Collapse.getInstance(el)?.hide()
  }, [pathname])

  const deconnexion = async () => {
    await logout()
    navigate('/')
  }
  const nom = user ? `${user.last_name} ${user.first_name}`.trim() || user.username : ''

  return (
    <>
      <nav className="navbar fixed-top navbar-expand-lg navbar-light bg-light">
        <div className="container">
          <Link className="navbar-brand" to="/">
            <img src={asset('img/LogoRenb.svg')} alt="" height="42" width="42" />
          </Link>
          <Link className="navbar-brand" to="/">PTSI-PT Lycée Dorian</Link>
          <button className="navbar-toggler" type="button" data-bs-toggle="collapse"
                  data-bs-target="#navbarResponsive" aria-controls="navbarResponsive" aria-expanded="false" aria-label="Toggle navigation">
            <span className="navbar-toggler-icon" />
          </button>
          <div className="collapse navbar-collapse" id="navbarResponsive">
            <ul className="navbar-nav ms-auto">
              <li className="nav-item"><Link className="nav-link" to="/">Home</Link></li>
              <Menu titre="Sciences Ingénieur">
                <Item to="/si">Ressources</Item>
                <Item to="/competences">Compétences</Item>
                <Item to="/systemes">Systèmes</Item>
                <Item to="/si/ds">DS</Item>
                <Item to="https://github.com/Costadoat/Sciences-Ingenieur/tree/master/DC">DC</Item>
                <Item to="/si/progression">Progression</Item>
              </Menu>
              <Menu titre="Informatique">
                <Item to="/info">Ressources</Item>
                <Item to="https://github.com/Costadoat/Informatique/tree/master/DS">DS</Item>
              </Menu>
              {isStudent && (
                <Menu titre={nom}>
                  <Item to="/password-change">Mot de passe</Item>
                  <Item to="/fiches">Mes fiches</Item>
                  <Item to="/q">Mes quizzes</Item>
                  <Item to="/comptes-rendus">Mes comptes rendus</Item>
                  <Item to="/q/results">Résultats de mes quizzes</Item>
                  <Item to={`/resultats/${user.id}`}>Résultats des DS</Item>
                  <button className="dropdown-item" onClick={deconnexion}>Déconnexion</button>
                </Menu>
              )}
              {!isStudent && isTeacher && (
                <Menu titre={nom}>
                  <Item to="/password-change">Mot de passe</Item>
                  <Item to="/q/results">Résultats quizzes</Item>
                  <Item to="/q/marking">Correction des quizzes</Item>
                  <Item to="/fiches">Fiches élèves</Item>
                  <Item to="/corrections">Corriger les comptes rendus</Item>
                  <Item to="/resultats">Résultats ds</Item>
                  <Item to="/fiches-suivi">Suivi des fiches</Item>
                  <Item to="/outils/import-eleves">Import élèves et groupes</Item>
                  <Item to="/admin/">Administration</Item>
                  <button className="dropdown-item" onClick={deconnexion}>Déconnexion</button>
                </Menu>
              )}
              {!user && (
                <li className="nav-item">
                  <Link className="nav-link" to="/accounts/login"> <i className="fas fa-user" /> Login</Link>
                </li>
              )}
              <li className="nav-item"><Link className="nav-link" to="/contact">Contact</Link></li>
            </ul>
          </div>
        </div>
      </nav>

      {pathname === '/' ? <Outlet /> : <div className="container"><Outlet /></div>}

      <footer className="py-5 bg-light">
        <div className="container">
          <p className="m-0 text-center text-black">Copyright &copy; Renaud Costadoat 2019</p>
        </div>
      </footer>
    </>
  )
}
