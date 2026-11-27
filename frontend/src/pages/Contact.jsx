import { useEffect, useState } from 'react'
import { get, post } from '../api/client'
import { fieldErrors, FormError } from '../components/Forms'
import { PageTitle } from '../components/Status'
import { Carte, Retour } from '../components/Ui'

function chargerRecaptcha(cle) {
  if (!cle || document.getElementById('recaptcha-script')) return
  const s = document.createElement('script')
  s.id = 'recaptcha-script'
  s.src = `https://www.google.com/recaptcha/api.js?render=${cle}`
  document.head.appendChild(s)
}

/** Page de contact : même structure que contact.html. */
export default function Contact() {
  const vide = { sender: '', subject: '', message: '', cc_myself: false, website: '' }
  const [form, setForm] = useState(vide)
  const [cle, setCle] = useState(null)
  const [error, setError] = useState(null)
  const [envoye, setEnvoye] = useState(false)

  useEffect(() => {
    get('config/').then((c) => { setCle(c.recaptcha_site_key); chargerRecaptcha(c.recaptcha_site_key) }).catch(() => {})
  }, [])

  const submit = async (e) => {
    e.preventDefault()
    setError(null)
    try {
      const corps = { ...form }
      if (cle) corps.captcha = await window.grecaptcha.execute(cle, { action: 'contact' })
      await post('contact/', corps)
      setEnvoye(true)
      setForm(vide)
    } catch (err) {
      setError(err)
    }
  }
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })

  if (envoye) {
    return (
      <>
        <PageTitle> Page de contact </PageTitle>
        <Carte><p> Votre message a bien été envoyé. </p></Carte>
        <br />
        <Retour to="/" />
      </>
    )
  }
  return (
    <>
      <PageTitle> Page de contact </PageTitle>
      <Carte><p> N'hésitez pas à envoyer un message si vous avez la moindre question sur une ressource, un exercice ou sur le fonctionnement du site. </p></Carte>
      <br />
      <form onSubmit={submit} noValidate>
        <FormError error={error} />
        <div>
          <label htmlFor="id_sender">Votre email :</label>
          <input type="email" id="id_sender" name="sender" value={form.sender} onChange={set('sender')} required />
          {fieldErrors(error, 'sender')}
        </div>
        <div>
          <label htmlFor="id_subject">Sujet :</label>
          <input type="text" id="id_subject" name="subject" maxLength="100" value={form.subject} onChange={set('subject')} required />
          {fieldErrors(error, 'subject')}
        </div>
        <div>
          <label htmlFor="id_message">Message :</label>
          <textarea id="id_message" name="message" rows="10" cols="40" maxLength="5000" className="form-control"
                    value={form.message} onChange={set('message')} required />
          {fieldErrors(error, 'message')}
        </div>
        <div className="form-check mb-3">
          <input type="checkbox" id="id_cc_myself" name="cc_myself" checked={form.cc_myself} onChange={set('cc_myself')} />{' '}
          <label className="form-check-label" htmlFor="id_cc_myself">Recevoir une copie</label>
        </div>
        {/* Pot de miel : invisible pour les humains */}
        <div style={{ display: 'none' }}>
          <input tabIndex="-1" autoComplete="off" value={form.website} onChange={set('website')} />
        </div>
        <button type="submit" className="btn btn-primary">Envoyer</button>
      </form>
    </>
  )
}
