import { test, expect } from "@playwright/test";
import { fillReliably, uniqueSuffix } from "./helpers";

/**
 * Super Admin de plataforma (Fase 33/40): registra una institución nueva
 * (nunca "happy-face" — editarla dejaría el nombre de la institución
 * sembrada en un estado raro para el resto de specs/demo), la edita desde
 * `/plataforma`, y confirma que la edición queda en la auditoría
 * cross-tenant. Corre contra el stack real de Docker.
 */
const SUPERADMIN_EMAIL = process.env.E2E_SUPERADMIN_EMAIL ?? "superadmin@happyface.internal";
const SUPERADMIN_PASSWORD = process.env.E2E_SUPERADMIN_PASSWORD ?? "CambiarAhora123!";

test("Super Admin edita una institución y ve el cambio en la auditoría de plataforma", async ({
  page,
}) => {
  test.setTimeout(60_000);
  const suffix = uniqueSuffix();
  const slug = `e2e-plataforma-${suffix}`;
  const originalName = `E2E Plataforma ${suffix}`;
  const editedName = `E2E Plataforma Editada ${suffix}`;

  await page.goto("/registro", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Nombre de la institución"), originalName);
  await fillReliably(page.getByLabel("Identificador (aparece en tu enlace de acceso)"), slug);
  await fillReliably(page.getByLabel("Correo del Director"), `director-${slug}@example.internal`);
  await page.getByRole("button", { name: "Registrar institución" }).click();
  await expect(page.getByRole("link", { name: "Ir a activar la cuenta" })).toBeVisible();

  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), SUPERADMIN_EMAIL);
  await fillReliably(page.getByLabel("Contraseña"), SUPERADMIN_PASSWORD);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page).toHaveURL(/\/plataforma$/);

  const row = page.locator("tr").filter({ hasText: `/g/${slug}` });
  await expect(row).toBeVisible();
  await row.getByRole("button", { name: "Editar" }).click();
  await fillReliably(row.locator("input"), editedName);
  await row.getByRole("button", { name: "Guardar" }).click();
  await expect(page.getByText(editedName)).toBeVisible();

  await page.goto("/plataforma/auditoria", { waitUntil: "networkidle" });
  await fillReliably(page.getByPlaceholder(/Filtrar por acción/), "institution_updated");
  await expect(page.getByText(editedName)).toBeVisible();
});
