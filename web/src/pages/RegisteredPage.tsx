import { config } from '../config'

export function RegisteredPage() {
  return (
    <main className="page-shell">
      <section className="form-panel" aria-labelledby="page-title">
        <p className="eyebrow">CHDC E-COUNSELLING</p>
        <h1 id="page-title">Get started</h1>
        <p>Your registration is ready. Install the mobile app and confirm your phone number within 7 days.</p>
        <ol>
          <li>Install the CHDC E-Counselling mobile app.</li>
          <li>Open the app and confirm the phone number registered for you by the counseling office.</li>
          <li>Create your username and password on your own phone.</li>
        </ol>
        {config.appDownloadUrl && (
          <a className="button button-primary" href={config.appDownloadUrl}>
            Download the app
          </a>
        )}
      </section>
    </main>
  )
}
