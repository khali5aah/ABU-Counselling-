import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { ApiError } from '../api/http'
import { createRegistration, type RegistrationInput } from '../api/officer'
import { normalizeE164 } from '../lib/e164'

const CONTACT_EXPLANATION =
  'If a committee override starts, a Student Affairs member will phone this person and tell them that you may be in crisis. They will not see what you wrote.'

function tomorrow() {
  const date = new Date()
  date.setDate(date.getDate() + 1)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

export function RegisterPage() {
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [studentId, setStudentId] = useState('')
  const [phoneNumber, setPhoneNumber] = useState('')
  const [expiryDate, setExpiryDate] = useState('')
  const [hasContact, setHasContact] = useState(false)
  const [contactName, setContactName] = useState('')
  const [contactPhone, setContactPhone] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [welcomeMessageSent, setWelcomeMessageSent] = useState<boolean | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setSaving(true)
    try {
      const input: RegistrationInput = {
        full_name: fullName.trim(),
        student_id: studentId.trim(),
        phone_number: normalizeE164(phoneNumber),
        account_expiry_date: expiryDate,
        emergency_contact: hasContact
          ? {
            name: contactName.trim(),
            phone_number: normalizeE164(contactPhone),
            explained_to_student: true,
          }
          : null,
      }
      const result = await createRegistration(input)
      setFullName('')
      setStudentId('')
      setPhoneNumber('')
      setExpiryDate('')
      setHasContact(false)
      setContactName('')
      setContactPhone('')
      setWelcomeMessageSent(result.welcome_message_sent)
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        navigate('/login', { replace: true })
      } else {
        setError(caught instanceof Error ? caught.message : 'Something went wrong. Please try again.')
      }
    } finally {
      setSaving(false)
    }
  }

  if (welcomeMessageSent !== null) {
    return (
      <main className="page-shell registration-shell">
        <section className="form-panel registration-panel registration-success" aria-live="polite">
          <div className="registration-success-mark" aria-hidden="true">
            {welcomeMessageSent ? '✓' : '!'}
          </div>
          <p className="eyebrow">CHDC OFFICER PORTAL</p>
          <h1>Claims created</h1>
          {welcomeMessageSent ? (
            <p className="registration-success-message">
              Install the app within 7 days and confirm your number.
            </p>
          ) : (
            <p className="registration-success-message">
              Claims created. The welcome message could not be sent, so give the student the app link in person.
            </p>
          )}
          <a className="button button-primary registration-success-action" href="/register">
            Register another student
          </a>
        </section>
      </main>
    )
  }

  return (
    <main className="page-shell registration-shell">
      <section className="form-panel registration-panel" aria-labelledby="page-title">
        <header className="registration-header">
          <div className="brand-mark" aria-hidden="true">C</div>
          <div className="registration-title">
            <p className="eyebrow">CHDC OFFICER PORTAL</p>
            <h1 id="page-title">Register a student</h1>
            <p>Enter the details verified during the in-person registration.</p>
          </div>
          <nav className="registration-header-actions" aria-label="Officer navigation">
            <a href="/registry">Search registry</a>
            <a className="button button-secondary registration-logout" href="/logout">Log out</a>
          </nav>
        </header>

        <form className="registration-form" onSubmit={handleSubmit} noValidate>
          <section className="registration-section" aria-labelledby="student-details-heading">
            <div className="registration-section-heading">
              <span aria-hidden="true">01</span>
              <div>
                <h2 id="student-details-heading">Student details</h2>
                <p>Use the information provided and confirmed by the student.</p>
              </div>
            </div>
            <div className="registration-fields-grid">
              <div className="registration-field">
                <label htmlFor="student-full-name">Full name</label>
                <input
                  id="student-full-name"
                  autoComplete="off"
                  required
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                />
              </div>
              <div className="registration-field">
                <label htmlFor="student-id">Student ID</label>
                <input
                  id="student-id"
                  autoComplete="off"
                  required
                  value={studentId}
                  onChange={(event) => setStudentId(event.target.value)}
                />
              </div>
              <div className="registration-field">
                <label htmlFor="student-phone">Phone number</label>
                <input
                  id="student-phone"
                  autoComplete="tel"
                  inputMode="tel"
                  required
                  value={phoneNumber}
                  onChange={(event) => setPhoneNumber(event.target.value)}
                />
                <small>Enter a Nigerian number such as 0801 234 5678.</small>
              </div>
              <div className="registration-field">
                <label htmlFor="account-expiry">Account expiry date</label>
                <input
                  id="account-expiry"
                  type="date"
                  min={tomorrow()}
                  required
                  value={expiryDate}
                  onChange={(event) => setExpiryDate(event.target.value)}
                />
              </div>
            </div>
          </section>

          <fieldset className="registration-contact">
            <legend>Emergency contact <span>Optional</span></legend>
            <p className="registration-contact-explanation">{CONTACT_EXPLANATION}</p>
            <label className="registration-checkbox">
              <input
                type="checkbox"
                checked={hasContact}
                onChange={(event) => setHasContact(event.target.checked)}
              />
              <span>Explained to the student</span>
            </label>
            <div className="registration-fields-grid registration-contact-fields">
              <div className="registration-field">
                <label htmlFor="contact-name">Contact name</label>
                <input
                  id="contact-name"
                  autoComplete="off"
                  disabled={!hasContact}
                  required={hasContact}
                  value={contactName}
                  onChange={(event) => setContactName(event.target.value)}
                />
              </div>
              <div className="registration-field">
                <label htmlFor="contact-phone">Contact phone number</label>
                <input
                  id="contact-phone"
                  autoComplete="off"
                  inputMode="tel"
                  disabled={!hasContact}
                  required={hasContact}
                  value={contactPhone}
                  onChange={(event) => setContactPhone(event.target.value)}
                />
              </div>
            </div>
          </fieldset>

          <div className="registration-feedback">
            {error && (
              <p className="registration-error" role="alert">
                <svg aria-hidden="true" viewBox="0 0 20 20" fill="none">
                  <circle cx="10" cy="10" r="8" />
                  <path d="M10 6v4.5M10 13.5h.01" />
                </svg>
                <span>{error}</span>
              </p>
            )}
          </div>
          <button
            className="button button-primary registration-submit"
            type="submit"
            disabled={saving}
            aria-busy={saving}
          >
            {saving ? 'Saving…' : 'Create claims'}
          </button>
        </form>
      </section>
    </main>
  )
}
