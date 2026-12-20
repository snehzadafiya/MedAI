import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("eligible users can enable Gemini and view remaining requests on mobile", async ({
  page,
}) => {
  let enabled = false;
  await page.route("**/api/v1/providers", (route) =>
    route.fulfill({
      json: {
        study_available: true,
        study_enabled: enabled,
        quota: {
          remaining: 5,
          limit: 5,
          shared_available: true,
          resets_at: new Date(Date.now() + 3600000).toISOString(),
        },
        models: {
          library: "MedlinePlus",
          education: "Gemini · study guides",
          ...(enabled ? { study: "Gemini · live" } : {}),
        },
        default: enabled ? "study" : "education",
      },
    }),
  );
  await page.route("**/api/v1/study/consent", (route) => {
    enabled = route.request().method() === "POST";
    if (enabled)
      expect(route.request().postDataJSON()).toEqual({
        adult: true,
        professional: true,
        india: true,
      });
    return route.fulfill({ status: 204 });
  });
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Study tester");
  await page.getByLabel("Email address").fill(randomUUID() + "@example.org");
  await page.locator("[name=password]").fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByRole("button", { name: "Enable Gemini" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  if (process.env.STUDY_SHOTS)
    await page.screenshot({ path: process.env.STUDY_SHOTS + "/desktop.png" });
  await page.setViewportSize({ width: 360, height: 780 });
  await page.getByRole("button", { name: "Start using Gemini" }).click();
  expect(enabled).toBe(false);
  for (const checkbox of await page.getByRole("checkbox").all())
    await checkbox.check();
  await page.getByRole("button", { name: "Start using Gemini" }).click();
  await expect(page.getByLabel("Model")).toHaveValue("study");
  await page.reload();
  await expect(page.getByLabel("Model")).toHaveValue("study");
  await expect(page.getByText("5 / 5 Gemini requests left")).toBeVisible();
  if (process.env.STUDY_SHOTS)
    await page.screenshot({ path: process.env.STUDY_SHOTS + "/mobile.png" });
  await page.getByText("5 / 5 Gemini requests left").click();
  await page.getByRole("button", { name: "Turn off Gemini" }).click();
  await expect(page.getByLabel("Model")).toHaveValue("library");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
});
test("guest can search the public library", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Browse the free library").click();
  await page.getByLabel("Search topics").fill("migraine");
  await page
    .locator("summary")
    .filter({ hasText: /^Migraine$/ })
    .click();
  await expect(
    page.getByRole("link", { name: "Read on MedlinePlus" }).first(),
  ).toHaveAttribute("href", /medlineplus.gov\/migraine/);
});
