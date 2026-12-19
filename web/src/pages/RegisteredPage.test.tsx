import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { RegisteredPage } from './RegisteredPage'

describe('RegisteredPage', () => {
  it('shows public install steps without personal registration data', () => {
    render(<RegisteredPage />)
    expect(screen.getByRole('heading', { name: 'Get started' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Download the app' })).not.toBeInTheDocument()
    expect(screen.queryByText(/phone number registered/i)).toBeInTheDocument()
    expect(screen.queryByText(/student id/i)).not.toBeInTheDocument()
  })
})
