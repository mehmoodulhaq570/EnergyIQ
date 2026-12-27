import { expect, test } from "@playwright/test";

test("analysis → dashboard → advisor", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));

  await page.goto("/");
  await expect(page.getByText("Server online")).toBeVisible();
  await page.getByRole("link", { name: "Start your analysis" }).click();

  await expect(page.getByRole("heading", { name: "Where is the property?" })).toBeVisible();
  await page.getByLabel("City", { exact: true }).selectOption("Multan");
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByRole("radio", { name: "House" }).click();
  await page.getByRole("button", { name: "Next" }).click();

  await page.getByRole("button", { name: "Next" }).click();
  await expect(page.getByText("Enter your bill amount.")).toBeVisible();
  await page.getByLabel("Bill amount (Rs.)").fill("18000");
  await page.getByLabel("Which month is this from?").selectOption({ label: "Jul" });
  await page.getByRole("button", { name: "Next" }).click();

  await page.getByRole("radio", { name: "Fastest payback" }).click();
  await page.getByRole("button", { name: "Run analysis" }).click();

  await expect(page).toHaveURL(/\/results\//);
  await expect(page.getByRole("heading", { name: "Recommended system" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Your bill, line by line" })).toBeVisible();
  // Nothing on the dashboard may make the page wider than the screen (it would scroll sideways on phones).
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.getByRole("button", { name: "Show as table" }).first().click();
  await expect(page.getByRole("table").first()).toBeVisible();

  await page.getByRole("link", { name: "Ask the advisor" }).click();
  await expect(page).toHaveURL(/\/advisor/);
  await page.getByRole("button", { name: "Why do I need this solar size?" }).click();
  await expect(page.getByText(/Answered by/)).toBeVisible({ timeout: 20_000 });

  await page.getByRole("button", { name: "Switch to Urdu" }).click();
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");

  expect(errors).toEqual([]);
});

test("unknown report shows a way back", async ({ page }) => {
  await page.goto("/results/does-not-exist");
  await expect(page.getByRole("link", { name: "Run an analysis" })).toBeVisible();
});
