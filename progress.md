# Progreso — UI completa (Fase 18) y Usuarios/Roles/Auditoría (Fase 19)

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

## Qué quedaba fuera de la Fase 18 — resuelto en la Fase 19

- ~~Gestión de usuarios/roles/permisos y visor de auditoría~~ — **construido**
  en la Fase 19 (ver abajo).
- **E2E de Playwright committeado para estas pantallas nuevas**: sigue
  pendiente — la validación se hizo con scripts de navegador ad-hoc (no
  committeados), igual que en la Fase 18.
- **Optimización menor**: `AdminShell`/`PortalShell` y cada página que usa
  `useCurrentUser()` hacen su propia llamada a `GET /api/v1/auth/me` — sigue
  sin resolverse, no se justificaba todavía.
- **Paginación real en listados grandes**: sigue pendiente.

## Fase 19 — Usuarios, roles y auditoría

Resuelve el hueco operativo real que quedó documentado explícitamente en
API.md tras la Fase 14: no había ninguna forma de que un Director gestionara
otras cuentas (crear un segundo Director/Docente) ni de consultar el log de
auditoría, salvo editando la base de datos directamente.

### Backend

- `POST /api/v1/users/invite` — invita una cuenta DIRECTOR o DOCENTE por
  correo. Nunca PADRE (tiene su propio flujo vía `Guardian`, ver
  `app.services.guardians`) ni ESTUDIANTE (sin flujo de alta todavía). Mismo
  principio que la activación de acudientes: un enlace de un solo uso (48h)
  para que la persona defina su propia contraseña, nunca una temporal
  generada por el sistema.
- `POST /api/v1/auth/activate-staff-account` — equivalente a
  `/activate-account` pero para estas cuentas (token firmado con un salt
  distinto, `staff-account-activation`, para que un token de acudiente
  nunca sirva para activar una cuenta de personal ni viceversa).
- `GET /api/v1/users` — lista paginada de la institución.
- `POST /api/v1/users/{id}/status` — activar/desactivar/bloquear. Bloqueado
  explícitamente el auto-bloqueo (`SelfStatusChangeError` si intentas
  cambiar tu propia cuenta) para que un Director nunca se deje sin acceso
  por accidente.
- `GET /api/v1/roles` — roles con sus permisos (para inspeccionar qué puede
  hacer cada rol, de cara a futuras pantallas de gestión de permisos).
- `GET /api/v1/audit-logs` — lista paginada, filtrable por `action`/
  `resource_type`. `AuditLog` no tiene una relación ORM a `User` (solo la
  columna `user_id`) a propósito, para no acoplar más esa tabla — el email
  del actor se resuelve con un `LEFT JOIN` en la misma consulta.
- Permisos `users:manage`/`audit:read` ya existían en `scripts/seed.py`
  desde la Fase 4 (asignados a DIRECTOR) — no hizo falta reseed.
- 13 tests nuevos (invitar, rechazar rol no invitable, rechazar correo
  duplicado, activar de verdad con el token real de los logs, listar,
  cambiar estado, bloquear auto-cambio de estado, permisos por rol, y que
  una acción real aparezca en el log de auditoría). 164/164 tests de
  backend pasando (dos corridas consecutivas).

### Frontend

- `/admin/usuarios` — invitar + listar + activar/desactivar.
- `/admin/auditoria` — tabla filtrable por acción.
- `/activar-cuenta` — **página nueva que tampoco existía para acudientes**:
  hasta ahora, activar la cuenta de un acudiente solo se había probado
  contra la API directamente (tests/curl), nunca había una pantalla real.
  Como el token de acudiente y el de personal usan salts distintos y no
  hay forma de saber cuál es solo mirando el token, la página intenta
  primero `/activate-account` y, si el backend lo rechaza como inválido,
  reintenta con `/activate-staff-account` — un usuario pegando el enlace no
  necesita saber cuál de los dos es.

### Validado en un navegador real

Invitar un docente desde `/admin/usuarios` → extraer el token real de los
logs de desarrollo del backend (no un token de prueba armado a mano) →
activar la cuenta en `/activar-cuenta` (confirmando que el
intento-y-reintento entre los dos endpoints funciona) → login exitoso como
ese docente, redirigido a `/portal` (no `/admin`, confirmando que el
redirect por rol sigue siendo correcto) → login de vuelta como Director →
`staff_account_invited` y `staff_account_activated` visibles en
`/admin/auditoria` con el email real. Capturas de pantalla confirman la
paleta de colores en ambas pantallas nuevas.

### Sigue pendiente después de la Fase 19

- Pantalla para que un Director edite los permisos de un rol (hoy
  `GET /roles` es de solo lectura — cambiar permisos requiere tocar
  `scripts/seed.py` y correr el seed de nuevo).
- E2E committeado, optimización de `useCurrentUser()`, paginación real —
  los tres puntos que ya quedaban pendientes de la Fase 18.
