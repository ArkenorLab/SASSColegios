import { test, expect, type Page } from "@playwright/test";

/**
 * Flujo de autenticación real de extremo a extremo — contra el backend
 * real, no mocks. Usa la cuenta DIRECTOR del seed (`scripts/seed.py`); si
 * tu stack local ya corrió `python -m scripts.seed`, esto funciona sin
 * configuración adicional. Ver CONTRIBUTING.md para cómo levantar el
 * stack antes de correr `npm run test:e2e`.
 */
const DIRECTOR_EMAIL = process.env.E2E_DIRECTOR_EMAIL ?? "director@happyface.internal";
const DIRECTOR_PASSWORD = process.env.E2E_DIRECTOR_PASSWORD ?? "CambiarAhora123!";

/**
 * `React` hidrata el formulario después del primer render de `next dev`;
 * si se llena el campo antes de que React conecte el `onChange`, el DOM
 * queda con el valor nativo pero el estado de React sigue vacío — y en
 * cuanto la hidratación reconcilia el input controlado, lo pisa de vuelta
 * a "" (encontrado en la Fase 11 con el mismo síntoma: el submit mandaba
 * campos vacíos). Una sola verificación inmediata después de `fill()` no
 * lo detecta porque el pisado ocurre un instante después, no antes — hay
 * que rellenar, esperar a que la hidratación ya haya pasado, y confirmar
 * que el valor sigue ahí; si no, reintentar.
 */
async function fillReliably(locator: ReturnType<Page["getByLabel"]>, value: string): Promise<void> {
  for (let attempt = 0; attempt < 10; attempt++) {
    await locator.fill(value);
    await locator.page().waitForTimeout(250);
    if ((await locator.inputValue()) === value) return;
  }
  throw new Error(`No se pudo escribir "${value}" de forma confiable (¿hidratación lenta?).`);
}

async function loginAs(page: Page, email: string, password: string): Promise<void> {
  await page.goto("/login", { waitUntil: "networkidle" });

  await fillReliably(page.getByLabel("Correo electrónico"), email);
  await fillReliably(page.getByLabel("Contraseña"), password);

  await page.getByRole("button", { name: "Ingresar" }).click();
}

test("la landing muestra el hero y el enlace de login", async ({ page }) => {
  await page.goto("/");

  await expect(page).toHaveTitle("Happy Face");
  await expect(page.getByRole("link", { name: "Iniciar sesión" })).toBeVisible();
});

test("la política de privacidad es accesible desde el pie de la landing", async ({ page }) => {
  await page.goto("/");

  await page.getByRole("link", { name: /Política de tratamiento de datos/ }).click();

  await expect(page).toHaveURL(/\/privacidad$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(
    "Política de tratamiento de datos personales",
  );
});

test("un correo inexistente muestra el error genérico del backend, no una pista", async ({
  page,
}) => {
  await loginAs(page, "no-existe@happyface.internal", "cualquier-cosa");

  // `getByRole("alert")` también resuelve el `__next-route-announcer__` que
  // Next.js siempre deja en el DOM — hay que apuntar al <p> del formulario.
  await expect(page.locator("p[role='alert']")).toContainText(
    "Correo o contraseña incorrectos",
  );
  await expect(page).toHaveURL(/\/login$/);
});

test("visitar /admin sin sesión redirige a /login", async ({ page }) => {
  await page.goto("/admin");

  await expect(page).toHaveURL(/\/login$/);
});

test("login correcto redirige a /admin, persiste al recargar y el logout lo revierte", async ({
  page,
}) => {
  await loginAs(page, DIRECTOR_EMAIL, DIRECTOR_PASSWORD);

  await expect(page).toHaveURL(/\/admin$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(DIRECTOR_EMAIL);

  // La sesión vive en una cookie httpOnly del backend, no en localStorage —
  // recargar la página debe seguir autenticado sin volver a loguearse.
  await page.reload();
  await expect(page).toHaveURL(/\/admin$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(DIRECTOR_EMAIL);

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await expect(page).toHaveURL(/\/login$/);

  // Sin sesión, /admin vuelve a redirigir.
  await page.goto("/admin");
  await expect(page).toHaveURL(/\/login$/);
});
