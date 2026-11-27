import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { get, post, setCsrfToken } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    get('auth/me/')
      .then((d) => setUser(d.user))
      .catch(() => setUser(null))
      .finally(() => setReady(true))
  }, [])

  const login = useCallback(async (username, password) => {
    const d = await post('auth/login/', { username, password })
    setCsrfToken(d.csrf_token) // le jeton change à la connexion
    setUser(d.user)
    return d.user
  }, [])

  const logout = useCallback(async () => {
    await post('auth/logout/')
    setCsrfToken(null)
    setUser(null)
  }, [])

  const value = useMemo(() => ({
    user, ready, login, logout,
    isTeacher: user?.role === 'teacher' || user?.role === 'admin',
    isStudent: user?.role === 'student',
  }), [user, ready, login, logout])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
