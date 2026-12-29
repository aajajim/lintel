import { defineConfig } from '@playwright/test';

/**
 * The tests use an application that already runs: `tools/deploy.py try` starts
 * them on an environment. Nothing here starts one.
 */
export default defineConfig({
  testDir: 'e2e',
  outputDir: '../var/e2e',
  forbidOnly: true,
  reporter: 'list',
  use: {
    baseURL: process.env['APP_ADDRESS'] ?? 'http://127.0.0.1:4200',
    ignoreHTTPSErrors: false,
    screenshot: 'only-on-failure',
    launchOptions: { executablePath: process.env['BROWSER_PATH'] || undefined },
  },
  projects: [
    { name: 'phone', use: { viewport: { width: 390, height: 844 } } },
    { name: 'laptop', use: { viewport: { width: 1366, height: 768 } } },
  ],
});
