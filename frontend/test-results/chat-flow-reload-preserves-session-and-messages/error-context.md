# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: chat-flow.spec.ts >> reload preserves session and messages
- Location: tests\e2e\chat-flow.spec.ts:13:1

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByText(/蛋白性质/)
Expected: visible
Timeout: 15000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" with timeout 15000ms
  - waiting for getByText(/蛋白性质/)

```

```yaml
- complementary:
  - heading "对话" [level=2]
  - button "+ 新建"
  - button "新对话"
  - button "新对话"
  - button "新对话"
  - button "新对话"
- main:
  - paragraph: 预测 MKLVTV
  - paragraph: "[错误: database is locked]"
  - 'textbox "试试: 预测序列 MKLVTV 的性质,或查询 UniProt P12345"'
  - button "发送" [disabled]
```

# Test source

```ts
  1  | import { test, expect } from "@playwright/test";
  2  | 
  3  | test("first conversation: send message, see tool call and result", async ({ page }) => {
  4  |   await page.goto("/");
  5  |   await expect(page.getByPlaceholder(/预测序列/)).toBeEnabled({ timeout: 10000 });
  6  |   await page.getByPlaceholder(/预测序列/).fill("预测 MKLVTV");
  7  |   await page.keyboard.press("Enter");
  8  |   await expect(page.getByText(/调用工具/)).toBeVisible({ timeout: 15000 });
  9  |   await expect(page.getByText(/蛋白性质/)).toBeVisible({ timeout: 15000 });
  10 |   await expect(page.getByText(/长度/)).toBeVisible();
  11 | });
  12 | 
  13 | test("reload preserves session and messages", async ({ page }) => {
  14 |   await page.goto("/");
  15 |   await page.getByPlaceholder(/预测序列/).fill("预测 MKLVTV");
  16 |   await page.keyboard.press("Enter");
> 17 |   await expect(page.getByText(/蛋白性质/)).toBeVisible({ timeout: 15000 });
     |                                        ^ Error: expect(locator).toBeVisible() failed
  18 | 
  19 |   await page.reload();
  20 |   await expect(page.locator("aside button").nth(1)).toBeVisible();
  21 |   await page.locator("aside button").nth(1).click();
  22 |   await expect(page.getByText(/蛋白性质/)).toBeVisible();
  23 | });
  24 | 
```