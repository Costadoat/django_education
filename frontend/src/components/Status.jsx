import { useEffect } from 'react'

export function Loading() {
  return (
    <div className="text-center py-5" role="status" aria-live="polite">
      <div className="spinner-border text-primary" />
      <span className="visually-hidden">Chargement…</span>
    </div>
  )
}

export function ErrorBox({ error }) {
  if (!error) return null
  return <div className="alert alert-danger" role="alert">{error.message || String(error)}</div>
}

/** Affiche chargement / erreur / contenu pour le résultat d'un `useApi`. */
export function Async({ state, children }) {
  if (state.loading) return <Loading />
  if (state.error) return <ErrorBox error={state.error} />
  if (state.data === null || state.data === undefined) return null
  return children(state.data)
}

/** Titre de page : <h1 class="my-4">, comme dans les gabarits d'origine. */
export function PageTitle({ children, subtitle, docTitle }) {
  useEffect(() => {
    document.title = 'PTSI/PT Dorian ' + (docTitle ?? (typeof children === 'string' ? children : ''))
  }, [children, docTitle])
  return (
    <>
      <h1 className="my-4">{children}</h1>
      {subtitle && <p className="text-muted">{subtitle}</p>}
    </>
  )
}
