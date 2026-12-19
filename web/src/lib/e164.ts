export function normalizeE164(value: string) {
  const compact = value.trim().replace(/[\s()-]/g, '')
  if (/^0[0-9]{10}$/.test(compact)) return `+234${compact.slice(1)}`
  if (/^\+[1-9][0-9]{7,14}$/.test(compact)) return compact
  throw new Error('Enter a valid phone number.')
}
