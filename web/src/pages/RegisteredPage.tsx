import { config } from '../config'

export function RegisteredPage() {
  return (
    <main className="page-shell registered-shell">
      <section className="form-panel registered-panel" aria-labelledby="page-title">
        <header className="registered-header">
          <div className="registered-app-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none">
              <rect x="6.5" y="2.75" width="11" height="18.5" rx="2.25" />
              <path d="M10 5.75h4M10.5 18.25h3" />
            </svg>
          </div>
          <p className="eyebrow">CHDC E-COUNSELLING</p>
          <h1 id="page-title">Get started</h1>
          <p className="registered-intro">
            Your registration is ready. Install the app and confirm your phone number within 7 days.
          </p>
          <a
            className="button button-primary registered-download"
            href={config.appDownloadUrl || '/downloads/chdc-e-counselling.apk'}
            download="chdc-e-counselling.apk"
          >
            <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
              <path d="M12 3.75v11.5m0 0l4-4m-4 4l-4-4M4.75 16.25v3A1.75 1.75 0 006.5 21h11a1.75 1.75 0 001.75-1.75v-3" />
            </svg>
            <span>Download Android app</span>
          </a>
          <p className="registered-download-note">Android APK · Use on your Android phone</p>
        </header>

        <section className="registered-steps" aria-labelledby="next-steps-title">
          <h2 id="next-steps-title">What to do next</h2>
          <ol>
            <li>
              <span aria-hidden="true">01</span>
              <div>
                <h3>Install the app</h3>
                <p>Download the Android app using the button above and open it on your phone.</p>
              </div>
            </li>
            <li>
              <span aria-hidden="true">02</span>
              <div>
                <h3>Confirm your number</h3>
                <p>Use the phone number registered for you by the counseling office.</p>
              </div>
            </li>
            <li>
              <span aria-hidden="true">03</span>
              <div>
                <h3>Create your sign-in</h3>
                <p>Choose your username and password in the app on your own phone.</p>
              </div>
            </li>
          </ol>
        </section>
        <p className="registered-expiry-note">
          Your registration link is available for 7 days. If you need help, contact the counseling office.
        </p>
      </section>
    </main>
  )
}
