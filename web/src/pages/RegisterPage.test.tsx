import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createRegistration } from '../api/officer'
import { RegisterPage } from './RegisterPage'

vi.mock('../api/officer', () => ({
  createRegistration: vi.fn(),
}))

describe('RegisterPage', () => {
  beforeEach(() => vi.mocked(createRegistration).mockReset())

  it('keeps contact fields disabled until explained and submits normalized claims data', async () => {
    const user = userEvent.setup()
    vi.mocked(createRegistration).mockResolvedValue({
      registry_id: 'a4d5c338-6b59-43dc-91ae-550ae314e0b0',
      welcome_message_sent: true,
    })
    render(
      <MemoryRouter>
        <RegisterPage />
      </MemoryRouter>,
    )

    expect(screen.getByText(
      'If a committee override starts, a Student Affairs member will phone this person and tell them that you may be in crisis. They will not see what you wrote.',
    )).toBeInTheDocument()
    const contactName = screen.getByLabelText('Contact name')
    const contactPhone = screen.getByLabelText('Contact phone number')
    expect(contactName).toBeDisabled()
    expect(contactPhone).toBeDisabled()

    await user.click(screen.getByLabelText('Explained to the student'))
    await user.type(contactName, 'Test Contact')
    await user.type(contactPhone, '0808 765 4321')
    await user.type(screen.getByLabelText('Full name'), 'Test Student')
    await user.type(screen.getByLabelText('Student ID'), 'TEST001')
    await user.type(screen.getByLabelText('Phone number'), '0801 234 5678')
    fireEvent.change(screen.getByLabelText('Account expiry date'), {
      target: { value: '2099-12-31' },
    })
    await user.click(screen.getByRole('button', { name: 'Create claims' }))

    await waitFor(() => expect(createRegistration).toHaveBeenCalledWith({
      full_name: 'Test Student',
      student_id: 'TEST001',
      phone_number: '+2348012345678',
      account_expiry_date: '2099-12-31',
      emergency_contact: {
        name: 'Test Contact',
        phone_number: '+2348087654321',
        explained_to_student: true,
      },
    }))
    expect(await screen.findByRole('heading', { name: 'Claims created' })).toBeInTheDocument()
    expect(screen.getByText('Install the app within 7 days and confirm your number.')).toBeInTheDocument()
  })

  it('shows the in-person app-link instruction when the welcome message fails', async () => {
    vi.mocked(createRegistration).mockResolvedValue({
      registry_id: 'a4d5c338-6b59-43dc-91ae-550ae314e0b0',
      welcome_message_sent: false,
    })
    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <RegisterPage />
      </MemoryRouter>,
    )
    await user.type(screen.getByLabelText('Full name'), 'Test Student')
    await user.type(screen.getByLabelText('Student ID'), 'TEST002')
    await user.type(screen.getByLabelText('Phone number'), '0801 234 5678')
    fireEvent.change(screen.getByLabelText('Account expiry date'), {
      target: { value: '2099-12-31' },
    })
    await user.click(screen.getByRole('button', { name: 'Create claims' }))
    expect(await screen.findByText(
      'Claims created. The welcome message could not be sent, so give the student the app link in person.',
    )).toBeInTheDocument()
  })
})
