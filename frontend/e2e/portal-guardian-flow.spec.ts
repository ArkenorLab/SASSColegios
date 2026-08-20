import { test, expect } from "@playwright/test";
import { extractTokenFromDevEmail, fillReliably, uniqueSuffix } from "./helpers";

/**
 * Flujo completo de Acudiente sobre datos reales: el Director crea un
 * estudiante y un acudiente, los vincula y envía la invitación; el acudiente
 * activa su cuenta con el token real de los logs de desarrollo (nunca uno
 * fabricado), ve a su hijo vinculado, entra a su detalle, envía un mensaje
 * real a dirección y lo ve persistir. Mismo flujo que la bitácora de la
 * Fase 18 describe como validado a mano en cada fase, nunca committeado —
 * este archivo (junto a `admin-core-flows.spec.ts`) cierra ese pendiente.
 */
const DIRECTOR_EMAIL = process.env.E2E_DIRECTOR_EMAIL ?? "director@happyface.internal";
const DIRECTOR_PASSWORD = process.env.E2E_DIRECTOR_PASSWORD ?? "CambiarAhora123!";
const GUARDIAN_PASSWORD = "PlaywrightE2E123!";

test("Acudiente: activa su cuenta, ve a su hijo vinculado y envía un mensaje real", async ({
  page,
}) => {
  // Flujo largo (dos sesiones, varias navegaciones reales, un shell-out a
  // `docker logs`) — el timeout default de 30s de Playwright queda justo.
  test.setTimeout(90_000);

  const suffix = uniqueSuffix();
  const studentFirstName = `E2EEst${suffix}`;
  const guardianFirstName = `E2EAcu${suffix}`;
  const guardianEmail = `e2e-portal-${suffix}@example.internal`;
  const messageBody = `Mensaje real de prueba E2E ${suffix}`;

  // --- Como Director: crear estudiante + acudiente, vincular, invitar ---
  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), DIRECTOR_EMAIL);
  await fillReliably(page.getByLabel("Contraseña"), DIRECTOR_PASSWORD);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page).toHaveURL(/\/admin$/);

  await page.goto("/admin/estudiantes/nuevo", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Nombres"), studentFirstName);
  await fillReliably(page.getByLabel("Apellidos"), "Playwright");
  await fillReliably(page.getByLabel("Fecha de nacimiento"), "2022-03-10");
  await page.getByLabel("Sexo").selectOption("F");
  await page.getByRole("button", { name: "Crear estudiante" }).click();
  await expect(page).toHaveURL(/\/admin\/estudiantes\/\d+$/);
  const studentUrl = page.url();

  await page.goto("/admin/acudientes/nuevo", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Nombres"), guardianFirstName);
  await fillReliably(page.getByLabel("Apellidos"), "Playwright");
  await fillReliably(page.getByLabel("Número de documento"), `E2EP${suffix}`);
  await fillReliably(page.getByLabel("Correo electrónico"), guardianEmail);
  await page.getByRole("button", { name: "Crear acudiente" }).click();
  await expect(page).toHaveURL(/\/admin\/acudientes\/\d+$/);
  const guardianUrl = page.url();

  await page.goto(studentUrl, { waitUntil: "networkidle" });
  const guardianSelect = page
    .locator("select")
    .filter({ has: page.locator("option", { hasText: "Seleccionar acudiente..." }) });
  await guardianSelect.selectOption({ label: `${guardianFirstName} Playwright (E2EP${suffix})` });
  await page.getByRole("button", { name: "Vincular" }).click();
  await expect(page.locator("li").filter({ hasText: guardianFirstName })).toBeVisible();

  await page.goto(guardianUrl, { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "Enviar invitación" }).click();
  await expect(page.getByText("Enlace de activación enviado.")).toBeVisible();

  const activationToken = extractTokenFromDevEmail(guardianEmail);

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await expect(page).toHaveURL(/\/login$/);

  // --- Activar la cuenta con el token real ---
  await page.goto(`/activar-cuenta?token=${encodeURIComponent(activationToken)}`, {
    waitUntil: "networkidle",
  });
  await expect(page.getByLabel("Token de activación")).toHaveValue(activationToken);
  await fillReliably(page.getByLabel("Nueva contraseña"), GUARDIAN_PASSWORD);
  await fillReliably(page.getByLabel("Confirmar contraseña"), GUARDIAN_PASSWORD);
  await page.getByRole("button", { name: "Activar cuenta" }).click();
  await expect(page).toHaveURL(/\/login$/);

  // --- Como Acudiente: login real y ver al hijo vinculado ---
  await fillReliably(page.getByLabel("Correo electrónico"), guardianEmail);
  await fillReliably(page.getByLabel("Contraseña"), GUARDIAN_PASSWORD);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page).toHaveURL(/\/portal$/);
  await expect(page.getByText(studentFirstName)).toBeVisible();

  await page.getByText(studentFirstName).click();
  await expect(page).toHaveURL(/\/portal\/hijos\/\d+$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(studentFirstName);

  // --- Enviar un mensaje real a dirección y confirmar que persiste ---
  // Fase 41: la bandeja ahora puede tener más de una conversación, hay que
  // iniciarla/abrirla explícitamente en vez de que se auto-abra sola.
  await page.goto("/portal/mensajes", { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "Escribir a Dirección" }).click();
  await fillReliably(page.getByPlaceholder("Escribe un mensaje..."), messageBody);
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText(messageBody)).toBeVisible();

  await page.reload();
  await page.getByText("Dirección", { exact: true }).click();
  await expect(page.getByText(messageBody)).toBeVisible();
});
