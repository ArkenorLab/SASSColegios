import { test, expect } from "@playwright/test";
import { fillReliably, uniqueSuffix } from "./helpers";

/**
 * Matricular en un solo paso (pedido explícito del cliente): antes de esto,
 * matricular un estudiante nuevo sin acudiente todavía registrado obligaba
 * a tres viajes separados — crear estudiante, crear acudiente, volver a la
 * ficha del estudiante a vincularlos — antes de poder llegar a
 * `/admin/matriculas/nuevo`. Este spec cubre el camino que más se repite en
 * la práctica: estudiante y acudiente, los dos nuevos, matriculados juntos.
 */
const DIRECTOR_EMAIL = process.env.E2E_DIRECTOR_EMAIL ?? "director@happyface.internal";
const DIRECTOR_PASSWORD = process.env.E2E_DIRECTOR_PASSWORD ?? "CambiarAhora123!";

test("Matrícula en un solo paso: estudiante y acudiente nuevos, sin viajes separados", async ({
  page,
}) => {
  test.setTimeout(60_000);
  const suffix = uniqueSuffix();
  const studentFirstName = `E2EWizEst${suffix}`;
  const guardianFirstName = `E2EWizAcu${suffix}`;
  const year = 2000 + Math.floor(Math.random() * 8000);
  const courseName = `CursoE2E${suffix}`;

  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), DIRECTOR_EMAIL);
  await fillReliably(page.getByLabel("Contraseña"), DIRECTOR_PASSWORD);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page).toHaveURL(/\/admin$/);

  // Año/grado/curso reales vía API (`page.request` comparte la cookie de
  // sesión del browser context) — no es lo que este spec valida, hace
  // falta que exista para poder matricular.
  const yearResponse = await page.request.post("/api/v1/academic-years", {
    data: { year, start_date: `${year}-01-15`, end_date: `${year}-11-30` },
  });
  const yearBody = await yearResponse.json();
  const gradeResponse = await page.request.post("/api/v1/grades", {
    data: { name: `GradoE2E${suffix}`, order: 1 },
  });
  const gradeBody = await gradeResponse.json();
  await page.request.post("/api/v1/courses", {
    data: {
      grade_id: gradeBody.id,
      academic_year_id: yearBody.id,
      name: courseName,
      capacity: 20,
    },
  });

  await page.goto("/admin/matriculas/nuevo", { waitUntil: "networkidle" });

  // Estudiante nuevo
  await page.locator('label:has-text("Nuevo")').first().click();
  await fillReliably(page.getByLabel("Nombres").first(), studentFirstName);
  await fillReliably(page.getByLabel("Apellidos").first(), "Wizard");
  await fillReliably(page.getByLabel("Fecha de nacimiento"), "2021-05-10");
  await page.getByLabel("Sexo").selectOption("M");

  // Acudiente nuevo, en la misma pantalla — el punto central de este spec
  await page.locator('label:has-text("Nuevo")').nth(1).click();
  await fillReliably(page.getByLabel("Nombres").nth(1), guardianFirstName);
  await fillReliably(page.getByLabel("Apellidos").nth(1), "Wizard");
  await fillReliably(page.getByLabel("Número de documento").nth(1), `E2EWIZ${suffix}`);
  await page.getByLabel("Parentesco").selectOption("MADRE");

  await page.getByLabel("Año académico").selectOption({ label: String(year) });
  await page.getByLabel("Curso").selectOption({ label: courseName });

  await page.getByRole("button", { name: "Crear matrícula" }).click();
  await expect(page).toHaveURL(/\/admin\/matriculas\/\d+$/);

  const enrollmentUrl = page.url();
  const studentId = Number(
    (await page.getByText(/Estudiante #\d+/).innerText()).match(/\d+/)?.[0],
  );

  // Confirmar contra el backend real que el acudiente quedó vinculado — no
  // solo que la pantalla de la matrícula cargó.
  const guardiansResponse = await page.request.get(`/api/v1/students/${studentId}/guardians`);
  const guardians = await guardiansResponse.json();
  expect(guardians).toHaveLength(1);
  expect(guardians[0].guardian.first_name).toBe(guardianFirstName);
  expect(guardians[0].relationship_type).toBe("MADRE");

  // Recargar y confirmar que la matrícula persiste de verdad.
  await page.goto(enrollmentUrl, { waitUntil: "networkidle" });
  await expect(page.getByText(`Estudiante #${studentId}`)).toBeVisible();
});
