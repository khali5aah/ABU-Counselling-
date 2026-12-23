import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { ApiError } from '../api/http'
import { loginOfficer } from '../api/officer'

export function LoginPage({
  showMailpitLink = false,
  mailpitUrl = '/mails/',
}: {
  showMailpitLink?: boolean
  mailpitUrl?: string
}) {
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [passwordVisible, setPasswordVisible] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setPending(true)
    try {
      await loginOfficer({ username, password })
      navigate('/register', { replace: true })
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : 'Something went wrong. Please try again.',
      )
    } finally {
      setPending(false)
    }
  }

  return (
    <main className="page-shell login-shell">
      <section className="form-panel login-panel" aria-labelledby="page-title">
        <p className="eyebrow">CHDC OFFICER PORTAL</p>
        <h1 id="page-title">Officer sign-in</h1>
        <p className="login-intro">Sign in to manage student registrations.</p>
        <form className="login-form" onSubmit={handleSubmit}>
          <div className="login-field">
            <label htmlFor="officer-username">Username</label>
            <input
              id="officer-username"
              autoComplete="username"
              required
              value={username}
              onChange={(event) => setUsername(event.target.value)}
            />
          </div>
          <div className="login-field">
            <label htmlFor="officer-password">Password</label>
            <div className="password-input-wrap">
              <input
                id="officer-password"
                autoComplete="current-password"
                required
                type={passwordVisible ? 'text' : 'password'}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
              <button
                className="password-toggle"
                type="button"
                aria-label={passwordVisible ? 'Hide password' : 'Show password'}
                aria-pressed={passwordVisible}
                onClick={() => setPasswordVisible((visible) => !visible)}
              >
                {passwordVisible ? (
                  <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
                    <path d="M3 3l18 18M10.6 10.7a2 2 0 002.7 2.7" />
                    <path d="M9.9 5.2A10.7 10.7 0 0112 5c5.2 0 8.7 4.7 9.5 6-.3.5-1.3 1.9-3.2 3.2M6.2 6.3C3.9 7.7 2.8 9.7 2.5 11c.8 1.3 4.3 6 9.5 6 1 0 1.9-.2 2.7-.5" />
                  </svg>
                ) : (
                  <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
                    <path d="M2.5 12S6 5 12 5s9.5 7 9.5 7-3.5 7-9.5 7-9.5-7-9.5-7z" />
                    <circle cx="12" cy="12" r="3" />
                  </svg>
                )}
              </button>
            </div>
          </div>
          <div className="login-feedback">
            {error && (
              <p className="login-error" role="alert">
                <svg aria-hidden="true" viewBox="0 0 20 20" fill="none">
                  <circle cx="10" cy="10" r="8" />
                  <path d="M10 6v4.5M10 13.5h.01" />
                </svg>
                <span>{error}</span>
              </p>
            )}
          </div>
          <button
            className="button button-primary login-submit"
            type="submit"
            disabled={pending}
            aria-busy={pending}
          >
            {pending ? 'Signing in…' : 'Sign in'}
          </button>
          {showMailpitLink && (
            <a className="button button-secondary" href={mailpitUrl}>
              Open Mailpit inbox
            </a>
          )}
        </form>
      </section>
    </main>
  )
}
