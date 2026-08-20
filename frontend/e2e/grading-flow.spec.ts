import { test, expect, type Page } from "@playwright/test";
import { fillReliably, uniqueSuffix } from "./helpers";

/**
 * Flujo completo de la Fase 34 (Materias/Profesores/Notas), encadenando las
 * tres cuentas reales en un solo test — igual que `portal-guardian-flow.spec.ts`
 * hizo para la Fase 18/28: Director crea una materia y asigna un Docente a
 * curso+materia → el Docente carga una nota real desde su portal → el Padre
 * la ve en el boletín de su hijo. Corre contra el stack real de Docker.
 *
 * Usa las cuentas Docente/Padre sembradas por `scripts/seed.py`
 * (`docente@happyface.internal`/`padre@happyface.internal`, vinculadas a
 * "Juan Pérez" en el curso "Jardín A" del año 2026) — el año/curso se elige
 * explícitamente por nombre en vez de confiar en el default de "año actual":
 * la base de dev acumula años académicos aleatorios de correr
 * `tests.factories.create_academic_year` cientos de veces a lo largo del
 * proyecto, y al menos uno perdió su flag `is_current` en el camino (ver
 * progress.md, Fase 34) — nunca pasa contra una institución real.
 */
const DIRECTOR_EMAIL = process.env.E2E_DIRECTOR_EMAIL ?? "director@happyface.internal";
const DIRECTOR_PASSWORD = process.env.E2E_DIRECTOR_PASSWORD ?? "CambiarAhora123!";
const DOCENTE_EMAIL = process.env.E2E_DOCENTE_EMAIL ?? "docente@happyface.internal";
const DOCENTE_PASSWORD = process.env.E2E_DOCENTE_PASSWORD ?? "CambiarAhora123!";
const PADRE_EMAIL = process.env.E2E_PADRE_EMAIL ?? "padre@happyface.internal";
const PADRE_PASSWORD = process.env.E2E_PADRE_PASSWORD ?? "CambiarAhora123!";

async function loginAs(page: Page, email: string, password: string): Promise<void> {
  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), email);
  await fillReliably(page.getByLabel("Contraseña"), password);
  await page.getByRole("button", { name: "Ingresar" }).click();
}

test("Director crea materia y asigna Docente, Docente califica, Padre ve la nota", async ({
  page,
}) => {
  test.setTimeout(60_000);
  const subjectName = `E2E-Ciencias-${uniqueSuffix()}`;

  await loginAs(page, DIRECTOR_EMAIL, DIRECTOR_PASSWORD);
  await expect(page).toHaveURL(/\/admin$/);

  await page.goto("/admin/materias", { waitUntil: "networkidle" });
  await fillReliably(page.getByPlaceholder("Nombre (ej. Matemáticas)"), subjectName);
  await page.getByRole("button", { name: "+ Crear materia" }).click();
  await expect(page.getByRole("cell", { name: subjectName })).toBeVisible();

  const yearSelect = page.locator("select").nth(0);
  await yearSelect.selectOption({ label: "2026" });
  const courseSelect = page.locator("select").nth(1);
  await courseSelect.selectOption({ label: "Jardín A" });

  const subjectSelect = page.locator("select[name='subject_id']");
  await subjectSelect.selectOption({ label: subjectName });
  const teacherSelect = page.locator("select[name='teacher_user_id']");
  await teacherSelect.selectOption({ label: DOCENTE_EMAIL });
  await page.getByRole("button", { name: "+ Asignar" }).click();
  const assignmentRow = page.locator("tr", { has: page.getByText(subjectName) });
  await expect(assignmentRow.getByText(DOCENTE_EMAIL)).toBeVisible();

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await loginAs(page, DOCENTE_EMAIL, DOCENTE_PASSWORD);
  await expect(page).toHaveURL(/\/docente$/);
  await expect(page.getByRole("heading", { name: "Mis cursos" })).toBeVisible();

  const assignmentSelect = page.locator("select").nth(0);
  const assignmentOption = assignmentSelect.locator("option", { hasText: subjectName });
  const assignmentLabel = await assignmentOption.textContent();
  await assignmentSelect.selectOption({ label: assignmentLabel ?? subjectName });
  const docenteYearSelect = page.locator("select").nth(1);
  await docenteYearSelect.selectOption({ label: "2026" });

  await expect(page.getByRole("cell", { name: /Juan/ })).toBeVisible({ timeout: 10000 });
  const row = page.locator("tr", { has: page.getByText("Juan Pérez") });
  await fillReliably(row.locator("input[type='number']"), "77.5");
  await fillReliably(row.getByPlaceholder("Comentario (opcional)"), "Validación E2E Fase 34");
  await row.getByRole("button", { name: "Guardar" }).click();
  await expect(row.getByText("Guardado")).toBeVisible();

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await loginAs(page, PADRE_EMAIL, PADRE_PASSWORD);
  await expect(page).toHaveURL(/\/portal$/);

  await page.getByText("Juan Pérez").click();
  await expect(page.getByRole("heading", { name: "Notas" })).toBeVisible();
  const scoreRow = page.locator("tr", { has: page.getByText(subjectName) });
  await expect(scoreRow.getByText("77.50")).toBeVisible();
  await expect(scoreRow.getByText("Validación E2E Fase 34")).toBeVisible();

  // La nota de muestra del propio seed (Matemáticas, Periodo 1) también
  // debe verse — confirma que el boletín lista varias materias, no solo la
  // que este test acaba de crear.
  await expect(page.getByRole("cell", { name: "Matemáticas" })).toBeVisible();
});
