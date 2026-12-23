export const config = {
  useMock: import.meta.env.VITE_USE_MOCK === 'true',
  appDownloadUrl: import.meta.env.VITE_APP_DOWNLOAD_URL ?? '',
  showMailpitLink:
    import.meta.env.DEV || import.meta.env.VITE_SHOW_MAILPIT_LINK === 'true',
  mailpitUrl:
    import.meta.env.VITE_MAILPIT_URL ??
    (import.meta.env.DEV ? 'http://127.0.0.1:8025/mails/' : '/mails/'),
} as const