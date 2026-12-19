import { ApiError } from './http'
import type {
  OfficerLoginInput,
  RegistrationInput,
  RegistrationResult,
  RegistryRecord,
} from './officer'

let officerSignedIn = false
const records: RegistryRecord[] = []

const delay = (milliseconds: number) =>
  new Promise((resolve) => window.setTimeout(resolve, milliseconds))

function requireOfficer() {
  if (!officerSignedIn) {
    throw new ApiError(401, 'unauthorized', 'Authentication is required.')
  }
}

function normalizePhone(value: string) {
  const compact = value.trim().replace(/[\s()-]/g, '')
  if (/^0[0-9]{10}$/.test(compact)) return `+234${compact.slice(1)}`
  if (/^\+[1-9][0-9]{7,14}$/.test(compact)) return compact
  throw new ApiError(422, 'validation_error', 'Enter a valid phone number.')
}

export async function loginOfficerMock(input: OfficerLoginInput) {
  await delay(120)
  if (!input.username.trim() || !input.password) {
    throw new ApiError(401, 'invalid_credentials', 'Invalid username or password.')
  }
  officerSignedIn = true
  return { account_type: 'officer' as const, csrf_token: 'mock-csrf-token' }
}

export async function logoutOfficerMock() {
  await delay(50)
  officerSignedIn = false
}

export function isMockOfficerSignedIn() {
  return officerSignedIn
}

export async function createRegistrationMock(
  input: RegistrationInput,
): Promise<RegistrationResult> {
  await delay(120)
  requireOfficer()
  const phone = normalizePhone(input.phone_number)
  if (records.some((record) => record.phone_number === phone)) {
    throw new ApiError(
      409,
      'claim_already_waiting',
      'a claim of this type is already waiting for this number',
    )
  }
  if (input.emergency_contact) {
    normalizePhone(input.emergency_contact.phone_number)
    if (!input.emergency_contact.explained_to_student) {
      throw new ApiError(400, 'ec_not_explained', 'Explain the emergency contact to the student first.')
    }
  }
  if (new Date(input.account_expiry_date) <= new Date()) {
    throw new ApiError(422, 'validation_error', 'Choose a future expiry date.')
  }
  const registryId = crypto.randomUUID()
  records.push({
    registry_id: registryId,
    full_name: input.full_name.trim(),
    student_id: input.student_id.trim().toUpperCase(),
    phone_number: phone,
    ec_name: input.emergency_contact?.name.trim() ?? null,
    ec_phone_number: input.emergency_contact
      ? normalizePhone(input.emergency_contact.phone_number)
      : null,
    role: 'student',
    account_expiry_date: input.account_expiry_date,
    registered_on: new Date().toISOString().slice(0, 10),
  })
  return { registry_id: registryId, welcome_message_sent: true }
}

export async function searchRegistrationsMock(query: string) {
  await delay(80)
  requireOfficer()
  const normalized = query.trim().toLowerCase()
  return {
    results: records
      .filter((record) =>
        [record.full_name, record.student_id, record.phone_number]
          .some((value) => value?.toLowerCase().includes(normalized)),
      )
      .slice(0, 50),
  }
}

export async function getRegistryMock(registryId: string) {
  await delay(50)
  requireOfficer()
  const record = records.find((item) => item.registry_id === registryId)
  if (!record) throw new ApiError(422, 'validation_error', 'Registry record not found.')
  return { ...record }
}

export async function updateRegistryMock(
  registryId: string,
  values: Partial<Omit<RegistryRecord, 'registry_id' | 'registered_on' | 'role'>>,
) {
  await delay(80)
  requireOfficer()
  const record = records.find((item) => item.registry_id === registryId)
  if (!record) throw new ApiError(422, 'validation_error', 'Registry record not found.')
  if (values.phone_number) values.phone_number = normalizePhone(values.phone_number)
  if (values.ec_phone_number) values.ec_phone_number = normalizePhone(values.ec_phone_number)
  Object.assign(record, values)
  return { ...record }
}
