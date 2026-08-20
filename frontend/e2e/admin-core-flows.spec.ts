import { test, expect } from "@playwright/test";
import { fillReliably, uniqueSuffix } from "./helpers";

/**
 * Flujo "golden path" de Director sobre datos reales — estudiante, acudiente,
 * vínculo entre ambos, evento y álbum públicos. Es exactamente el flujo que
 * la bitácora de la Fase 18 (`progress.md`) describe como validado a mano con
 * un navegador en cada fase, nunca committeado como test — este archivo
 * cierra ese pendiente. Corre contra el stack real de Docker, nunca mocks.
 */
const DIRECTOR_EMAIL = process.env.E2E_DIRECTOR_EMAIL ?? "director@happyface.internal";
const DIRECTOR_PASSWORD = process.env.E2E_DIRECTOR_PASSWORD ?? "CambiarAhora123!";

test("Director: crea estudiante y acudiente, los vincula, y crea evento y álbum públicos", async ({
  page,
}) => {
  test.setTimeout(60_000);

  const suffix = uniqueSuffix();
  const studentFirstName = `E2EEst${suffix}`;
  const guardianFirstName = `E2EAcu${suffix}`;
  const eventTitle = `E2E Evento ${suffix}`;
  const albumName = `E2E Álbum ${suffix}`;

  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), DIRECTOR_EMAIL);
  await fillReliably(page.getByLabel("Contraseña"), DIRECTOR_PASSWORD);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page).toHaveURL(/\/admin$/);

  // Crear estudiante — se captura la URL de detalle directo del redirect,
  // nunca buscándolo después en el listado paginado (Fase 23): con cientos
  // de estudiantes en la base de dev, uno recién creado puede no estar en
  // la primera página.
  await page.goto("/admin/estudiantes/nuevo", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Nombres"), studentFirstName);
  await fillReliably(page.getByLabel("Apellidos"), "Playwright");
  await fillReliably(page.getByLabel("Fecha de nacimiento"), "2022-03-10");
  await page.getByLabel("Sexo").selectOption("F");
  await page.getByRole("button", { name: "Crear estudiante" }).click();
  await expect(page).toHaveURL(/\/admin\/estudiantes\/\d+$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(studentFirstName);
  const studentUrl = page.url();

  // Crear acudiente
  await page.goto("/admin/acudientes/nuevo", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Nombres"), guardianFirstName);
  await fillReliably(page.getByLabel("Apellidos"), "Playwright");
  await fillReliably(page.getByLabel("Número de documento"), `E2E${suffix}`);
  await fillReliably(page.getByLabel("Correo electrónico"), `e2e-acu-${suffix}@example.internal`);
  await page.getByRole("button", { name: "Crear acudiente" }).click();
  await expect(page).toHaveURL(/\/admin\/acudientes\/\d+$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(guardianFirstName);

  // Vincular el acudiente al estudiante desde el detalle del estudiante
  await page.goto(studentUrl, { waitUntil: "networkidle" });
  const guardianSelect = page
    .locator("select")
    .filter({ has: page.locator("option", { hasText: "Seleccionar acudiente..." }) });
  await guardianSelect.selectOption({ label: `${guardianFirstName} Playwright (E2E${suffix})` });
  await page.getByRole("button", { name: "Vincular" }).click();
  const linkedGuardianRow = page.locator("li").filter({ hasText: guardianFirstName });
  await expect(linkedGuardianRow).toBeVisible();

  // Recargar y confirmar que el vínculo persiste en el backend, no solo en
  // el estado de React (mismo criterio de validación usado en cada fase).
  await page.reload();
  await expect(linkedGuardianRow).toBeVisible();

  // Crear un evento público — se captura la URL de detalle directo del
  // redirect (Fase 36: eventos ya paginan), mismo criterio que estudiante/
  // acudiente arriba: con muchos eventos, uno recién creado puede no estar
  // en la primera página del listado.
  await page.goto("/admin/eventos/nuevo", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Título"), eventTitle);
  await fillReliably(page.getByLabel("Fecha"), "2026-10-15");
  await page.getByLabel("Visibilidad").selectOption("PUBLICO");
  await page.getByRole("button", { name: "Crear evento" }).click();
  await expect(page).toHaveURL(/\/admin\/eventos\/\d+$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(eventTitle);

  // Crear un álbum público — la pantalla de galería vuelve a la página 1
  // después de crear (ver `/admin/galeria/page.tsx`), así que lo recién
  // creado siempre aparece ahí sin necesidad de buscar por página.
  await page.goto("/admin/galeria", { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "+ Nuevo álbum" }).click();
  await fillReliably(page.getByLabel("Nombre"), albumName);
  await page.getByLabel("Privacidad").selectOption("PUBLICO");
  await page.getByRole("button", { name: "Crear álbum" }).click();
  await expect(page.getByText(albumName)).toBeVisible();

  await page.reload();
  await expect(page.getByText(albumName)).toBeVisible();
});
