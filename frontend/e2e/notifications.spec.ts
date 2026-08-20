import { test, expect, type Page } from "@playwright/test";
import { fillReliably, uniqueSuffix } from "./helpers";

/**
 * Notificaciones de negocio (Fase 39): un acudiente le escribe a dirección,
 * el Director ve el contador de no leídas subir en la campana y el mensaje
 * en la lista, y marcarlo como leído lo baja. Corre contra el stack real de
 * Docker, con las cuentas sembradas por `scripts/seed.py`.
 */
const DIRECTOR_EMAIL = process.env.E2E_DIRECTOR_EMAIL ?? "director@happyface.internal";
const DIRECTOR_PASSWORD = process.env.E2E_DIRECTOR_PASSWORD ?? "CambiarAhora123!";
const PADRE_EMAIL = process.env.E2E_PADRE_EMAIL ?? "padre@happyface.internal";
const PADRE_PASSWORD = process.env.E2E_PADRE_PASSWORD ?? "CambiarAhora123!";

async function loginAs(page: Page, email: string, password: string): Promise<void> {
  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), email);
  await fillReliably(page.getByLabel("Contraseña"), password);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await page.waitForURL(/\/admin|\/portal|\/docente|\/estudiante|\/cambiar-contrasena/);
}

test("el Director recibe y puede leer la notificación de un mensaje nuevo del acudiente", async ({
  page,
}) => {
  test.setTimeout(60_000);
  const messageBody = `Notificación E2E ${uniqueSuffix()}`;

  await loginAs(page, PADRE_EMAIL, PADRE_PASSWORD);
  await page.goto("/portal/mensajes", { waitUntil: "networkidle" });
  // Fase 41: la bandeja puede tener más de una conversación, hay que
  // abrir la de Dirección explícitamente (idempotente si ya existía).
  await page.getByRole("button", { name: "Escribir a Dirección" }).click();
  await fillReliably(page.getByPlaceholder("Escribe un mensaje..."), messageBody);
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText(messageBody)).toBeVisible();

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await expect(page).toHaveURL(/\/login$/);

  await loginAs(page, DIRECTOR_EMAIL, DIRECTOR_PASSWORD);
  const bell = page.getByRole("button", { name: "Notificaciones" });
  await expect(bell.locator("span")).toBeVisible();

  await bell.click();
  await expect(page.getByText("Tienes un mensaje nuevo.").first()).toBeVisible();

  // "Marcar todas como leídas" en vez de clickear una sola notificación: la
  // cuenta sembrada acumula notificaciones de corridas anteriores de este
  // mismo spec, así que solo un conteo de no leídas en 0 es una aserción
  // determinística — clickear "la" notificación de este test no lo sería.
  await page.getByRole("button", { name: "Marcar todas como leídas" }).click();
  await expect(bell.locator("span")).toHaveCount(0);
});
