import { registerSW } from "virtual:pwa-register";

type PwaFailureType =
  | "PWA_REGISTRATION_FAILED"
  | "PWA_UPDATE_CHECK_FAILED"
  | "PWA_ACTIVATION_FAILED";

const reportFailure = (eventType: PwaFailureType, error: unknown) => {
  const message = (error instanceof Error ? error.message : String(error))
    .replace(/[\r\n]+/g, " ")
    .slice(0, 240);
  console.error(`[PWA] ${eventType}${message ? `: ${message}` : ""}`);
};

export function registerAppUpdate(isBlocked: () => boolean) {
  if (!import.meta.env.PROD || !("serviceWorker" in navigator)) return;

  let registration: ServiceWorkerRegistration | undefined;
  let updateServiceWorker: ((reloadPage?: boolean) => Promise<void>) | undefined;
  let pending = false;
  let checking = false;
  let reloading = false;
  let reloadPending = false;
  let hadController = Boolean(navigator.serviceWorker.controller);

  const reloadIfSafe = () => {
    if (!reloadPending || isBlocked() || reloading) return;
    reloadPending = false;
    reloading = true;
    window.location.reload();
  };

  const onControllerChange = () => {
    if (!hadController) {
      hadController = true;
      return;
    }
    reloadPending = true;
    reloadIfSafe();
  };

  const onServiceWorkerMessage = (event: MessageEvent) => {
    if (event.data?.type !== "AAMOD_SW_UPDATED") return;
    if (!hadController) return;
    reloadPending = true;
    reloadIfSafe();
  };

  const activateIfSafe = () => {
    if (!pending || isBlocked() || !updateServiceWorker) return;
    pending = false;
    void updateServiceWorker(true).catch((error) => {
      pending = true;
      reportFailure("PWA_ACTIVATION_FAILED", error);
    });
  };

  const checkForUpdate = () => {
    if (!registration || checking || document.visibilityState !== "visible") return;
    checking = true;
    void registration
      .update()
      .catch((error) => reportFailure("PWA_UPDATE_CHECK_FAILED", error))
      .finally(() => {
        checking = false;
        activateIfSafe();
        reloadIfSafe();
      });
  };

  navigator.serviceWorker.addEventListener("controllerchange", onControllerChange);
  navigator.serviceWorker.addEventListener("message", onServiceWorkerMessage);

  updateServiceWorker = registerSW({
    immediate: true,
    onRegisteredSW: (_swUrl, currentRegistration) => {
      registration = currentRegistration;
      checkForUpdate();
    },
    onRegisterError: (error) => reportFailure("PWA_REGISTRATION_FAILED", error),
    onNeedReload: () => {
      // Controller/message events own reloads so blocked forms can defer them safely.
    },
    onNeedRefresh: () => {
      pending = true;
      activateIfSafe();
    },
  });

  const onVisibilityChange = () => {
    if (document.visibilityState === "visible") {
      checkForUpdate();
      activateIfSafe();
      reloadIfSafe();
    }
  };
  const onPageShow = () => {
    checkForUpdate();
    activateIfSafe();
    reloadIfSafe();
  };
  const onScreenChange = () => {
    checkForUpdate();
    activateIfSafe();
    reloadIfSafe();
  };
  const onSafeToUpdate = () => {
    activateIfSafe();
    checkForUpdate();
    reloadIfSafe();
  };

  document.addEventListener("visibilitychange", onVisibilityChange);
  window.addEventListener("pageshow", onPageShow);
  window.addEventListener("screenchange", onScreenChange);
  window.addEventListener("ledger-mutation-complete", onSafeToUpdate);
  window.addEventListener("ledger-safe-to-update", onSafeToUpdate);

  return () => {
    navigator.serviceWorker.removeEventListener("controllerchange", onControllerChange);
    navigator.serviceWorker.removeEventListener("message", onServiceWorkerMessage);
    document.removeEventListener("visibilitychange", onVisibilityChange);
    window.removeEventListener("pageshow", onPageShow);
    window.removeEventListener("screenchange", onScreenChange);
    window.removeEventListener("ledger-mutation-complete", onSafeToUpdate);
    window.removeEventListener("ledger-safe-to-update", onSafeToUpdate);
  };
}
