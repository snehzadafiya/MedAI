import { test, expect } from "@playwright/test";
import { randomUUID, randomBytes } from "node:crypto";
test("private study uses a pass file, persists selection and can be locked", async ({
  page,
}) => {
  let unlocked = false;
  await page.route("**/api/v1/providers", (route) =>
    route.fulfill({
      json: {
        private_study: true,
        models: {
          extractive: "Source excerpts",
          education: "Gemini · study guides",
          ...(unlocked ? { study: "Gemini · live" } : {}),
        },
        default: unlocked ? "study" : "education",
      },
    }),
  );
  await page.route("**/api/v1/study/unlock", (route) => {
    unlocked = true;
    return route.fulfill({ status: 204 });
  });
  await page.route("**/api/v1/study/lock", (route) => {
    unlocked = false;
    return route.fulfill({ status: 204 });
  });
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Private demo test");
  await page.getByLabel("Email address").fill(randomUUID() + "@example.org");
  await page.locator("[name=password]").fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByTitle("Unlock private Gemini").click();
  await expect(page.getByRole("dialog")).toBeVisible();
  if (process.env.STUDY_SHOTS)
    await page.screenshot({ path: process.env.STUDY_SHOTS + "/desktop.png" });
  await page.setViewportSize({ width: 360, height: 780 });
  if (process.env.STUDY_SHOTS)
    await page.screenshot({ path: process.env.STUDY_SHOTS + "/mobile.png" });
  await page
    .locator('input[type="file"]')
    .setInputFiles({
      name: "test.key",
      mimeType: "text/plain",
      buffer: Buffer.from(randomBytes(32).toString("base64url") + "="),
    });
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Enable live Gemini" }).click();
  await expect(page.getByLabel("Model")).toHaveValue("study");
  await page.reload();
  await expect(page.getByLabel("Model")).toHaveValue("study");
  await page.getByTitle("Lock private Gemini").click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Lock Gemini" })
    .click();
  await expect(page.getByLabel("Model")).toHaveValue("education");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
});
