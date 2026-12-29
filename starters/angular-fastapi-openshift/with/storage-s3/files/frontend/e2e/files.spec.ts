import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const code = process.env['ACCESS_CODE'] ?? '';

test('a person adds a file and gets the same one back', async ({ page }) => {
  await page.goto('/files');
  await page.getByLabel('Access code').fill(code);
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { name: 'Files' })).toBeVisible();

  const name = `report ${String(Date.now())} ${test.info().project.name}.pdf`;
  const buffer = Buffer.from(`%PDF-1.7 ${name}`);
  const opened = page.waitForEvent('filechooser');
  await page.getByRole('button', { name: 'Add a file' }).click();
  await (await opened).setFiles({ name, mimeType: 'application/pdf', buffer });

  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: `Download ${name}` }).click();
  const saved = await download;
  expect(saved.suggestedFilename()).toBe(name);
  expect(await readFile(await saved.path())).toEqual(buffer);

  const program = { name: 'program.pdf', mimeType: 'application/pdf', buffer: Buffer.from([0]) };
  await page.locator('input[type=file]').setInputFiles(program);
  await expect(page.getByText('program.pdf was not added: only PDF')).toBeVisible();

  const found = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  expect(found.violations).toEqual([]);
  const width = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect(width).toBeLessThanOrEqual(0);

  await page.getByRole('link', { name: 'Items' }).click();
  await expect(page.getByRole('heading', { name: 'Items' })).toBeVisible();
});
