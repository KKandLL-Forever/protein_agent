import { test, expect } from "@playwright/test";

test("first conversation: send message, see tool call and result", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByPlaceholder(/预测序列/)).toBeEnabled({ timeout: 10000 });
  await page.getByPlaceholder(/预测序列/).fill("预测 MKLVTV");
  await page.keyboard.press("Enter");
  await expect(page.getByText(/调用工具/)).toBeVisible({ timeout: 15000 });
  await expect(page.getByText(/蛋白性质/)).toBeVisible({ timeout: 15000 });
  await expect(page.getByText(/长度/)).toBeVisible();
});

test("reload preserves session and messages", async ({ page }) => {
  await page.goto("/");
  await page.getByPlaceholder(/预测序列/).fill("预测 MKLVTV");
  await page.keyboard.press("Enter");
  await expect(page.getByText(/蛋白性质/)).toBeVisible({ timeout: 15000 });

  await page.reload();
  await expect(page.locator("aside button").nth(1)).toBeVisible();
  await page.locator("aside button").nth(1).click();
  await expect(page.getByText(/蛋白性质/)).toBeVisible();
});
