import type { ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { isOfficerSignedIn } from './api/officer'
import { config } from './config'
import { MockBanner } from './components/MockBanner'
import { LoginPage } from './pages/LoginPage'
import { LogoutPage } from './pages/LogoutPage'
import { RegisterPage } from './pages/RegisterPage'
import { RegistryDetailPage } from './pages/RegistryDetailPage'
import { RegistrySearchPage } from './pages/RegistrySearchPage'
import { RegisteredPage } from './pages/RegisteredPage'

function OfficerRoute({ children }: { children: ReactNode }) {
  return isOfficerSignedIn() ? <>{children}</> : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <>
      {config.useMock && <MockBanner />}
      <Routes>
        <Route
          path="/"
          element={<Navigate to={isOfficerSignedIn() ? '/register' : '/login'} replace />}
        />
        <Route
          path="/login"
          element={
            <LoginPage
              showMailpitLink={config.showMailpitLink}
              mailpitUrl={config.mailpitUrl}
            />
          }
        />
        <Route path="/logout" element={<OfficerRoute><LogoutPage /></OfficerRoute>} />
        <Route path="/register" element={<OfficerRoute><RegisterPage /></OfficerRoute>} />
        <Route path="/registry" element={<OfficerRoute><RegistrySearchPage /></OfficerRoute>} />
        <Route path="/registry/:registryId" element={<OfficerRoute><RegistryDetailPage /></OfficerRoute>} />
        <Route path="/registered" element={<RegisteredPage />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </>
  )
}
