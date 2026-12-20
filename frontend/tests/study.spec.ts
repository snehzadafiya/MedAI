import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("registration captures eligibility and chat routes automatically", async ({
  page,
}) => {
  await page.route("**/api/v1/auth/registration-options", (route) =>
    route.fulfill({ json: { study_available: true } }),
  );
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Study tester");
  await page.getByLabel("Email address").fill(randomUUID() + "@example.org");
  await page.locator("[name=password]").fill(randomUUID());
  await page.getByRole("checkbox").check();
  const signup = page.waitForRequest(
    (r) => r.url().endsWith("/auth/register") && r.method() === "POST",
  );
  await page.getByRole("button", { name: "Create account" }).click();
  expect((await signup).postDataJSON().study_eligible).toBe(true);
  await expect(page.locator(".ask-box")).toBeVisible();
  await expect(page.getByLabel("Model")).toHaveCount(0);
  await expect(page.getByText(/Gemini/)).toHaveCount(0);
  const field = page.getByLabel("Message", { exact: true });
  await field.fill("How do");
  await field.press("Shift+Enter");
  await field.pressSequentially("headaches occur?");
  await expect(field).toHaveValue("How do\nheadaches occur?");
  await field.fill("");
  await page.getByTitle("Switch to dark theme").click();
  await page.waitForTimeout(400);
  if (process.env.STUDY_SHOTS)
    await page.screenshot({ path: process.env.STUDY_SHOTS + "/desk6.png" });
  await page.setViewportSize({ width: 360, height: 780 });
  await expect(page.getByTitle("Open sidebar")).toBeVisible();
  await page.getByLabel("Answer language").selectOption("hi");
  if (process.env.STUDY_SHOTS)
    await page.screenshot({ path: process.env.STUDY_SHOTS + "/phone6.png" });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
  await field.fill("I cannot breathe");
  const sent = page.waitForRequest(
    (r) => r.url().endsWith("/chat/stream") && r.method() === "POST",
  );
  await field.press("Enter");
  expect((await sent).postDataJSON()).not.toHaveProperty("provider");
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
