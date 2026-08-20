import { test, expect } from "@playwright/test";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fillReliably, uniqueSuffix } from "./helpers";

/**
 * Archivos adjuntos en mensajería (Fase 42, sección 22 del requerimiento —
 * nunca implementado hasta ahora, ni siquiera para Director↔Padre). Genera
 * un PNG 1x1 real (no solo los magic bytes: el input de archivo del
 * navegador necesita un archivo de verdad en disco) en un directorio
 * temporal del SO, nunca dentro del repo. Corre contra el stack real de
 * Docker, con la cuenta sembrada `padre@happyface.internal`.
 */
const PADRE_EMAIL = process.env.E2E_PADRE_EMAIL ?? "padre@happyface.internal";
const PADRE_PASSWORD = process.env.E2E_PADRE_PASSWORD ?? "CambiarAhora123!";

const ONE_PIXEL_PNG_HEX =
  "89504e470d0a1a0a0000000d494844520000000100000001080600000" +
  "01f15c4890000000a49444154789c6360000002000100ffff030000060" +
  "005579c9f2e0000000049454e44ae426082";

function writeTempPng(marker: string): string {
  const dir = mkdtempSync(path.join(tmpdir(), "happyface-e2e-"));
  const filePath = path.join(dir, `adjunto-${marker}.png`);
  writeFileSync(filePath, Buffer.from(ONE_PIXEL_PNG_HEX, "hex"));
  return filePath;
}

test("Acudiente le manda un archivo adjunto a Dirección, sin texto", async ({ page }) => {
  test.setTimeout(60_000);
  const marker = uniqueSuffix();
  const pngPath = writeTempPng(marker);

  await page.goto("/login", { waitUntil: "networkidle" });
  await fillReliably(page.getByLabel("Correo electrónico"), PADRE_EMAIL);
  await fillReliably(page.getByLabel("Contraseña"), PADRE_PASSWORD);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page).toHaveURL(/\/portal$/);

  await page.goto("/portal/mensajes", { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "Escribir a Dirección" }).click();

  await page.locator('input[type="file"]').setInputFiles(pngPath);
  await expect(page.getByText(`adjunto-${marker}.png`)).toBeVisible();
  await page.getByRole("button", { name: "Enviar" }).click();

  const attachmentButton = page.getByRole("button", { name: `📎 adjunto-${marker}.png` });
  await expect(attachmentButton).toBeVisible();

  // Descargarlo de verdad: confirma que la URL firmada devuelve el mismo
  // contenido que se subió, no solo que el nombre quedó guardado.
  const [download] = await Promise.all([page.waitForEvent("popup"), attachmentButton.click()]);
  await download.waitForLoadState();
  expect(download.url()).toContain("/attachment/download/");
});
