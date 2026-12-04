import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/browser",
  fullyParallel: false,
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:4173/energy-atlas/",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    launchOptions: process.env.EA_CHROMIUM ? { executablePath: process.env.EA_CHROMIUM } : {},
    ...(process.env.EA_LIVE && process.env.HTTPS_PROXY ?
      { proxy: { server: process.env.HTTPS_PROXY, bypass: "127.0.0.1,localhost" } } : {}),
  },
  webServer: {
    command: "python tests/browser/serve.py",
    url: "http://127.0.0.1:4173/energy-atlas/",
  },
});
