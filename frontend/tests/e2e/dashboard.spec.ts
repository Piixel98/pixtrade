import { expect, test } from "@playwright/test";

test("dashboard loads and shows core operations", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Trading Operations" })).toBeVisible();
  await expect(page.getByTestId("candlestick-chart")).toBeVisible();
  await expect(page.getByRole("button", { name: "Toggle global kill switch" })).toBeVisible();
});

test("strategy form validates symbol format", async ({ page }) => {
  await page.goto("/");

  await page.getByLabel("Symbol").fill("EURUSD");
  await page.getByRole("button", { name: "Paper" }).click();

  await expect(page.getByText("Invalid")).toBeVisible();
});
