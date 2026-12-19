import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { logoutOfficer } from '../api/officer'

export function LogoutPage() {
  const navigate = useNavigate()
  const started = useRef(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (started.current) return
    started.current = true
    void logoutOfficer()
      .then(() => navigate('/login', { replace: true }))
      .catch(() => setError('Could not sign out. Please try again.'))
  }, [navigate])

  return (
    <main className="page-shell">
      <section className="form-panel">
        <h1>Signing out</h1>
        {error && <p role="alert">{error}</p>}
      </section>
    </main>
  )
}
