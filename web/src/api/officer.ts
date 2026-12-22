import { config } from '../config'
import {
  createRegistrationMock,
  getRegistryMock,
  isMockOfficerSignedIn,
  loginOfficerMock,
  logoutOfficerMock,
  searchRegistrationsMock,
  updateRegistryMock,
} from './mock'
import { request } from './http'

export interface EmergencyContactInput {
  name: string
  phone_number: string
  explained_to_student: true
}

export interface RegistrationInput {
  full_name: string
  student_id: string
  phone_number: string
  account_expiry_date: string
  emergency_contact: EmergencyContactInput | null
}

export interface RegistrationResult {
  registry_id: string
  welcome_message_sent: boolean
}

export interface RegistryRecord {
  registry_id: string
  full_name: string
  student_id: string
  phone_number: string
  ec_name: string | null
  ec_phone_number: string | null
  role: 'student'
  account_expiry_date: string
  registered_on: string
}

export interface OfficerLoginInput {
  username: string
  password: string
}

export function isOfficerSignedIn() {
  if (config.useMock) return isMockOfficerSignedIn()
  return typeof document !== 'undefined' && document.cookie
    .split('; ')
    .some((cookie) => cookie.startsWith('officer_csrf='))
}

export function clearOfficerCsrfCookie() {
  document.cookie = 'officer_csrf=; Max-Age=0; Path=/; SameSite=Strict'
}

export function loginOfficer(input: OfficerLoginInput) {
  return config.useMock
    ? loginOfficerMock(input)
    : request<{ account_type: 'officer'; csrf_token: string }>(
      'POST',
      '/officer/api/v1/auth/login/',
      input,
    )
}

export async function logoutOfficer() {
  try {
    if (config.useMock) await logoutOfficerMock()
    else await request<void>('POST', '/officer/api/v1/auth/logout/')
  } finally {
    if (!config.useMock) clearOfficerCsrfCookie()
  }
}

export function createRegistration(input: RegistrationInput) {
  return config.useMock
    ? createRegistrationMock(input)
    : request<RegistrationResult>('POST', '/officer/api/v1/registrations/', input)
}

export function searchRegistrations(query: string) {
  return config.useMock
    ? searchRegistrationsMock(query)
    : request<{ results: RegistryRecord[] }>(
      'POST',
      '/officer/api/v1/registrations/search/',
      { query },
    )
}

export function getRegistry(registryId: string) {
  return config.useMock
    ? getRegistryMock(registryId)
    : request<RegistryRecord>(
      'GET',
      `/officer/api/v1/registrations/${encodeURIComponent(registryId)}/`,
    )
}

export function updateRegistry(
  registryId: string,
  values: Partial<Omit<RegistryRecord, 'registry_id' | 'registered_on' | 'role'>>,
) {
  return config.useMock
    ? updateRegistryMock(registryId, values)
    : request<RegistryRecord>(
      'PATCH',
      `/officer/api/v1/registrations/${encodeURIComponent(registryId)}/`,
      values,
    )
}
