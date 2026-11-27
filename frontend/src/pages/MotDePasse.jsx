import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { post } from '../api/client'
import { fieldErrors, FormError } from '../components/Forms'
import { PageTitle } from '../components/Status'
import { Carte } from '../components/Ui'

/** « Mot de passe oublié ? » : l'élève saisit son e-mail et reçoit un lien valable une heure. */
export function MotDePasseOublie() {
  const [email, setEmail] = useState('')
  const [envoye, setEnvoye] = useState(false)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true); setError(null)
    try {
      await post('auth/password-reset/', { email })
      setEnvoye(true)
    } catch (err) {
      setError(err.status === 429 ? { message: 'Trop de demandes : réessayez dans un moment.' } : err)
    } finally { setBusy(false) }
  }

  return (
    <>
      <PageTitle>Mot de passe oublié</PageTitle>
      {envoye ? (
        <>
          <Carte>
            <p>Si cette adresse correspond à un compte, un e-mail contenant un lien de réinitialisation (valable une heure) vient de lui être envoyé.</p>
            <p className="mb-0">Pensez à vérifier vos courriers indésirables. Sans nouvelle au bout de quelques minutes, <Link to="/contact">contactez-nous</Link>.</p>
          </Carte>
          <br />
          <Link to="/accounts/login" className="btn btn-primary">Retour à la connexion</Link>
        </>
      ) : (
        <form onSubmit={submit}>
          <Carte><p className="mb-0">Saisissez l'adresse e-mail de votre compte : vous recevrez un lien pour choisir un nouveau mot de passe.</p></Carte>
          <br />
          <FormError error={error} />
          <div>
            <label htmlFor="email" className="d-block">Votre email :</label>
            <input type="email" id="email" required autoFocus autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            {fieldErrors(error, 'email')}
          </div>
          <br />
          <button type="submit" className="btn btn-primary" disabled={busy}>{busy ? 'Envoi…' : 'Envoyer le lien'}</button>
        </form>
      )}
    </>
  )
}

/** Page ouverte depuis le lien de l'e-mail : choix du nouveau mot de passe. */
export function ReinitialiserMotDePasse() {
  const { uid, token } = useParams()
  const [mdp, setMdp] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [etat, setEtat] = useState('saisie') // saisie | ok | lien_invalide
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { document.title = 'PTSI/PT Dorian Nouveau mot de passe' }, [])

  const submit = async (e) => {
    e.preventDefault()
    if (mdp !== confirmation) { setError({ message: 'Les deux mots de passe ne sont pas identiques.' }); return }
    setBusy(true); setError(null)
    try {
      await post('auth/password-reset/confirm/', { uid, token, new_password: mdp })
      setEtat('ok')
    } catch (err) {
      if (err.code === 'invalid_token') setEtat('lien_invalide')
      else setError(err)
    } finally { setBusy(false) }
  }

  if (etat === 'ok') {
    return (
      <>
        <PageTitle>Nouveau mot de passe</PageTitle>
        <Carte><p className="mb-0">Votre mot de passe a bien été modifié. Vous pouvez maintenant vous connecter.</p></Carte>
        <br />
        <Link to="/accounts/login" className="btn btn-primary">Se connecter</Link>
      </>
    )
  }
  if (etat === 'lien_invalide') {
    return (
      <>
        <PageTitle>Lien invalide</PageTitle>
        <Carte><p className="mb-0">Ce lien est invalide ou a expiré (il est valable une heure et ne sert qu'une fois).</p></Carte>
        <br />
        <Link to="/mot-de-passe-oublie" className="btn btn-primary">Demander un nouveau lien</Link>
      </>
    )
  }
  return (
    <>
      <PageTitle>Nouveau mot de passe</PageTitle>
      <form onSubmit={submit}>
        <FormError error={error} />
        <div>
          <label htmlFor="mdp" className="d-block">Nouveau mot de passe :</label>
          <input type="password" id="mdp" required autoFocus autoComplete="new-password" value={mdp} onChange={(e) => setMdp(e.target.value)} />
          {fieldErrors(error, 'new_password')}
        </div>
        <div>
          <label htmlFor="mdp2" className="d-block">Confirmation :</label>
          <input type="password" id="mdp2" required autoComplete="new-password" value={confirmation} onChange={(e) => setConfirmation(e.target.value)} />
        </div>
        <p className="small">Au moins 8 caractères, pas uniquement des chiffres, pas un mot de passe trop courant.</p>
        <button type="submit" className="btn btn-primary" disabled={busy}>{busy ? 'Enregistrement…' : 'Enregistrer'}</button>
      </form>
    </>
  )
}
