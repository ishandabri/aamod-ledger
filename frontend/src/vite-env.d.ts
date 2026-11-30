/// <reference types="vite/client" />
/// <reference types="vite/client" />
declare module 'virtual:pwa-register' {
  export function registerSW(options?: {immediate?: boolean; onNeedRefresh?: () => void}): (reloadPage?: boolean) => Promise<void>;
}
