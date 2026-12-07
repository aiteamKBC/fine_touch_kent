/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** 'true' / 'false': show the preview bar and trial labels (default: on in development). */
  readonly VITE_DEMO_MODE?: string
  /** Django admin URL for the preview bar's admin switch (default /admin/). */
  readonly VITE_ADMIN_URL?: string
}
