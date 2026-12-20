import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("registration, citations, history, export, settings and login", async ({
  page,
}) => {
  const email = randomUUID() + "@example.org",
    password = randomUUID();
  await page.goto("/");
  await page.getByRole("link", { name: "Start chatting" }).click();
  await page.getByLabel("Full name").fill("Test Reader");
  await page.getByLabel("Email address").fill(email);
  await page.locator("[name=password]").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByText("What would you like to know?")).toBeVisible();
  await expect(page.getByLabel("Model")).toHaveCount(0);
  await page.getByRole("button", { name: "Browse health questions" }).click();
  await page.getByLabel("Search health library").fill("dengue");
  await page
    .getByRole("button", { name: /How does dengue spread/ })
    .click({ timeout: 60000 });
  await expect(page.locator(".ref strong")).toContainText("Health Guide", {
    timeout: 60000,
  });
  await page.reload();
  await expect(page.locator(".ref a")).toHaveAttribute(
    "href",
    "https://www.cdc.gov/dengue/about/index.html",
  );
  await page.getByRole("button", { name: "New chat" }).click();
  await page
    .getByRole("button", { name: "How much sleep do adults need?" })
    .click();
  await expect(page.locator(".ref strong")).toContainText("Health Basics", {
    timeout: 60000,
  });
  await page.getByRole("button", { name: "Read source 1" }).click();
  await expect(page.locator(".ref p")).toBeVisible();
  await page.locator(".ref summary").click();
  await page.keyboard.press("Control+k");
  await expect(page.getByPlaceholder("Search chats")).toBeFocused();
  await page.getByTitle("Helpful", { exact: true }).click();
  await expect(page.getByTitle("Helpful", { exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await page.reload();
  await expect(page.locator(".ref")).toBeVisible();
  if (process.env.CAPTURE)
    await page.screenshot({ path: "../docs/screenshots/chat.png" });
  await page.getByTitle("Regenerate").click();
  await expect(page.getByTitle("Regenerate")).toBeVisible();
  await page.getByTitle("Export", { exact: true }).click();
  const download = page.waitForEvent("download");
  await page.getByText("Export Markdown").click();
  expect((await download).suggestedFilename()).toContain(".md");

  await page.getByTitle("Rename").first().click();
  await page.getByLabel("Conversation title").fill("Sleep notes");
  await page.getByRole("button", { name: "Save title" }).click();
  await expect(page.locator(".toolbar")).toContainText("Sleep notes");
  await page.getByRole("button", { name: "New chat" }).click();
  await expect(page.locator(".welcome")).toBeVisible();
  await page.getByPlaceholder("Search chats").fill("Sleep notes");
  await page.getByRole("button", { name: "Sleep notes", exact: true }).click();
  await expect(page.locator(".ref")).toBeVisible();

  await page.getByTitle("Delete", { exact: true }).first().click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Delete" })
    .click();
  await expect(page.locator(".welcome")).toBeVisible();
  await page.getByText("Test Reader").click();
  await page.getByText("Settings", { exact: true }).click();
  await page.getByRole("button", { name: /AI and privacy/ }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByLabel("Preferred answer language").selectOption("hi");
  await page.getByText("Save profile").click();
  await expect(page.getByText("Profile saved")).toBeVisible();
  await page.getByText("Back to chat").click();
  await page.getByText("Test Reader").click();
  await page.getByRole("button", { name: "Log out" }).click();
  await page.getByLabel("Email address").fill(email);
  await page.locator("[name=password]").fill(password);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.locator(".welcome")).toBeVisible();
});
test("phone layout, navigation and medical safety", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByTitle("Menu").click();
  await page.locator("nav").getByText("Safety").click();
  await expect(page).toHaveURL(/#safety/);
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Mobile Reader");
  await page.getByLabel("Email address").fill(randomUUID() + "@example.org");
  await page.locator("[name=password]").fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByLabel("Message", { exact: true }).fill("I cannot breathe");
  await page.getByTitle("Send").click();
  await expect(page.locator(".answer")).toContainText("emergency");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.getByTitle("Open sidebar").click();
  await expect(page.getByRole("button", { name: "New chat" })).toBeVisible();
});
