import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.resetModules();
});

it("shares one cold start, recovers from gateway and network failures, then stops", async () => {
  vi.useFakeTimers();
  vi.stubGlobal("location", new URL("https://medai-snehzadafiya.netlify.app"));
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(new Response("Bad gateway", { status: 502 }))
    .mockRejectedValueOnce(new TypeError("offline"))
    .mockResolvedValue(new Response(JSON.stringify({ status: "ready" })));
  vi.stubGlobal("fetch", fetcher);
  const { ready, snapshot } = await import("../src/services/connection");
  const a = ready();
  expect(ready()).toBe(a);
  await vi.advanceTimersByTimeAsync(950);
  expect(snapshot()).toBe("connecting");
  await vi.advanceTimersByTimeAsync(2100);
  await a;
  expect(snapshot()).toBe("online");
  await ready();
  await vi.advanceTimersByTimeAsync(1200000);
  expect(fetcher).toHaveBeenCalledTimes(3);
});

it("bounds retries during outages and allows a manual retry", async () => {
  vi.useFakeTimers();
  vi.stubGlobal("location", new URL("https://medai-snehzadafiya.netlify.app"));
  const fetcher = vi.fn().mockResolvedValue({ ok: false, status: 503 });
  vi.stubGlobal("fetch", fetcher);
  const { ready, snapshot } = await import("../src/services/connection");
  const failed = expect(ready()).rejects.toThrow("connecting");
  await vi.advanceTimersByTimeAsync(125000);
  await failed;
  expect(snapshot()).toBe("offline");
  expect(fetcher.mock.calls.length).toBeLessThan(24);
  fetcher.mockResolvedValueOnce(
    new Response(JSON.stringify({ status: "ready" })),
  );
  await ready();
  expect(snapshot()).toBe("online");
});
