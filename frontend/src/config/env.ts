// The only place that reads import.meta.env. Everything else imports `env`.
// VITE_* values are baked into the bundle at build time: never put secrets here.

declare global {
  interface ImportMetaEnv {
    /** API base URL. Unset: same origin `/api` (Vite proxy in dev, FastAPI in the image). */
    readonly VITE_API_URL?: string;
  }
}

export const env = {
  apiUrl: import.meta.env.VITE_API_URL ?? "/api",
  isDev: import.meta.env.DEV,
} as const;
