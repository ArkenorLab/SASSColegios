import { defineConfig, devices } from "@playwright/test";

/**
 * Corre contra el stack real levantado con Docker Compose (NGINX +
 * frontend + backend + Postgres + Redis) — nunca contra `next dev` solo,
 * porque el login real necesita el backend detrás del mismo origen (ver
 * `lib/api.ts`). No hay `webServer` acá a propósito: levantar/bajar el
 * stack es responsabilidad de quien corre los tests (ver CONTRIBUTING.md).
 */
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  retries: 0,
  reporter: "list",
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:8080",
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
