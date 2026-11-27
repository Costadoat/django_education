import { ErrorBox } from './Status'

/** Affiche les erreurs de validation renvoyées par l'API sous un champ. */
export function fieldErrors(error, champ) {
  const d = error?.details?.[champ]
  if (!d) return null
  return (
    <ul className="errorlist" style={{ color: '#dc3545', listStyle: 'none', paddingLeft: 0 }}>
      {(Array.isArray(d) ? d : [d]).map((e, i) => <li key={i}>{typeof e === 'string' ? e : e.message}</li>)}
    </ul>
  )
}

export function FormError({ error }) {
  return error ? <ErrorBox error={{ message: error.message }} /> : null
}
