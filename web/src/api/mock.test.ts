import { beforeEach, describe, expect, it } from 'vitest'
import { ApiError } from './http'
import {
  createRegistrationMock,
  loginOfficerMock,
  logoutOfficerMock,
  searchRegistrationsMock,
} from './mock'

describe('officer mock API', () => {
  beforeEach(async () => {
    await loginOfficerMock({ username: 'officer01', password: 'test-password' })
  })

  it('creates and searches a registration in memory', async () => {
    const result = await createRegistrationMock({
      full_name: 'Test Student',
      student_id: `TEST-${crypto.randomUUID()}`,
      phone_number: '08012345678',
      account_expiry_date: '2099-12-31',
      emergency_contact: null,
    })
    expect(result).toMatchObject({ welcome_message_sent: true })
    const search = await searchRegistrationsMock('Test Student')
    expect(search.results).toHaveLength(1)
    expect(search.results[0].phone_number).toBe('+2348012345678')
  })

  it('uses the fixed duplicate-claim response for a repeated phone number', async () => {
    const input = {
      full_name: 'Test Student',
      student_id: `TEST-${crypto.randomUUID()}`,
      phone_number: '08000000001',
      account_expiry_date: '2099-12-31',
      emergency_contact: null,
    }
    await createRegistrationMock(input)
    await expect(createRegistrationMock(input)).rejects.toMatchObject({
      status: 409,
      code: 'claim_already_waiting',
    } satisfies Partial<ApiError>)
  })

  it('clears mock officer access on logout', async () => {
    await logoutOfficerMock()
    await expect(searchRegistrationsMock('test')).rejects.toMatchObject({
      status: 401,
      code: 'unauthorized',
    })
  })
})
