/// <reference types="vite/client" />

interface ImportMetaEnv {
	readonly VITE_USE_MOCK?: string
	readonly VITE_APP_DOWNLOAD_URL?: string
	readonly VITE_SHOW_MAILPIT_LINK?: string
	readonly VITE_MAILPIT_URL?: string
}

interface ImportMeta {
	readonly env: ImportMetaEnv
}
