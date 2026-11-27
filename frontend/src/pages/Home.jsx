import { useEffect, useRef } from 'react'
import { Carousel } from 'bootstrap'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { asset } from '../lib/assets'

const SLIDES = [
  { img: 'Slide1', titre: "Sciences de l'Ingénieur en CPGE", texte: "Ressources pour l'étude des SI en CPGE" },
  { img: 'Slide2', titre: 'La PTSI/PT du Lycée Dorian (75011)', texte: <>Infos et actualités sur le <a href="https://www.lycee-dorian.fr/">site</a> du lycée</> },
  { img: 'Slide3', titre: "L'organisation par compétences", texte: 'Ce site propose les ressources par compétences et permet leur évaluation.' },
]

/** Page d'accueil : carrousel, trois cartes, présentation des compétences (comme index.html). */
export default function Home() {
  const { user } = useAuth()
  const ref = useRef(null)
  useEffect(() => {
    document.title = 'PTSI/PT Dorian Bienvenue'
    const carousel = new Carousel(ref.current, { interval: 5000, ride: 'carousel' })
    return () => carousel.dispose()
  }, [])

  return (
    <>
      <header>
        <div id="carouselExampleIndicators" className="carousel slide" ref={ref}>
          <div className="carousel-indicators">
            {SLIDES.map((s, i) => (
              <button key={s.img} type="button" data-bs-target="#carouselExampleIndicators" data-bs-slide-to={i}
                      className={i === 0 ? 'active' : ''} aria-label={`Diapositive ${i + 1}`} />
            ))}
          </div>
          <div className="carousel-inner" role="listbox">
            {SLIDES.map((s, i) => (
              <div key={s.img} className={'carousel-item' + (i === 0 ? ' active' : '')}
                   style={{ backgroundImage: `url('${asset(`img/${s.img}.webp`)}')` }}>
                <div className="carousel-caption d-none d-md-block">
                  <h3>{s.titre}</h3>
                  <p>{s.texte}</p>
                </div>
              </div>
            ))}
          </div>
          <button className="carousel-control-prev" type="button" data-bs-target="#carouselExampleIndicators" data-bs-slide="prev">
            <span className="carousel-control-prev-icon" aria-hidden="true" />
            <span className="visually-hidden">Previous</span>
          </button>
          <button className="carousel-control-next" type="button" data-bs-target="#carouselExampleIndicators" data-bs-slide="next">
            <span className="carousel-control-next-icon" aria-hidden="true" />
            <span className="visually-hidden">Next</span>
          </button>
        </div>
      </header>

      <div className="container">
        <h1 className="my-4">Bienvenue {user ? user.first_name : ''} </h1>

        <div className="row">
          <div className="col-lg-4 mb-4">
            <div className="card h-100">
              <h4 className="card-header">Ressources SI et Info</h4>
              <div className="card-body">
                <p className="card-text">Des ressources sont disponibles pour le programmme de SI et d'informatique pour la classe de PTSI.</p>
              </div>
              <div className="card-footer">
                <Link to="/si" className="btn btn-primary">SI</Link> <Link to="/info" className="btn btn-primary">Informatique</Link>
              </div>
            </div>
          </div>
          <div className="col-lg-4 mb-4">
            <div className="card h-100">
              <h4 className="card-header">GitHub</h4>
              <div className="card-body">
                <p className="card-text">Les sources <span className="latex">L<sup>A</sup>T<sub>E</sub>X</span> des ressources sont disponibles sur mon compte GitHub..</p>
              </div>
              <div className="card-footer">
                <a href="https://github.com/Costadoat" className="btn btn-primary">En savoir plus</a>
              </div>
            </div>
          </div>
          <div className="col-lg-4 mb-4">
            <div className="card h-100">
              <h4 className="card-header">Creative Commons CC0</h4>
              <div className="card-body">
                <p className="card-text">Les ressources de ce site sont sous licence Creative Commons (CC0). Cette licence permet aux autres de distribuer, remixer, arranger, et adapter votre œuvre, même à des fins commerciales.</p>
              </div>
              <div className="card-footer">
                <a href="https://fr.wikipedia.org/wiki/Licence_CC0" className="btn btn-primary">En savoir plus</a>
              </div>
            </div>
          </div>
        </div>

        <div className="row">
          <div className="col-lg-6">
            <h2>Gestion des compétences</h2>
            <p>Plusieurs moyens sont mis en oeuvre pour travailler par compétences :</p>
            <ul>
              <li>Classement des ressources par compétences</li>
              <li><strong>Evaluation</strong> des compétences par famille</li>
              <li><strong>Evaluation</strong> détaillé des compétences</li>
            </ul>
            <p>Il est important de détecter et de travailler plus spécifiquement ses points faibles.</p>
          </div>
          <div className="col-lg-6">
            <img className="img-fluid rounded" src={asset('img/eval_competence.webp')} alt="" />
          </div>
        </div>

        <hr />

        <div className="row mb-4">
          <div className="col-md-8">
            <p> En cas de question ou pour apprendre à utiliser ce site, ne pas hésiter à utiliser le formulaire de contact. </p>
          </div>
          <div className="col-md-4">
            <Link className="btn btn-lg btn-secondary d-block w-100" to="/contact">Contact</Link>
          </div>
        </div>
      </div>
    </>
  )
}
