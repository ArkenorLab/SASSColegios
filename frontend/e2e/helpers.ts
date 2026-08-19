import { execSync } from "node:child_process";
import type { Locator } from "@playwright/test";

const BACKEND_CONTAINER = process.env.E2E_BACKEND_CONTAINER ?? "rag-backend-1";

/**
 * `React` hidrata cada formulario después del primer render de `next dev`;
 * si se llena un campo antes de que React conecte el `onChange`, el DOM
 * queda con el valor nativo pero el estado de React sigue vacío — y en
 * cuanto la hidratación reconcilia el input controlado, lo pisa de vuelta a
 * "" (encontrado originalmente en la Fase 11/13 con el login, mismo síntoma
 * en cualquier formulario). Una sola verificación inmediata después de
 * `fill()` no lo detecta porque el pisado ocurre un instante después, no
 * antes — hay que rellenar, esperar a que la hidratación ya haya pasado, y
 * confirmar que el valor sigue ahí; si no, reintentar. Compartido por todos
 * los specs (antes solo vivía en `auth.spec.ts`).
 */
export async function fillReliably(locator: Locator, value: string): Promise<void> {
  for (let attempt = 0; attempt < 10; attempt++) {
    await locator.fill(value);
    await locator.page().waitForTimeout(250);
    if ((await locator.inputValue()) === value) return;
  }
  throw new Error(`No se pudo escribir "${value}" de forma confiable (¿hidratación lenta?).`);
}

/**
 * El backend en dev nunca envía correos de verdad: los deja en sus propios
 * logs (`ConsoleEmailSender`, ver `app/infrastructure/email.py`), el mismo
 * mecanismo que ya usan los tests de backend (`caplog`) para extraer tokens
 * reales de activación/recuperación en vez de fabricar uno de prueba. Acá se
 * lee lo mismo desde fuera del proceso, vía `docker logs` del contenedor —
 * es exactamente lo que las validaciones manuales de cada fase venían
 * haciendo a mano contra el stack en Docker.
 */
export function extractTokenFromDevEmail(toEmail: string): string {
  const logs = execSync(`docker logs ${BACKEND_CONTAINER} --tail 3000`, {
    encoding: "utf-8",
  });
  const line = logs
    .split("\n")
    .filter((l) => l.includes("[DEV EMAIL]") && l.includes(`to=${toEmail}`))
    .at(-1);

  if (!line) {
    throw new Error(
      `No se encontró un correo de desarrollo para "${toEmail}" en los logs de ` +
        `"${BACKEND_CONTAINER}". ¿Está el stack levantado (docker compose ... up) y el ` +
        `contenedor del backend se llama distinto? Ajustá E2E_BACKEND_CONTAINER si es así.`,
    );
  }

  for (const marker of ["vence en 48 horas): ", "vence en 1 hora): "]) {
    if (line.includes(marker)) {
      return line.split(marker).at(-1)!.trim().replace(/['"]+$/, "");
    }
  }

  throw new Error(`No se pudo extraer el token del correo de desarrollo: ${line}`);
}

export function uniqueSuffix(): string {
  return `${Date.now()}${Math.floor(Math.random() * 1000)}`;
}
