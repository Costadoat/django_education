import { useCallback, useEffect, useState } from 'react'
import { get } from './client'

/**
 * Charge `path` (GET) et expose :
 * { data, error, loading, reload }
 *
 * path = null désactive l'appel.
 */
export function useApi(path, params) {
  const key = path ? path + JSON.stringify(params || {}) : null

  const [state, setState] = useState({
    key: null,
    data: null,
    error: null,
    loading: !!path,
  })

  const reload = useCallback(async () => {
    if (!key) return

    setState({
      key,
      data: null,
      error: null,
      loading: true,
    })

    try {
      const data = await get(path, params)

      setState((s) =>
        s.key === key
          ? { key, data, error: null, loading: false }
          : s
      )
    } catch (error) {
      setState((s) =>
        s.key === key
          ? { key, data: null, error, loading: false }
          : s
      )
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])

  useEffect(() => {
    let annule = false

    if (!key) {
      setState({
        key: null,
        data: null,
        error: null,
        loading: false,
      })
      return undefined
    }

    setState({
      key,
      data: null,
      error: null,
      loading: true,
    })

    get(path, params)
      .then((data) => {
        if (!annule) {
          setState({
            key,
            data,
            error: null,
            loading: false,
          })
        }
      })
      .catch((error) => {
        if (!annule) {
          setState({
            key,
            data: null,
            error,
            loading: false,
          })
        }
      })

    return () => {
      annule = true
    }

    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])

  // Ne jamais exposer les données d'une autre requête.
  if (state.key !== key) {
    return {
      data: null,
      error: null,
      loading: !!key,
      reload,
    }
  }

  return {
    data: state.data,
    error: state.error,
    loading: state.loading,
    reload,
  }
}
