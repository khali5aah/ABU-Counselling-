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
      <main className="page-shell">
        <section className="form-panel" aria-live="polite">
          <h1>Claims created</h1>
          {welcomeMessageSent ? (
            <p>Install the app within 7 days and confirm your number.</p>
          ) : (
            <p>Claims created. The welcome message could not be sent, so give the student the app link in person.</p>
          )}
        </section>
      </main>
    )
  }

  return (
    <main className="page-shell">
      <section className="form-panel" aria-labelledby="page-title">
        <header className="brand-header">
          <div className="brand-mark" aria-hidden="true">C</div>
          <div>
            <p className="eyebrow">CHDC OFFICER PORTAL</p>
            <h1 id="page-title">Register a student</h1>
          </div>
          <a className="button button-secondary" href="/logout">Log out</a>
        </header>

        <form onSubmit={handleSubmit} noValidate>
            <label>
              Full name
              <input
                autoComplete="off"
                required
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
              />
            </label>
            <label>
              Student ID
              <input
                autoComplete="off"
                required
                value={studentId}
                onChange={(event) => setStudentId(event.target.value)}
              />
            </label>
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
            <label>
              Account expiry date
              <input
                type="date"
                min={tomorrow()}
                required
                value={expiryDate}
                onChange={(event) => setExpiryDate(event.target.value)}
              />
            </label>

            <fieldset>
              <legend>Emergency contact (optional)</legend>
              <p>{CONTACT_EXPLANATION}</p>
              <label>
                <input
                  type="checkbox"
                  checked={hasContact}
                  onChange={(event) => setHasContact(event.target.checked)}
                />
                Explained to the student
              </label>
              <label>
                Contact name
                <input
                  autoComplete="off"
                  disabled={!hasContact}
                  required={hasContact}
                  value={contactName}
                  onChange={(event) => setContactName(event.target.value)}
                />
              </label>
              <label>
                Contact phone number
                <input
                  autoComplete="off"
                  inputMode="tel"
                  disabled={!hasContact}
                  required={hasContact}
                  value={contactPhone}
                  onChange={(event) => setContactPhone(event.target.value)}
                />
              </label>
            </fieldset>

            {error && <p role="alert">{error}</p>}
            <button className="button button-primary" type="submit" disabled={saving}>
              {saving ? 'Saving…' : 'Create claims'}
            </button>
        </form>
      </section>
      <nav aria-label="Officer navigation">
        <a href="/registry">Search registry</a>
      </nav>
    </main>
  )
}
