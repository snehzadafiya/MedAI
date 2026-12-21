// Keep refresh cookies first-party. Use direct requests for long streams and
// location-sensitive endpoints so Render sees the visitor's country.
export const split = location.hostname === "medai-snehzadafiya.netlify.app";
export const baseURL =
  (split ? "https://medai-snd2.onrender.com" : "") + "/api/v1";
export const unavailable =
  "MedAI is still connecting. Please try again shortly.";
type State = "online" | "connecting" | "offline";
let state: State = "online";
const listeners = new Set<() => void>();
export const snapshot = () => state;
export function subscribe(fn: () => void) {
  listeners.add(fn);
  return () => {
    listeners.delete(fn);
  };
}
function publish(next: State) {
  state = next;
  listeners.forEach((fn) => fn());
}
let checked = 0;
let current: Promise<void> | undefined;
export function invalidate() {
  checked = 0;
}

async function probe() {
  const deadline = Date.now() + 105000;
  const timer = setTimeout(() => publish("connecting"), 900);
  try {
    let attempt = 0;
    while (Date.now() < deadline) {
      try {
        const response = await fetch(baseURL + "/ready", {
          cache: "no-store",
          credentials: "omit",
          signal: AbortSignal.timeout(10000),
        });
        if (response.ok && (await response.json()).status === "ready") {
          checked = Date.now();
          publish("online");
          return;
        }
      } catch {
        /* Network, proxy HTML or a cold instance. */
      }
      await new Promise((resolve) =>
        setTimeout(resolve, Math.min(6000, 1000 * 2 ** attempt++)),
      );
    }
    publish("offline");
    throw new Error(unavailable);
  } finally {
    clearTimeout(timer);
  }
}

// One bounded attempt per visit or after idle, never a keep-alive loop.
export function ready() {
  if (!split || (checked && Date.now() - checked < 60000))
    return Promise.resolve();
  return (current ??= probe().finally(() => {
    current = undefined;
  }));
}
