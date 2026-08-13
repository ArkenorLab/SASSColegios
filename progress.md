# Progreso — UI completa (Fase 18)

Este documento registra el trabajo de construir las pantallas que faltaban
(panel de Director y portal de Acudiente), pedido explícitamente después de
cerrar las 17 fases del roadmap original de FASE 0. No reemplaza a
ARCHITECTURE.md/CHANGELOG.md — es la bitácora de trabajo de esta fase
específica, más fácil de mantener al día mientras está en progreso.

## Por qué esta fase existe

Al cerrar la Fase 17, quedó documentado (ver la nota en el roadmap de
ARCHITECTURE.md) que **toda la funcionalidad de negocio ya existía y estaba
probada en la API**, pero el panel de administración (`/admin`) y el portal
de acudientes (`/portal`) eran solo pantallas de bienvenida — placeholders
deliberados, porque el roadmap original de FASE 0 nunca reservó una fase
para esa UI, solo para la landing pública (Fase 11). Esta fase la construye.

## Sistema de diseño

Colores pedidos por el negocio (colores de la guardería): **amarillo, rojo,
azul turquí y blanco**. Definidos como tokens de Tailwind v4 en
`app/globals.css` (`@theme`):

- `--color-brand-yellow` — acentos, estados positivos/destacados.
- `--color-brand-red` — acciones destructivas, alertas, estados de mora.
- `--color-brand-turquoise` — color primario (navegación, botones
  principales, enlaces).
- Blanco como fondo base; grises neutros para texto secundario y bordes
  (el blanco solo no alcanza para jerarquía visual/contraste accesible).

## Alcance

**Panel Director (`/admin`)**: dashboard con indicadores reales, CRUD de
estudiantes, acudientes (con vínculo a estudiantes), estructura académica
(años/periodos/grados/cursos), matrículas, cartera/pagos, boletines,
eventos, mensajería, galería.

**Portal Acudiente (`/portal`)**: sus hijos vinculados, detalle por hijo
(matrícula, estado de cuenta, boletines), mensajería con dirección,
eventos visibles, galería visible.

**Fuera de alcance de esta fase** (ver también API.md, nota de la sección
"Grupos de endpoints planeados"): gestión de usuarios/roles/permisos y
visor de auditoría — no existe el endpoint en el backend todavía, así que
tampoco hay pantalla. Sigue siendo un hueco operativo real, documentado,
no resuelto aquí.

## Bitácora

| Fecha | Qué se hizo |
|---|---|
| 2026-08-13 | Arranque de la fase: rama `feature/fase-18-ui-completa`, este documento, sistema de diseño. |
| 2026-08-13 | `lib/api.ts` extendido con funciones tipadas para los 10 dominios (estudiantes, acudientes, académico, matrículas, cartera, boletines, dashboard, eventos, mensajería, galería). Componentes compartidos (`components/ui.tsx`, `AdminShell`, `PortalShell`, `ConversationThread`, `MediaGrid`). |
| 2026-08-13 | Las 10 pantallas del panel Director y las 5 del portal de Acudiente construidas, con `lint`/`type-check`/`build` limpios en cada checkpoint. |
| 2026-08-13 | Validación en navegador real (Playwright) contra el stack en Docker: flujo completo de Director (crear estudiante → crear acudiente → vincular → crear evento público → crear álbum) verificado con inspección de red (`POST` con `201` reales, no solo que la pantalla "se veía bien"); flujo completo de Acudiente (activar cuenta real vía token de los logs de desarrollo → ver hijo vinculado → ver su detalle → enviar un mensaje real y verlo aparecer → eventos/galería visibles) contra una cuenta recién vinculada de verdad, no una ya armada de antes. Capturas de pantalla confirman la paleta de colores (turquí/amarillo/rojo/blanco) aplicada consistentemente. |

## Hallazgo durante la validación (no bloqueante)

El CSP agregado en la Fase 14 no incluye `'unsafe-eval'`, y el modo
desarrollo de React (`next dev`) lo necesita para reconstruir call stacks de
depuración — aparece como "1 Issue" en el overlay de Next.js y como
`console.error` repetidos, pero **no afecta ninguna funcionalidad** (los
flujos completos de creación/vinculación/mensajería probados arriba
funcionan igual con ese mensaje presente), y React mismo aclara que nunca
usa `eval()` en producción. Documentado en el comentario de la CSP en
`infra/nginx/nginx.conf` — no se agrega `'unsafe-eval'` solo para silenciar
ruido de consola en dev, porque ampliaría la superficie de XSS del build de
producción real.

## Estado por pantalla

_Se completa a medida que cada pantalla queda construida y probada — no se
marca "hecho" solo por haber escrito el código, sino después de probarlo
contra el backend real (lint/type-check/build limpios como mínimo; en un
navegador real cuando el flujo lo justifica)._

### Panel Director

- [x] Dashboard
- [x] Estudiantes
- [x] Acudientes
- [x] Académico (años/periodos/grados/cursos)
- [x] Matrículas
- [x] Cartera/Pagos
- [x] Boletines
- [x] Eventos
- [x] Mensajería
- [x] Galería

### Portal Acudiente

- [x] Mis hijos
- [x] Detalle de hijo (matrícula/cartera/boletines)
- [x] Mensajería
- [x] Eventos
- [x] Galería

## Qué queda fuera, todavía (honesto, no silencioso)

- **Gestión de usuarios/roles/permisos y visor de auditoría**: sin endpoint
  en el backend, así que tampoco hay pantalla — ver la nota de API.md.
- **E2E de Playwright committeado para estas pantallas nuevas**: la
  validación de esta fase se hizo con scripts de navegador ad-hoc (no
  committeados, como los de las Fases 11/13), para no disparar el mismo
  costo de mantenimiento de un E2E completo por cada una de las ~15
  pantallas nuevas en una sola fase. Formalizar una suite E2E más amplia
  (más allá del flujo de login de la Fase 13) sigue siendo trabajo futuro.
- **Optimización menor**: `AdminShell`/`PortalShell` y cada página que usa
  `useCurrentUser()` hacen su propia llamada a `GET /api/v1/auth/me` — hay
  una pequeña duplicación de esa llamada en páginas que también necesitan
  el `id` del usuario actual (ej. mensajería). No es un bug, es una
  oportunidad de limpieza (mover el usuario actual a un contexto de React)
  que no se justificaba resolver ahora.
- **Paginación real en listados grandes**: Estudiantes/Acudientes/
  Matrículas piden hasta 100 registros de una vez en vez de paginar de
  verdad en la UI — suficiente para el volumen actual de datos de prueba,
  pero valdría la pena revisar si la institución crece mucho más allá de
  eso.
