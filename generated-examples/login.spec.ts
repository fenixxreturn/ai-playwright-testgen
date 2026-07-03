import { test, expect } from '@playwright/test';

test('login', async ({ page }) => {
  await page.goto('https://demo.example.com/login');
  await page.fill('#email', 'user@example.com');
  await page.fill('#password', 'correct-horse');
  await page.click('button[type=submit]');
  await expect(page).toHaveURL(/\/dashboard/);
});
