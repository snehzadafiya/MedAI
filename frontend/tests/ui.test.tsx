import { afterEach, expect, it, vi } from "vitest";
import { render, screen, cleanup, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import Auth from "../src/pages/Auth";
import { Session } from "../src/context/session";
import { Answer } from "../src/components/Answer";
import { stream } from "../src/services/api";
import { group } from "../src/utils/history";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
it.each([true, false])(
  "validates account details, registration %s",
  (register) => {
    render(
      <MemoryRouter>
        <Session.Provider value={{} as any}>
          <Auth register={register} />
        </Session.Provider>
      </MemoryRouter>,
    );
    const email = screen.getByLabelText("Email address") as HTMLInputElement;
    fireEvent.change(email, { target: { value: "invalid" } });
    expect(email.checkValidity()).toBe(false);
    expect(
      screen
        .getByRole("link", { name: register ? "Log in" : "Create an account" })
        .getAttribute("href"),
    ).toBe(register ? "/login" : "/register");
    expect(!!screen.queryByLabelText("Full name")).toBe(register);
  },
);
it("renders tables without raw HTML or external images", () => {
  const { container } = render(
    <Answer
      fail={() => {}}
      m={{
        id: "123",
        role: "assistant",
        created_at: new Date().toISOString(),
        citations: [],
        content:
          "| A | B |\n|---|---|\n| 1 | 2 |\n\n<script>bad()</script>\n\n![bad](https://untrusted.invalid)",
      }}
    />,
  );
  expect(container.querySelectorAll("table")).toHaveLength(1);
  expect(container.querySelectorAll("script,img[alt=bad]")).toHaveLength(0);
});
it("reads split SSE frames", async () => {
  const chunks = [
    'data: {"type":"del',
    'ta","text":"હેલો"}\n\ndata: {"type":"done"}\n\n',
  ];
  vi.stubGlobal(
    "fetch",
    vi.fn(
      async () =>
        new Response(
          new ReadableStream({
            start(c) {
              chunks.forEach((s) => c.enqueue(new TextEncoder().encode(s)));
              c.close();
            },
          }),
        ),
    ),
  );
  const receive = vi.fn();
  await stream({}, new AbortController().signal, receive);
  expect(receive.mock.calls[0][0].text).toBe("હેલો");
  expect(receive).toHaveBeenCalledTimes(2);
});
it("groups history by local day", () =>
  expect(group(new Date().toISOString())).toBe("Today"));
