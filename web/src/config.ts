export const config = {
  useMock: import.meta.env.VITE_USE_MOCK === 'true',
  appDownloadUrl: import.meta.env.VITE_APP_DOWNLOAD_URL ?? '',
  showMailpitLink: import.meta.env.VITE_SHOW_MAILPIT_LINK === 'true',
} as const