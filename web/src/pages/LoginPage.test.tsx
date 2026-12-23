import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { loginOfficer } from '../api/officer'
import { LoginPage } from './LoginPage'

vi.mock('../api/officer', () => ({
  loginOfficer: vi.fn(),
}))

describe('LoginPage', () => {
  beforeEach(() => vi.mocked(loginOfficer).mockReset())

  it('shows a direct Mailpit link only when enabled', () => {
    const { rerender } = render(
      <MemoryRouter initialEntries={['/login']}>
        <LoginPage />
      </MemoryRouter>,
    )

    expect(screen.queryByRole('link', { name: 'Open Mailpit inbox' })).toBeNull()

    rerender(
      <MemoryRouter initialEntries={['/login']}>
        <LoginPage showMailpitLink />
      </MemoryRouter>,
    )

    expect(screen.getByRole('link', { name: 'Open Mailpit inbox' })).toHaveAttribute(
      'href',
      '/mails/',
    )

    rerender(
      <MemoryRouter initialEntries={['/login']}>
        <LoginPage showMailpitLink mailpitUrl="http://127.0.0.1:8025/mails/" />
      </MemoryRouter>,
    )

    expect(screen.getByRole('link', { name: 'Open Mailpit inbox' })).toHaveAttribute(
      'href',
      'http://127.0.0.1:8025/mails/',
    )
  })

  it('toggles password visibility without submitting and preserves officer login', async () => {
    const user = userEvent.setup()
    vi.mocked(loginOfficer).mockResolvedValue({
      account_type: 'officer',
      csrf_token: 'csrf-token',
    })
    render(
      <MemoryRouter initialEntries={['/login']}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<p>Registration page</p>} />
        </Routes>
      </MemoryRouter>,
    )

    await user.type(screen.getByLabelText('Username'), 'staging-officer')
    const password = screen.getByLabelText('Password')
    await user.type(password, 'test-password')
    const showPassword = screen.getByRole('button', { name: 'Show password' })

    await user.click(showPassword)

    expect(password).toHaveAttribute('type', 'text')
    expect(screen.getByRole('button', { name: 'Hide password' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    expect(loginOfficer).not.toHaveBeenCalled()

    await user.click(screen.getByRole('button', { name: 'Hide password' }))
    expect(password).toHaveAttribute('type', 'password')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    await waitFor(() => {
      expect(loginOfficer).toHaveBeenCalledWith({
        username: 'staging-officer',
        password: 'test-password',
      })
    })
    expect(await screen.findByText('Registration page')).toBeInTheDocument()
  })
})
