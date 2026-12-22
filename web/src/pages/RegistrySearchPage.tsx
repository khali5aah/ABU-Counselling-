import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ApiError } from '../api/http'
import { searchRegistrations, type RegistryRecord } from '../api/officer'

export function RegistrySearchPage() {
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<RegistryRecord[]>([])
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setPending(true)
    try {
      const response = await searchRegistrations(query.trim())
      setResults(response.results)
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        navigate('/login', { replace: true })
      } else {
        setError(caught instanceof Error ? caught.message : 'Something went wrong. Please try again.')
      }
    } finally {
      setPending(false)
    }
  }

  return (
    <main className="page-shell">
      <section className="form-panel">
        <header className="brand-header">
          <h1>Search registry</h1>
          <a href="/register">New registration</a>
        </header>
        <form onSubmit={handleSubmit}>
          <label>
            Search name, student ID, or phone
            <input value={query} onChange={(event) => setQuery(event.target.value)} required />
          </label>
          {error && <p role="alert">{error}</p>}
          <button className="button button-primary" disabled={pending} type="submit">
            {pending ? 'Searching…' : 'Search'}
          </button>
        </form>
        <ul aria-label="Registry search results">
          {results.map((record) => (
            <li key={record.registry_id}>
              <Link to={`/registry/${encodeURIComponent(record.registry_id)}`}>
                {record.full_name} · {record.student_id}
              </Link>
            </li>
          ))}
        </ul>
        <a href="/logout">Log out</a>
      </section>
    </main>
  )
}
