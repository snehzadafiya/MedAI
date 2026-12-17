import { test, expect } from "@playwright/test";

test("visitors can switch sample answers and inspect the evidence", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Try an example" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("seven hours");
  await dialog.getByRole("button", { name: "Hand hygiene" }).click();
  await expect(dialog).toContainText("20 seconds");
  await dialog.locator("summary").click();
  await expect(dialog.getByRole("link", { name: /CDC/ })).toHaveAttribute(
    "href",
    /cdc.gov\/clean-hands/,
  );
  await page.keyboard.press("Escape");
  await expect(dialog).not.toBeVisible();
  await page.locator(".topic.stroke").click();
  await expect(dialog).toContainText("emergency services");
  await dialog.getByRole("link", { name: "Continue in chat" }).click();
  await expect(page).toHaveURL(/register/);
});
test("topic cards and navigation adapt to phone screens", async ({ page }) => {
  for (const width of [320, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 840 });
    await page.goto("/");
    await page.evaluate(() => document.fonts.ready);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
    await page.locator(".topic.sleep").click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Escape");
  }
  await page.getByRole("button", { name: /Find relevant evidence/ }).click();
  await expect(page.getByText(/compares the meaning/)).toBeVisible();
  await page.getByTitle("Switch to dark theme").click();
  await page.reload();
  await expect(page.locator("html")).toHaveClass(/dark/);
});
