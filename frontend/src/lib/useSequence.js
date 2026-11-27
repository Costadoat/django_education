import { useApi } from '../api/useApi'

/** Les URLs publiques utilisent le numéro de séquence (/si/3) ; l'API, l'identifiant. */
export function useSequenceByNumero(numero) {
  const liste = useApi('sequences/')
  const id = liste.data?.find((s) => String(s.numero) === String(numero))?.id
  const detail = useApi(id ? `sequences/${id}/` : null)
  if (liste.loading || detail.loading) return { loading: true, error: null, data: null, sequences: liste.data }
  if (liste.error || detail.error) return { loading: false, error: liste.error || detail.error, data: null }
  if (!id) return { loading: false, error: { message: 'Séquence introuvable.' }, data: null, sequences: liste.data }
  return { loading: false, error: null, data: detail.data, sequences: liste.data }
}
