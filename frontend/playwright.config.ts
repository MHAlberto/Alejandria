import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './tests',
  timeout: 120_000,
  expect: { timeout: 10_000 },
  use: { baseURL: process.env.ALEJANDRIA_TEST_URL || 'http://localhost:5173', trace: 'retain-on-failure',
    viewport: { width: 1440, height: 920 } },
});
