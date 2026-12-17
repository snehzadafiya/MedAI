import axios from "axios";
const baseURL = "/api/v1";
export const api = axios.create({
  baseURL,
  timeout: 30000,
  headers: { "X-MedAI": "1" },
});
let token = "";
let pending: Promise<string> | null = null;
export function setToken(t: string) {
  token = t;
}
export function refresh(): Promise<string> {
  if (!pending)
    pending = axios
      .post(
        baseURL + "/auth/refresh",
        {},
        { headers: { "X-MedAI": "1" }, timeout: 12000 },
      )
      .then((r) => (token = r.data.access_token))
      .catch((e) => {
        token = "";
        window.dispatchEvent(new Event("expired"));
        throw e;
      })
      .finally(() => (pending = null));
  return pending!;
}
api.interceptors.request.use((c) => {
  if (token) c.headers.Authorization = "Bearer " + token;
  return c;
});
api.interceptors.response.use(
  (r) => r,
  async (e) => {
    const c = e.config;
    if (
      e.response?.status === 401 &&
      c &&
      !c.retried &&
      !c.url.startsWith("/auth/")
    ) {
      c.retried = true;
      await refresh();
      return api.request(c);
    }
    throw e;
  },
);
export function explain(e: unknown) {
  if (axios.isAxiosError(e)) {
    const detail = e.response?.data.detail;
    return typeof detail === "string"
      ? detail
      : e.response
        ? "Please check the submitted values."
        : "Cannot connect. Check the server and try again.";
  }
  return e instanceof Error ? e.message : "Please try again.";
}
export async function stream(
  body: object,
  signal: AbortSignal,
  receive: (data: any) => void,
) {
  const run = () =>
    fetch(baseURL + "/chat/stream", {
      method: "POST",
      body: JSON.stringify(body),
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      },
      signal,
    });
  let r = await run();
  if (r.status === 401) {
    await refresh();
    r = await run();
  }
  if (!r.ok || !r.body) {
    const d = await r.json().catch(() => ({}));
    throw Error(
      typeof d.detail === "string" ? d.detail : "Request failed. Please retry.",
    );
  }
  const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "",
    finished = false;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop()!;
    for (const line of lines)
      if (line.startsWith("data: ")) {
        const event = JSON.parse(line.slice(6));
        if (event.type === "error") throw Error(event.text);
        if (event.type === "done") finished = true;
        receive(event);
      }
  }
  if (!finished) throw Error("Response interrupted. Please retry.");
}
