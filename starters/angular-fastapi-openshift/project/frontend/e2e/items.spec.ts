import AxeBuilder from '@axe-core/playwright';
import { Page, expect, test } from '@playwright/test';

const code = process.env['ACCESS_CODE'] ?? '';

/** Fail when the browser reports an error, whatever the screen looks like. */
function watch(page: Page): string[] {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('console', (line) => {
    // A refused request is one of the cases tested here.
    if (line.type() === 'error' && !line.text().includes('Failed to load resource')) {
      errors.push(line.text());
    }
  });
  return errors;
}

/** Check the screen against the accessibility rules of WCAG 2.1 AA. */
async function accessible(page: Page): Promise<void> {
  const found = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  expect(found.violations).toEqual([]);
}

test('a person signs in, adds an item and signs out', async ({ page }) => {
  const errors = watch(page);
  await page.goto('/items');
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible();
  await accessible(page);

  await page.getByLabel('Access code').fill('not the code');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByText('a valid token is required')).toBeVisible();

  await page.getByLabel('Access code').fill(code);
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { name: 'Items' })).toBeVisible();

  const name = `chair ${String(Date.now())} ${test.info().project.name}`;
  await page.getByLabel('Name').fill(name);
  await page.getByRole('button', { name: 'Add item' }).click();
  await expect(page.getByRole('cell', { name })).toBeVisible();
  await expect(page.getByLabel('Name')).toHaveValue('');
  await accessible(page);

  await page.getByLabel('Name').fill(name);
  await page.getByRole('button', { name: 'Add item' }).click();
  await expect(page.getByText('this name is taken')).toBeVisible();
  await expect(page.getByLabel('Name')).toHaveValue(name);

  const width = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect(width).toBeLessThanOrEqual(0);

  await page.getByRole('button', { name: 'Sign out' }).click();
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible();
  expect(errors).toEqual([]);
});
