import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import Application from './pages/Application'
import Autoevaluation from './pages/Autoevaluation'
import { CorrectionDetail, CorrectionsListe, MesComptesRendus } from './pages/ComptesRendus'
import { Competence, Familles, Famille } from './pages/Competences'
import Contact from './pages/Contact'
import DS from './pages/DS'
import { FicheDetail, FicheSuivi, FichesListe } from './pages/Fiches'
import Home from './pages/Home'
import ImportEleves from './pages/ImportEleves'
import Informatique from './pages/Informatique'
import Login from './pages/Login'
import { MotDePasseOublie, ReinitialiserMotDePasse } from './pages/MotDePasse'
import NotFound from './pages/NotFound'
import PasswordChange from './pages/PasswordChange'
import Progression from './pages/Progression'
import { MarkingDetail, MarkingListe, QuizListe, QuizPasser, QuizResultats } from './pages/Quiz'
import { Resultats, ResultatsAccueil } from './pages/Resultats'
import Sequence from './pages/Sequence'
import Sequences from './pages/Sequences'
import Suivi from './pages/Suivi'
import { Systeme, SysmlPlayer, Systemes } from './pages/Systemes'
import Videos from './pages/Videos'

const prive = (el, role) => <ProtectedRoute role={role}>{el}</ProtectedRoute>

/** Les chemins reprennent ceux de l'ancien site pour conserver les liens et le sitemap. */
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="si" element={<Sequences />} />
        <Route path="si/ds" element={<DS />} />
        <Route path="si/progression" element={<Progression />} />
        <Route path="si/:numero" element={<Sequence />} />
        <Route path="si/:numero/videos" element={<Videos />} />
        <Route path="si/:numero/app/:appNumero" element={<Application />} />
        <Route path="ressource/:id/videos" element={<Videos parRessource />} />
        <Route path="info" element={<Informatique />} />
        <Route path="competences" element={<Familles />} />
        <Route path="competences/:familleId" element={<Famille />} />
        <Route path="competence/:familleId/:id" element={<Competence />} />
        <Route path="systemes" element={<Systemes />} />
        <Route path="systeme/:id" element={<Systeme />} />
        <Route path="systeme/:id/sysml" element={<SysmlPlayer />} />
        <Route path="contact" element={<Contact />} />
        <Route path="accounts/login" element={<Login />} />
        <Route path="mot-de-passe-oublie" element={<MotDePasseOublie />} />
        <Route path="mot-de-passe/reinitialiser/:uid/:token" element={<ReinitialiserMotDePasse />} />
        <Route path="password-change" element={prive(<PasswordChange />)} />

        <Route path="resultats" element={prive(<ResultatsAccueil />)} />
        <Route path="resultats/:etudiantId" element={prive(<Resultats onglet="general" />)} />
        <Route path="resultats/:etudiantId/details" element={prive(<Resultats onglet="details" />)} />
        <Route path="resultats/:etudiantId/ds" element={prive(<Resultats onglet="ds" />)} />
        <Route path="resultats/:etudiantId/autoevaluation" element={prive(<Autoevaluation />)} />
        <Route path="autoevaluation/:etudiantId" element={prive(<Autoevaluation />)} />
        <Route path="suivi/:etudiantId" element={prive(<Suivi />, 'teacher')} />
        <Route path="fiches" element={prive(<FichesListe />)} />
        <Route path="fiches/:id" element={prive(<FicheDetail />)} />
        <Route path="fiches-suivi" element={prive(<FicheSuivi />, 'teacher')} />
        <Route path="comptes-rendus" element={prive(<MesComptesRendus />)} />
        <Route path="corrections" element={prive(<CorrectionsListe />, 'teacher')} />
        <Route path="corrections/:id" element={prive(<CorrectionDetail />, 'teacher')} />
        <Route path="outils/import-eleves" element={prive(<ImportEleves />, 'teacher')} />

        <Route path="q" element={<QuizListe />} />
        <Route path="q/results" element={prive(<QuizResultats />)} />
        <Route path="q/marking" element={prive(<MarkingListe />, 'teacher')} />
        <Route path="q/marking/:id" element={prive(<MarkingDetail />, 'teacher')} />
        <Route path="q/:url" element={<QuizPasser />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
