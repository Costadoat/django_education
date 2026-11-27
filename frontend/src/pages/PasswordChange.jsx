import { useState } from 'react'
import { post } from '../api/client'
import { fieldErrors, FormError } from '../components/Forms'
import { PageTitle } from '../components/Status'

export default function PasswordChange() {
  const [form, setForm] = useState({ old_password: '', new_password: '' })
  const [error, setError] = useState(null)
  const [ok, setOk] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setError(null)
    setOk(false)
    try {
      await post('auth/password-change/', form)
      setOk(true)
      setForm({ old_password: '', new_password: '' })
    } catch (err) {
      setError(err)
    }
  }

  const champ = (name, label, auto) => (
    <div>
      <label htmlFor={name} className="d-block">{label} :</label>
      <input id={name} type="password" autoComplete={auto} required placeholder={label}
             value={form[name]} onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
      {fieldErrors(error, name)}
    </div>
  )

  return (
    <>
      <PageTitle>Changement de mot de passe</PageTitle>
      <form onSubmit={submit}>
        <FormError error={error} />
        {ok && <div className="card"><div className="card-body"><p>Votre mot de passe a bien été modifié.</p></div></div>}
        {champ('old_password', 'Ancien mot de passe', 'current-password')}
        {champ('new_password', 'Nouveau mot de passe', 'new-password')}
        <br />
        <button type="submit" className="btn btn-primary">Modifier mon mot de passe</button>
      </form>
    </>
  )
}
