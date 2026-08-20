import { test, expect, type Page } from "@playwright/test";
import { extractTokenFromDevEmail, fillReliably, uniqueSuffix } from "./helpers";

/**
 * Portal Estudiante (Fase 38): un Director invita a un estudiante desde su
 * ficha (mismo patrón que un Acudiente), el propio estudiante activa su
 * cuenta y ve exactamente su propia matrícula/notas/eventos/galería —
 * nunca el resto de la institución. Corre contra el stack real de Docker.
 */
const DIRECTOR_EMAIL = process.env.E2E_DIRECTOR_EMAIL ?? "director@happyface.internal";
const DIRECTOR_PASSWORD = process.env.E2E_DIRECTOR_PASSWORD ?? "CambiarAhora123!";
const ESTUDIANTE_EMAIL = process.env.E2E_ESTUDIANTE_EMAIL ?? "estudiante@happyface.internal";
const ESTUDIANTE_PASSWORD = process.env.E2E_ESTUDIANTE_PASSWORD ?? "CambiarAhora123!";

async function loginAs(page: Page, email: string, password: string): Promise<void> {
  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), email);
  await fillReliably(page.getByLabel("Contraseña"), password);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await page.waitForURL(/\/admin|\/portal|\/docente|\/estudiante|\/cambiar-contrasena/);
}

test("estudiante sembrado ve su propia matrícula, notas, eventos y galería", async ({ page }) => {
  await loginAs(page, ESTUDIANTE_EMAIL, ESTUDIANTE_PASSWORD);
  await expect(page).toHaveURL(/\/estudiante$/);
  await expect(page.getByRole("heading", { name: "Juan Pérez" })).toBeVisible();
  await expect(page.getByText("Matemáticas")).toBeVisible();

  await page.getByRole("link", { name: "Eventos" }).click();
  await expect(page).toHaveURL(/\/estudiante\/eventos$/);

  await page.getByRole("link", { name: "Galería" }).click();
  await expect(page).toHaveURL(/\/estudiante\/galeria$/);
});

test("Director invita a un estudiante nuevo, que activa su cuenta y ve solo lo suyo", async ({
  page,
}) => {
  test.setTimeout(60_000);
  const suffix = uniqueSuffix();
  const studentName = `E2EEstNuevo${suffix}`;
  const email = `e2e-estudiante-${suffix}@example.internal`;

  await loginAs(page, DIRECTOR_EMAIL, DIRECTOR_PASSWORD);
  await page.goto("/admin/estudiantes/nuevo", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Nombres"), studentName);
  await fillReliably(page.getByLabel("Apellidos"), "Playwright");
  await fillReliably(page.getByLabel("Fecha de nacimiento"), "2015-03-10");
  await page.getByLabel("Sexo").selectOption("M");
  await page.getByRole("button", { name: "Crear estudiante" }).click();
  await expect(page).toHaveURL(/\/admin\/estudiantes\/\d+$/);

  await fillReliably(page.getByLabel("Correo del estudiante"), email);
  await page.getByRole("button", { name: "Guardar correo" }).click();
  await expect(page.getByText("Correo guardado.")).toBeVisible();
  await page.getByRole("button", { name: "Enviar invitación" }).click();
  await expect(page.getByText(/Enlace de activación enviado/)).toBeVisible();

  const token = extractTokenFromDevEmail(email);
  await page.goto("/activar-cuenta", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Token de activación"), token);
  await fillReliably(page.getByLabel("Nueva contraseña"), "ClaveEstudianteE2E123!");
  await fillReliably(page.getByLabel("Confirmar contraseña"), "ClaveEstudianteE2E123!");
  await page.getByRole("button", { name: "Activar cuenta" }).click();
  await expect(page).toHaveURL(/\/login/);

  await loginAs(page, email, "ClaveEstudianteE2E123!");
  await expect(page).toHaveURL(/\/estudiante$/);
  await expect(page.getByRole("heading", { name: `${studentName} Playwright` })).toBeVisible();
  await expect(page.getByText("Sin matrícula registrada.")).toBeVisible();
});
