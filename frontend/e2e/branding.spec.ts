import { test, expect } from "@playwright/test";
import { fillReliably } from "./helpers";

/**
 * Fase 35: `primary_color`/`accent_color`/`font_family` ya no solo pintan el
 * sidebar de `AdminShell` — deben propagarse a `Button`/`Input`/`Select` de
 * toda la app vía las variables CSS `--tenant-primary`/`--tenant-accent`
 * (ver `components/ui.tsx`). Este test confirma la propagación con el color
 * de fondo REAL computado de un botón (no una captura de pantalla ni una
 * inspección visual), y deja a Happy Face exactamente como estaba antes de
 * correr (sin marca) — puede correrse repetidas veces sin acumular estado.
 */
const DIRECTOR_EMAIL = process.env.E2E_DIRECTOR_EMAIL ?? "director@happyface.internal";
const DIRECTOR_PASSWORD = process.env.E2E_DIRECTOR_PASSWORD ?? "CambiarAhora123!";

test("el color y la tipografía elegidos en /admin/marca se propagan a los botones de toda la app", async ({
  page,
}) => {
  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), DIRECTOR_EMAIL);
  await fillReliably(page.getByLabel("Contraseña"), DIRECTOR_PASSWORD);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page).toHaveURL(/\/admin$/);

  await page.goto("/admin/marca", { waitUntil: "networkidle" });
  await fillReliably(page.locator("input[placeholder='#148B83']"), "#8E44AD");
  await page.locator("select").selectOption({ label: "Poppins" });
  await page.getByRole("button", { name: "Guardar marca" }).click();
  // `handleSubmit` termina en `window.location.reload()` — una recarga real
  // de página (la URL no cambia), no una navegación de Next.js.
  await page.waitForLoadState("load");
  await page.waitForLoadState("networkidle");

  try {
    // El botón "Guardar marca" es un <Button variant="primary"> real: su
    // color de fondo computado debe ser el nuevo primario, no el turquí de
    // siempre — confirma que `ui.tsx` sigue `--tenant-primary` de verdad.
    const saveButton = page.getByRole("button", { name: "Guardar marca" });
    await expect(saveButton).toHaveCSS("background-color", "rgb(142, 68, 173)");

    const sidebarFontFamily = await page.evaluate(
      () => getComputedStyle(document.querySelector("aside")!).fontFamily,
    );
    expect(sidebarFontFamily.toLowerCase()).toContain("poppins");

    await page.goto("/admin", { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
    await expect(page.getByText("Estudiantes por estado")).toBeVisible();
  } finally {
    // Limpieza siempre corre, incluso si una aserción de arriba falla —
    // nunca dejar a Happy Face con marca de prueba puesta.
    await page.goto("/admin/marca", { waitUntil: "networkidle" });
    await fillReliably(page.locator("input[placeholder='#148B83']"), "");
    await page.locator("select").selectOption({ label: "Predeterminada (Happy Face)" });
    await page.getByRole("button", { name: "Guardar marca" }).click();
    await page.waitForLoadState("load");
    await expect(page.locator("input[placeholder='#148B83']")).toHaveValue("");
  }
});
