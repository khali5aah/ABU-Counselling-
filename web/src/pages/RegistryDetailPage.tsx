import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '../api/http'
import { getRegistry, updateRegistry, type RegistryRecord } from '../api/officer'
import { normalizeE164 } from '../lib/e164'

export function RegistryDetailPage() {
  const { registryId = '' } = useParams()
  const navigate = useNavigate()
  const [record, setRecord] = useState<RegistryRecord | null>(null)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    let active = true
    void getRegistry(registryId)
      .then((data) => {
        if (active) setRecord(data)
      })
      .catch((caught: unknown) => {
        if (caught instanceof ApiError && caught.status === 401) {
          navigate('/login', { replace: true })
        } else if (active) {
          setError(caught instanceof Error ? caught.message : 'Something went wrong. Please try again.')
        }
      })
    return () => {
      active = false
    }
  }, [navigate, registryId])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!record) return
    setSaving(true)
    setError('')
    try {
      const updated = await updateRegistry(record.registry_id, {
        full_name: record.full_name,
        student_id: record.student_id,
        phone_number: normalizeE164(record.phone_number),
        ec_name: record.ec_name,
        ec_phone_number: record.ec_phone_number
          ? normalizeE164(record.ec_phone_number)
          : null,
        account_expiry_date: record.account_expiry_date,
      })
      setRecord(updated)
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

  function setField<K extends keyof RegistryRecord>(field: K, value: RegistryRecord[K]) {
    setRecord((current) => current ? { ...current, [field]: value } : current)
  }

  return (
    <main className="page-shell">
      <section className="form-panel">
        <header className="brand-header">
          <h1>Registry details</h1>
          <a href="/registry">Back to search</a>
        </header>
        {record ? (
          <form onSubmit={handleSubmit}>
            <label>
              Full name
              <input value={record.full_name} onChange={(event) => setField('full_name', event.target.value)} />
            </label>
            <label>
              Student ID
              <input value={record.student_id} onChange={(event) => setField('student_id', event.target.value)} />
            </label>
            <label>
              Phone number
              <input value={record.phone_number} onChange={(event) => setField('phone_number', event.target.value)} />
            </label>
            <label>
              Emergency contact name
              <input value={record.ec_name ?? ''} onChange={(event) => setField('ec_name', event.target.value || null)} />
            </label>
            <label>
              Emergency contact phone
              <input value={record.ec_phone_number ?? ''} onChange={(event) => setField('ec_phone_number', event.target.value || null)} />
            </label>
            <label>
              Account expiry date
              <input
                type="date"
                min={new Date().toISOString().slice(0, 10)}
                value={record.account_expiry_date}
                onChange={(event) => setField('account_expiry_date', event.target.value)}
              />
            </label>
            {error && <p role="alert">{error}</p>}
            <button className="button button-primary" type="submit" disabled={saving}>
              {saving ? 'Saving…' : 'Save registry details'}
            </button>
          </form>
        ) : !error ? (
          <p>Loading registry details…</p>
        ) : (
          <p role="alert">{error}</p>
        )}
        {error && record && <p role="alert">{error}</p>}
        <a href="/logout">Log out</a>
      </section>
    </main>
  )
}
