import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import api from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem('carebridge_token'))
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('carebridge_token')))
  const [selectedPatientId, setSelectedPatientId] = useState(
    () => localStorage.getItem('carebridge_selected_patient') || ''
  )

  const selectPatient = useCallback((patientId) => {
    setSelectedPatientId(patientId || '')
    if (patientId) {
      localStorage.setItem('carebridge_selected_patient', patientId)
    } else {
      localStorage.removeItem('carebridge_selected_patient')
    }
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem('carebridge_token')
    localStorage.removeItem('carebridge_selected_patient')
    setToken(null)
    setUser(null)
    setSelectedPatientId('')
    setLoading(false)
  }, [])

  const refreshUser = useCallback(async () => {
    if (!localStorage.getItem('carebridge_token')) {
      setUser(null)
      setLoading(false)
      return null
    }
    try {
      setLoading(true)
      const { data } = await api.get('/auth/me')
      setUser(data.user)
      if (data.user?.role === 'patient') {
        selectPatient(data.user.id)
      }
      return data.user
    } catch {
      logout()
      return null
    } finally {
      setLoading(false)
    }
  }, [logout, selectPatient])

  useEffect(() => {
    if (token) {
      refreshUser()
    } else {
      setLoading(false)
    }
  }, [token, refreshUser])

  const login = async (email, password) => {
    const { data } = await api.post('/auth/login', { email, password })
    localStorage.setItem('carebridge_token', data.token)
    setToken(data.token)
    const meResp = await api.get('/auth/me')
    setUser(meResp.data.user)
    if (meResp.data.user?.role === 'patient') {
      selectPatient(meResp.data.user.id)
    } else {
      selectPatient('')
    }
    return meResp.data.user
  }

  const register = async ({ name, email, password, role }) => {
    const { data } = await api.post('/auth/register', {
      name,
      email,
      password,
      role,
    })
    return data
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        selectedPatientId,
        selectPatient,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider')
  }
  return ctx
}

