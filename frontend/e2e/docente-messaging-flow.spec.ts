import { test, expect, type Page } from "@playwright/test";
import { fillReliably, uniqueSuffix } from "./helpers";

/**
 * Mensajería más allá de Director↔Padre (Fase 41): Docente↔Padre,
 * Docente↔Estudiante. Usa las cuentas sembradas por `scripts/seed.py`
 * (`docente@happyface.internal` dicta Matemáticas a "Juan Pérez" en
 * "Jardín A" — mismo curso que usa `grading-flow.spec.ts` — y Juan Pérez
 * tiene tanto acudiente (`padre@happyface.internal`) como cuenta propia
 * (`estudiante@happyface.internal`, Fase 38) ya vinculados). Corre contra
 * el stack real de Docker.
 */
const DOCENTE_EMAIL = process.env.E2E_DOCENTE_EMAIL ?? "docente@happyface.internal";
const DOCENTE_PASSWORD = process.env.E2E_DOCENTE_PASSWORD ?? "CambiarAhora123!";
const PADRE_EMAIL = process.env.E2E_PADRE_EMAIL ?? "padre@happyface.internal";
const PADRE_PASSWORD = process.env.E2E_PADRE_PASSWORD ?? "CambiarAhora123!";
const ESTUDIANTE_EMAIL = process.env.E2E_ESTUDIANTE_EMAIL ?? "estudiante@happyface.internal";
const ESTUDIANTE_PASSWORD = process.env.E2E_ESTUDIANTE_PASSWORD ?? "CambiarAhora123!";

async function loginAs(page: Page, email: string, password: string): Promise<void> {
  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), email);
  await fillReliably(page.getByLabel("Contraseña"), password);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await page.waitForURL(/\/admin|\/portal|\/docente|\/estudiante|\/cambiar-contrasena/);
}

test("Docente le escribe al acudiente de un estudiante suyo, y el acudiente responde", async ({
  page,
}) => {
  test.setTimeout(60_000);
  const messageBody = `Mensaje Docente-Padre E2E ${uniqueSuffix()}`;
  const replyBody = `Respuesta E2E ${uniqueSuffix()}`;

  await loginAs(page, DOCENTE_EMAIL, DOCENTE_PASSWORD);
  await page.goto("/docente/mensajes", { waitUntil: "networkidle" });
  // La cuenta sembrada acumula una materia distinta por cada corrida de
  // `grading-flow.spec.ts`/`test_grading.py` a lo largo del proyecto —
  // cualquiera de esos botones abre la MISMA conversación DOCENTE_PADRE
  // (la relación es por persona, no por materia), así que `.first()` alcanza.
  await page.getByRole("button", { name: /Acudiente de Juan Pérez/ }).first().click();
  await fillReliably(page.getByPlaceholder("Escribe un mensaje..."), messageBody);
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText(messageBody)).toBeVisible();

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await loginAs(page, PADRE_EMAIL, PADRE_PASSWORD);
  await page.goto("/portal/mensajes", { waitUntil: "networkidle" });
  await page.getByText(DOCENTE_EMAIL, { exact: true }).click();
  await expect(page.getByText(messageBody)).toBeVisible();
  await fillReliably(page.getByPlaceholder("Escribe un mensaje..."), replyBody);
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText(replyBody)).toBeVisible();

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await loginAs(page, DOCENTE_EMAIL, DOCENTE_PASSWORD);
  await page.goto("/docente/mensajes", { waitUntil: "networkidle" });
  await page.getByText(PADRE_EMAIL, { exact: true }).click();
  await expect(page.getByText(replyBody)).toBeVisible();
});

test("Docente le escribe al propio estudiante, que puede responder", async ({ page }) => {
  test.setTimeout(60_000);
  const messageBody = `Mensaje Docente-Estudiante E2E ${uniqueSuffix()}`;

  await loginAs(page, DOCENTE_EMAIL, DOCENTE_PASSWORD);
  await page.goto("/docente/mensajes", { waitUntil: "networkidle" });
  await page.getByRole("button", { name: /^Juan Pérez/ }).first().click();
  await fillReliably(page.getByPlaceholder("Escribe un mensaje..."), messageBody);
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText(messageBody)).toBeVisible();

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await loginAs(page, ESTUDIANTE_EMAIL, ESTUDIANTE_PASSWORD);
  await page.goto("/estudiante/mensajes", { waitUntil: "networkidle" });
  await page.getByText(DOCENTE_EMAIL, { exact: true }).click();
  await expect(page.getByText(messageBody)).toBeVisible();
});
