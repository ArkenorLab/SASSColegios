# Progreso — UI completa (Fase 18), Usuarios/Roles/Auditoría (Fase 19),
# Edición de permisos por rol (Fase 20), Recuperación/cambio de
# contraseña (Fase 21), Marca + Certificados (Fase 22), Paginación
# real (Fase 23), SaaS: alta de instituciones + branding (Fase 24),
# correcciones de aislamiento multi-tenant (Fase 25) y autogestión
# de marca por el propio Director (Fase 26)... hasta Super Admin de
# plataforma (Fase 33), Materias/Profesores/Notas (Fase 34), marca
# aplicada a toda la app + tipografía + dashboard rediseñado (Fase 35),
# paginación de eventos/mensajería/galería (Fase 36), forzar cambio de
# contraseña + configuración institucional (Fase 37), Portal Estudiante
# (Fase 38), Notificaciones de negocio (Fase 39), Super Admin: editar
# instituciones + auditoría cross-tenant (Fase 40), mensajería
# Docente↔Padre/Director↔Docente/Docente↔Estudiante + logo real en
# certificados (Fase 41), archivos adjuntos en mensajería + SECURITY.md
# puesto al día (Fase 42)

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

- ~~Pantalla para que un Director edite los permisos de un rol~~ —
  **construido** en la Fase 20 (ver abajo).
- E2E committeado, optimización de `useCurrentUser()`, paginación real —
  los tres puntos que ya quedaban pendientes de la Fase 18.

## Fase 20 — Edición de permisos por rol

Resuelve el primero de los tres pendientes de arriba: hasta ahora
`GET /api/v1/roles` era de solo lectura, así que cambiar qué puede hacer
un rol (DIRECTOR/DOCENTE/PADRE/ESTUDIANTE) requería editar
`backend/scripts/seed.py` a mano y correr el seed de nuevo.

### Backend

- `PUT /api/v1/roles/{id}/permissions` — reemplaza la lista completa de
  permisos de un rol. Mismo permiso `users:manage` que el resto de
  `/api/v1/users` y `/api/v1/roles`.
- `app/services/roles.py` (archivo nuevo — hasta ahora solo existía un
  repositorio de lectura, sin service): valida que todos los códigos de
  permiso enviados existan (`400` si no), y aplica un guardrail antes de
  guardar. El riesgo real identificado: como el modelo es
  **rol → permisos** (no usuario → permisos), el peligro no es que un
  Director se quite permisos a sí mismo — eso ya lo cubre
  `SelfStatusChangeError`, pero es específico de *estado de cuenta*, no
  de permisos —, sino que le quite `users:manage` al rol DIRECTOR
  completo y **nadie** en la institución pueda volver a gestionar
  usuarios ni roles, ni deshacer el propio cambio. El guardrail es
  genérico, no hardcodeado al rol DIRECTOR: antes de guardar, verifica
  que **algún rol distinto al que se está editando** siga teniendo
  `users:manage`; si el cambio dejaría el sistema en cero roles con ese
  permiso, se rechaza con `400`.
- Cada cambio válido queda en el log de auditoría
  (`role_permissions_updated`, con los permisos antes/después y el
  `resource_id` del rol).
- 5 tests nuevos en `test_roles.py` (actualizar permisos con éxito,
  rechazar sin el permiso `users:manage`, rechazar un código de permiso
  desconocido, bloquear el intento de dejar el sistema sin ningún rol
  con `users:manage`, y que el cambio aparezca en la auditoría real vía
  `GET /audit-logs`). 169/169 tests de backend pasando.

### Frontend

- `/admin/roles` — una tarjeta por rol con un checkbox por cada permiso
  del catálogo (24 permisos) y un botón "Guardar permisos" por rol. La
  lista de permisos no está hardcodeada en el frontend: se arma
  dinámicamente a partir de la unión de lo que devuelve
  `GET /api/v1/roles`, para no tener que mantenerla sincronizada a mano
  con `scripts/seed.py`.
- Nuevo item "Roles" en el nav de `AdminShell`, entre Usuarios y
  Auditoría.

### Validado en un navegador real

Contra el stack completo en Docker (`docker-compose.dev.yml`), login como
Director → `/admin/roles` → activar `gallery:write` en DOCENTE (no lo
tenía) → guardar → recargar la página y confirmar que persiste (con
inspección de red: `PUT .../permissions` con `200` real) → revertir el
cambio → intentar quitarle `users:manage` al rol DIRECTOR → la API
responde `400` real, la pantalla muestra el mensaje de error devuelto por
el backend (no uno genérico) y, tras recargar, `users:manage` sigue
presente en DIRECTOR — el guardrail funcionó de punta a punta, no solo en
los tests.

### Sigue pendiente después de la Fase 20

- Los mismos tres puntos que ya quedaban pendientes desde la Fase 18: E2E
  de Playwright committeado (esta fase también se validó con un script
  ad-hoc, no committeado), optimización de `useCurrentUser()`, paginación
  real en listados grandes.

## Fase 21 — Recuperación/cambio de contraseña (UI)

No resuelve un pendiente de la lista de arriba — es un hueco distinto,
encontrado al auditar si "ya estaban todas las vistas de la aplicación".
El backend tenía desde la Fase 4 tres endpoints
(`forgot-password`/`reset-password`/`change-password`) sin ninguna
pantalla. Ningún checklist de las Fases 18/19/20 lo marcó como pendiente
porque esas fases se enfocaron en pantallas de negocio, no en el flujo de
autenticación. Síntoma concreto: `/login` no dejaba avanzar a un usuario
con `must_change_password: true` — solo mostraba un mensaje pidiéndole
contactar al Director, con un comentario en el propio código anunciando
que esto era un placeholder a reemplazar.

### Backend

Sin cambios — los 3 endpoints, sus schemas y sus tests ya existían desde
la Fase 4 y ya estaban cubiertos (`test_auth.py`). Se corrigió sí una
imprecisión encontrada en `API.md`: describía el token de
`reset-password` como "de un solo uso", pero es un JWT firmado stateless
que no se marca como usado en BD/Redis — un mismo token es válido varias
veces dentro de la hora de vigencia. El frontend nuevo respeta esto: solo
comunica "inválido o venció", nunca "ya fue usado" (ese mensaje no tiene
respaldo real en el backend).

### Frontend

- `/recuperar-contrasena` — pide el correo, siempre muestra el mensaje
  genérico anti-enumeración que ya devolvía el backend (nunca un estado
  distinto según si el correo existe).
- `/restablecer-contrasena` — mismo patrón que `/activar-cuenta`: token
  precargado desde la URL vía `useSearchParams`, editable, nueva
  contraseña + confirmación.
- `/cambiar-contrasena` — requiere sesión activa (`useCurrentUser()`,
  mismo guard que usan `AdminShell`/`PortalShell`). Es también el destino
  real del cambio obligatorio: `/login` ahora redirige aquí
  (`?forced=1`) en vez de bloquear con un mensaje de error.
- `/login` — nuevo link "¿Olvidaste tu contraseña?", y soporte para
  mostrar un aviso de éxito (`?notice=...`) tras restablecer/cambiar la
  contraseña. El aviso reusa el `message` que devuelve la propia API en
  vez de un texto hardcodeado en el frontend.
- Link "Cambiar contraseña" agregado en `AdminShell` y `PortalShell`,
  junto a "Cerrar sesión", para el caso voluntario (no forzado).

### Validado en un navegador real

Contra el stack completo en Docker, de punta a punta: pedir recuperación
con el correo del Director → extraer el token real del log de desarrollo
del backend (mismo mecanismo que las Fases 18/19 usaron para tokens de
activación) → intentar restablecer con un token inventado (confirma `400`
real y el mensaje real, no uno genérico) → restablecer con el token real
→ cae en `/login` con el aviso de éxito (mensaje real de la API) → login
con la contraseña nueva, llega a `/admin` → cambiarla de nuevo
voluntariamente desde el link del panel → cae en `/login` con aviso →
confirmar que la sesión vieja quedó invalidada (login de nuevo requerido,
no una sesión zombie) → login con la contraseña restaurada, llega a
`/admin`.

### Sigue pendiente después de la Fase 21

- Los mismos tres puntos de siempre: E2E de Playwright committeado,
  optimización de `useCurrentUser()`, paginación real en listados
  grandes.
- No hay forma de que un Director le asigne una contraseña temporal a
  otro usuario para forzar el cambio en el próximo login (`must_change_password`
  nunca se pone en `true` desde ningún flujo hoy — el campo y la pantalla
  ya existen, pero nada en el sistema los activa todavía). Si en el
  futuro se necesita esa capacidad administrativa, esta fase ya deja
  lista la pantalla que la consume.

## Fase 22 — Pulido de marca, logo placeholder y certificados por año

Dos pedidos del cliente en el mismo mensaje: (1) feedback directo sobre
lo entregado — no se respetó la paleta de marca en algunas pantallas, el
diseño quedó "muy minimalista", y falta un ícono/logo — y (2) una feature
nueva, certificados de estudio en PDF por año cursado.

### Parte A — Marca

- `frontend/components/Logo.tsx` (nuevo): insignia circular placeholder
  ("H" sobre turquí/amarillo, invertible según fondo) + wordmark "Happy
  Face". Reemplaza el texto plano en los 9 puntos de la UI donde
  aparecía (landing, las 5 pantallas de auth, `AdminShell`,
  `PortalShell`). Diseñado para ser fácil de reemplazar el día que exista
  el logo real de la institución — el PDF de certificados dibuja la
  misma insignia con los mismos colores, para que ambos se actualicen
  juntos.
- Auditoría encontró que `frontend/app/page.tsx` (landing pública) no
  usaba **ningún** token de marca — 100% gris/negro genérico de
  Tailwind — y que el botón principal y el mensaje de error de
  `frontend/app/login/page.tsx` tampoco (`bg-gray-900`, `text-red-600`).
  Las otras 4 pantallas de auth ya tenían bien los botones/errores; se
  les agregó el logo y un acabado más pulido (borde superior de acento,
  sombra más marcada) sin cambiar el layout — confirmado con el cliente
  que el layout se mantiene, solo se pule.
- Landing rediseñada: hero con degradé turquí, badge de acento amarillo,
  CTA turquí; cada módulo con una barra de acento de color distinta
  (turquí/amarillo/rojo); footer turquí oscuro con el logo en variante
  clara.

### Parte B — Certificados por año

Un "año cursado" = una matrícula (`Enrollment`) del estudiante con
estado `MATRICULADO` o `RETIRADO` (ambos cuentan — un retiro a mitad de
año todavía da derecho al certificado de ese año, decisión de negocio
confirmada explícitamente con el cliente). Las fechas mostradas son las
de `AcademicYear` (el calendario escolar de ese año), no las de la
matrícula. El grado es el que corresponde al curso de esa matrícula
(`Enrollment.course_id → Course.grade_id → Grade.name`).

**Backend**:
- Primera generación de PDF real del proyecto — hasta ahora los
  boletines eran upload manual, nunca se había generado un PDF desde
  cero. Se agrega `reportlab` (`backend/requirements.txt`), sin
  dependencias de sistema (a diferencia de WeasyPrint/wkhtmltopdf).
- `GET /api/v1/students/{id}/certificates` — lista los años elegibles de
  un estudiante. `GET /api/v1/students/{id}/certificates/{academic_year_id}/download-url`
  + `GET /api/v1/certificates/download/{token}` — mismo patrón de URL
  firmada que boletines, pero el PDF **no se persiste**: se genera al
  vuelo en cada descarga (el token firmado carga `student_id`/
  `academic_year_id`, no una key de storage).
- Sin permiso nuevo ni reseed: reutiliza `reports:read` con la misma
  primitiva anti-IDOR (`user_can_view_student`) que ya protege
  boletines/matrículas/cartera — un PADRE solo puede ver/descargar
  certificados de sus propios hijos.
- 7 tests nuevos en `test_certificates.py` (listar período elegible,
  excluir `PRE_MATRICULA`, incluir `RETIRADO`, anti-IDOR de un PADRE sin
  vínculo, descarga real con bytes que arrancan en `%PDF`, rechazar año
  no elegible, token inválido). **176/176 tests de backend pasando.**

**Frontend**:
- `/admin/certificados` — mismo patrón que `/admin/boletines`: elegir un
  estudiante, ver sus años elegibles (grado, fechas, estado) en una
  tabla, botón "Descargar certificado" por fila.
- Nuevo item "Certificados" en el nav de `AdminShell`, junto a
  Boletines.

### Validado en un navegador real

Landing y `/login` confirmadas visualmente con la paleta de marca y el
logo aplicados (capturas). Flujo de certificados de punta a punta contra
el stack en Docker: crear año académico + grado + curso + estudiante +
matrícula real vía API, pasarla a `MATRICULADO`, verla aparecer en
`/admin/certificados`, descargar el PDF real (`content-type
application/pdf`, bytes reales) y **abrir el PDF para confirmar
visualmente el contenido** — logo, nombre de la institución, nombre del
estudiante, año, rango de fechas, grado, fecha de emisión en español y
línea de firma — no solo que la descarga respondiera `200`.

### Sigue pendiente después de la Fase 22

- ~~Paginación real en listados grandes~~ — **construido** en la Fase 23
  (ver abajo).
- E2E de Playwright committeado, optimización de `useCurrentUser()` —
  siguen pendientes.
- Logo e insignia del PDF siguen siendo placeholders explícitos, a la
  espera del logo real de la institución.

## Fase 23 — Paginación real en listados grandes

Resuelve el pendiente que venía repitiéndose desde la Fase 18, y que se
volvió un bug real y visible en la Fase 22: la base de dev acumuló 500+
estudiantes, y el `<select>` plano de estudiante en `/admin/boletines`,
`/admin/certificados` y el formulario de nueva mensualidad de
`/admin/cartera` solo traía los primeros 100 — la mayoría de estudiantes
no se podían seleccionar.

Auditoría previa confirmó que el backend **ya paginaba de verdad** en 6
de 9 dominios (estudiantes, acudientes, matrículas, cartera, usuarios,
auditoría — cada uno con `page`/`page_size`, `LIMIT/OFFSET` + `count()`
en el repositorio, respuesta `{items, meta: {page, page_size, total,
pages}}`), pero el frontend recibía ese `meta` y lo descartaba: pedía
`page_size` grande de una sola vez y no tenía ningún control de
paginación. **Decisión conjunta con el cliente**: eventos, mensajería y
galería quedan fuera de esta fase — no paginan en el backend todavía
(haría falta repo + endpoint + schema nuevo para cada uno) y hoy son
listas chicas sin problema real; no es un olvido, es alcance acordado
explícitamente.

### Qué se construyó

- `frontend/components/ui.tsx` — `Pagination` nuevo: botones "Anterior"/
  "Siguiente" + indicador "Página X de Y — Z en total", no se renderiza
  si hay una sola página. Agregado a `/admin/estudiantes`,
  `/admin/acudientes`, `/admin/matriculas`, `/admin/cartera`,
  `/admin/usuarios`, `/admin/auditoria` — en las seis, cambiar un filtro
  (búsqueda, estado, acción) vuelve a la página 1 para no quedar en una
  página vacía. Cero cambios de backend: todo lo necesario ya existía.
- `frontend/components/StudentPicker.tsx` (nuevo) — combobox con
  buscador contra `GET /students?q=...` (debounce 250ms, mismo patrón
  que ya usan estudiantes/acudientes/auditoría). Reemplaza el `<select>`
  plano en los 3 puntos donde realmente fallaba: `/admin/boletines`,
  `/admin/certificados`, y `NewChargeForm` en `/admin/cartera`.

### Validado en un navegador real

Contra la base de dev real (sin necesidad de armar datos nuevos — ya
tenía 500 estudiantes, 2789 registros de auditoría, 92 acudientes):
`/admin/estudiantes` muestra "Página 1 de 10 — 500 en total", y hacer
clic en "Siguiente" trae nombres distintos de verdad (confirmado
comparando el contenido de la tabla antes/después, no solo que el
número de página cambiara). `/admin/auditoria` con 2789 registros/28
páginas, `/admin/acudientes` con 92/2 páginas, mismo comportamiento.
Buscar "Gómez" en `/admin/boletines`, `/admin/certificados` y el
formulario de `/admin/cartera` encuentra y selecciona correctamente a
una estudiante que estaba más allá de la posición 100 alfabéticamente
—invisible en el `<select>` viejo— en los tres lugares.

### Sigue pendiente después de la Fase 23

- ~~El producto sigue asumiendo una sola institución~~ — parcialmente
  resuelto en la Fase 24 (ver abajo): alta de instituciones + branding
  por tenant construidos; auditoría de aislamiento sigue pendiente.
- E2E de Playwright committeado, optimización de `useCurrentUser()` —
  siguen sin resolverse.
- Eventos/mensajería/galería sin paginación real en el backend — fuera
  de alcance por decisión explícita, no un olvido (ver arriba).
- Logo e insignia del PDF siguen siendo placeholders, a la espera del
  logo real de la institución.

## Fase 24 — SaaS: alta de instituciones + branding por tenant

El cliente confirmó que el producto es un SaaS multi-tenant (no una
instalación única para Happy Face — ver `ARCHITECTURE.md`, sección
"Multi-institución") y eligió empezar por los dos gaps más directos,
juntos: que una institución nueva pueda darse de alta sola, y que desde
ese mismo momento vea su propio nombre/logo/color, no los de Happy Face.
Resolución de tenant elegida explícitamente por el cliente: **por path**
(`/g/{slug}/login`), no por subdominio — evita depender de DNS/SSL
wildcard, que hoy no existe.

### Recortes de alcance, deliberados y confirmados con el cliente

- **Logo = URL externa pegada**, no upload — no existe mecanismo de
  archivo público sin firma en este proyecto (`FileStorage` siempre
  firma con expiración corta, a propósito, ver `SECURITY.md`).
  Construir upload + serving público es infraestructura nueva, alcance
  futuro.
- **Un solo color personalizable** (`primary_color`), no la paleta
  turquí/amarillo/rojo completa — alcanza para que el botón principal,
  el logo y la barra lateral se sientan de la institución, sin re-tocar
  los ~15 archivos que usan amarillo/rojo como acentos compartidos de
  advertencia/alerta.
- **Solo `/login` tiene variante con marca antes de autenticar** —
  `/activar-cuenta`, `/recuperar-contrasena`, etc. quedan genéricas (sus
  tokens ya cargan `institution_id`, funcionan igual, solo no se ven
  personalizadas todavía).
- **Sin auditoría de aislamiento todavía** — sigue siendo el único de
  los tres gaps originales sin resolver (ver `ARCHITECTURE.md`).

### Backend

- `Institution` gana `slug` (único, usado en la URL), `logo_url`
  (nullable), `primary_color` (nullable, un hex). Migración con
  backfill (`slug='happy-face'` para la fila existente, antes de
  aplicar `NOT NULL` — la única institución de hoy no tenía slug
  todavía). `scripts/seed.py` actualizado para pasar el slug y para que
  la idempotencia se chequee por slug, no por "la primera institución
  que exista".
- `POST /api/v1/institutions/signup` (público) — crea la `Institution`
  y activa al primer Director **reusando sin tocarlo** el flujo de
  activación por token que ya existía
  (`app.services.users.activate_staff_account`, mismo endpoint
  `/auth/activate-staff-account` de las invitaciones de personal desde
  la Fase 19). El rol `DIRECTOR` es global, no por institución
  (`Role` no tiene `institution_id`), así que no hace falta crear
  ningún rol nuevo — la institución recién creada reusa el mismo
  `DIRECTOR` sembrado de siempre. `GET /api/v1/institutions/by-slug/
  {slug}` (público) expone la marca (nombre/logo/color) para
  `/g/{slug}/login`.
- `UserPublic` (y por lo tanto `POST /auth/login` y `GET /auth/me`)
  ahora incluye la marca de la institución del usuario actual — el
  panel entero se "tematiza" gratis apenas resuelve la sesión, sin una
  llamada nueva, porque `useCurrentUser()` ya se llama en cada pantalla
  protegida.
- Nginx: el endpoint de signup se agrega a la misma zona de rate limit
  que login/forgot-password (público, mismo riesgo de spam/abuso). De
  paso se corrigió que `activate-staff-account` nunca había quedado
  cubierto por esa zona desde que se creó en la Fase 19 — hueco
  preexistente, no de esta fase, cerrado al tocar esa línea igual.
- 6 tests nuevos en `test_institutions.py` (signup → activar con el
  token real → login ve su propia institución, no la de Happy Face —
  prueba real de aislamiento entre dos instituciones conviviendo; slug
  inválido; slug duplicado; correo de Director ya activado en otra
  institución; marca pública por slug; slug inexistente). **182/182
  tests de backend pasando.**

### Frontend

- `/registro` — alta de institución con chequeo de disponibilidad del
  slug en vivo (autogenerado del nombre, editable a mano).
- `/g/[slug]/login` — mismo formulario de login de siempre, pero con el
  logo/nombre/color de esa institución, resuelto antes de autenticar
  contra el endpoint público de marca. Slug inexistente muestra un
  mensaje de error, no un 404 genérico.
- `components/Logo.tsx` — nuevas props opcionales `logoUrl`/
  `primaryColor`. Sin ninguna de las dos, Happy Face se ve exactamente
  igual que siempre (verificado, no solo asumido).
- `AdminShell`/`PortalShell` — leen la marca del usuario actual y la
  aplican al fondo del sidebar / nav activo, con fallback a los colores
  de siempre cuando la institución no personalizó nada.

### Validado en un navegador real

De punta a punta con una institución *de verdad* nueva (no Happy Face,
no un fixture de test): `/registro` → extraer el token real del log de
desarrollo del backend → `/activar-cuenta` (mismo intento-y-reintento de
siempre) → setear un color de marca → login → confirmar con inspección
real del `background-color` computado (no solo mirar la pantalla) que
`/admin` usa ese color → `/g/{slug}/login` de esa institución muestra la
misma marca antes de loguearse → volver a loguearse como Director de
Happy Face y confirmar, con el mismo tipo de inspección, que su panel
sigue exactamente con el turquí de siempre — **cero regresión visual
para el tenant existente** → un slug inventado en `/g/.../login` muestra
el mensaje de error correcto.

### Sigue pendiente después de la Fase 24

- Auditoría de aislamiento multi-tenant (revisar cada endpoint para
  confirmar que `institution_id` nunca deja escapar datos entre
  instituciones) — el único de los tres gaps de SaaS originales que
  sigue sin resolver.
- Upload real de logo (hoy es una URL pegada a mano) y personalización
  de más de un color — ambos señalados como alcance futuro, no
  olvidados.
- Los de siempre: E2E de Playwright committeado, optimización de
  `useCurrentUser()`, paginación de eventos/mensajería/galería.

## Fase 25 — Correcciones de aislamiento multi-tenant

La auditoría de aislamiento pendiente al cierre de la Fase 24 se hizo en
dos frentes paralelos (agentes de exploración revisando cada endpoint que
recibe un ID de recurso) y confirmó 2 hallazgos críticos, ya explotables,
y uno de hardening. El cliente confirmó los tres fixes recomendados.

### Hallazgos

1. **`DELETE /students/{id}/guardians/{guardian_id}`** no validaba que el
   estudiante perteneciera a la institución del actor antes de borrar el
   vínculo, a diferencia de su endpoint hermano (`POST`, que sí lo hacía).
   Cualquier cuenta con `guardians:write` podía desvincular un acudiente
   real de un estudiante de **otra institución** adivinando/incrementando
   IDs.
2. **`PUT /roles/{id}/permissions`** (Fase 20) — `Role`/`RolePermission`
   eran tablas globales (decisión tomada antes de que existiera
   multi-tenant real). Un Director de la Institución A podía editar el
   catálogo de permisos compartido y afectar instantáneamente a **todas**
   las demás instituciones.
3. **`GET /audit-logs`** — el filtro `WHERE institution_id = X OR
   user_id IS NULL` exponía a cualquier institución las filas de
   auditoría sin actor (altas de instituciones nuevas, incluido el correo
   del Director, e intentos de login fallidos con un correo inexistente).

**Hallazgo de hardening, no crítico, sin fix en esta fase**: las
primitivas anti-IDOR (`user_can_view_student`, etc., en
`app/services/authorization.py`) no verifican `institution_id` por sí
mismas — dependen de que el caller ya haya resuelto el recurso filtrado
por institución antes. Hoy todos los call-sites lo hacen bien
(verificado uno por uno), pero queda documentado como riesgo latente
para el próximo endpoint que no repita el patrón.

### Backend

- **Fix 1** — `unlink_guardian_from_student` valida ahora que el
  estudiante pertenezca a la institución del actor, igual que su
  endpoint hermano (2 líneas).
- **Fix 2** — `Role`/`RolePermission` pasan de globales a por
  institución: `Role` gana `institution_id` + `UniqueConstraint
  (institution_id, name)`. Cada institución nueva clona su propio
  catálogo de 4 roles al darse de alta
  (`app.services.roles.seed_default_roles`, compartido entre
  `scripts/seed.py` y `request_institution_signup`). Migración con
  clonado de roles + reasignación de `users.role_id` para **cualquier
  cantidad** de instituciones preexistentes, no solo la primera —
  validada en vivo contra la base de dev, que ya tenía una segunda
  institución real de la Fase 24. Todo el repositorio/servicio/API de
  roles pasa a exigir `institution_id` en sus consultas; un `role_id` de
  otra institución simplemente no resuelve (404) en vez de operar sobre
  una tabla global.
- **Fix 3** — `AuditLog` gana una columna `institution_id` real
  (nullable a propósito: el único caso legítimo sin institución es un
  login fallido con un correo que no corresponde a ningún tenant).
  `record_audit_event` pasa a exigir `institution_id` explícito en los
  ~39 call-sites de 12 servicios — sin default, para que cada caller lo
  piense en vez de olvidarlo en silencio. Migración con backfill en dos
  pasos preciso (institución del actor cuando hay `user_id`; `resource_id`
  cuando es un alta de institución) — el resto se queda `NULL`
  correctamente. `GET /audit-logs` filtra directo por
  `AuditLog.institution_id`, sin depender del JOIN a `User`.
- De paso, la sweep de Fix 3 encontró un bug adicional introducido por
  Fix 2: la activación de cuenta de un acudiente
  (`app.services.guardians.activate_account`) resolvía el rol PADRE por
  nombre sin filtrar por institución — con `Role` ya por institución,
  reventaba con `MultipleResultsFound` en cuanto existiera más de una
  institución. Corregido junto con el resto del sweep. Lo mismo se
  encontró en `tests/test_authorization.py` (no pasaba por el fixture de
  aislamiento de tests, consultaba `Role` directo contra la base de dev
  real).
- Tests nuevos de aislamiento cross-tenant: `test_roles.py` (una
  segunda institución no ve ni puede editar los roles de la primera) y
  `test_audit.py` (el evento `institution_signup_requested` de una
  institución nueva no es visible para Happy Face, sí para la propia).
  **185/185 tests de backend pasando**, `ruff`/`black`/`mypy app`
  limpios.

### Validado

- Ambas migraciones nuevas (`Role.institution_id`,
  `AuditLog.institution_id`) aplican y revierten limpio, incluyendo un
  round-trip combinado (`downgrade -2` / `upgrade head`) contra Postgres
  real — la base de dev sirvió de caso real con 2 instituciones
  preexistentes.
- Validación end-to-end contra el stack real de Docker (a nivel de API,
  sin navegador disponible en esta sesión): el Director de Happy Face ve
  solo sus 4 roles y cero eventos `institution_signup_requested` de otras
  instituciones; una institución nueva dada de alta en vivo ve sus
  propios roles (IDs distintos) y su propio evento de alta, y recibe
  `404` al intentar editar un rol de Happy Face por ID.

### Sigue pendiente después de la Fase 25

- ~~Hardening de `app/services/authorization.py`~~ — **construido** en
  la Fase 27 (ver abajo).
- Upload real de logo, más de un color personalizable, E2E de
  Playwright committeado — heredados de fases anteriores, sin cambios.

## Fase 26 — Autogestión de marca por el propio Director

Hasta la Fase 24, `logo_url`/`primary_color` solo se podían cargar en el
momento del alta (`POST /institutions/signup`) — no había forma de que un
Director ya activo los cambiara después sin editar la base de datos a
mano. Esta fase cierra ese hueco y de paso agrega un segundo color
(`accent_color`), pedido para que el ítem activo del menú del panel siga
contrastando cuando el color primario del tenant ya pinta el fondo del
sidebar completo (con `primary_color` a solas, el ítem activo seguía
hardcodeado en amarillo — un tenant que eligiera un color parecido al
amarillo perdía ese contraste).

### Backend

- `Institution` gana `accent_color` (nullable, hex de 6, igual que
  `primary_color`). Migración `4ad0fdb92a48`.
- `PATCH /api/v1/institutions/me` (nuevo) — actualización parcial
  (`logo_url`/`primary_color`/`accent_color`, los tres opcionales) de la
  marca de **la institución del actor autenticado**, nunca de un ID en la
  URL — construido así a propósito para que sea imposible por diseño que
  una institución edite la de otra (mismo espíritu que los tres fixes de
  aislamiento de la Fase 25). Requiere permiso `settings:manage`, que ya
  existía sembrado desde antes (DIRECTOR recibe todos los permisos
  siempre, no hizo falta reseed). Valida los colores como hex de 6
  dígitos y `logo_url` como http(s), y deja un registro de auditoría
  (`institution_branding_updated`, con los campos cambiados, nunca los
  valores — no son datos sensibles pero tampoco hace falta guardarlos
  dos veces).
- `InstitutionBrandingPublic` (la respuesta pública por slug) también
  expone `accent_color` — igual que `primary_color`, se resuelve gratis
  para `/g/{slug}/login` y para `useCurrentUser()`.
- 7 tests nuevos en `test_institutions.py` (actualizar con éxito,
  actualización parcial de verdad —cambiar un campo no borra los
  otros—, rechazar color inválido, rechazar `logo_url` sin esquema
  http(s), rechazar sin `settings:manage`, no afectar a otra
  institución, y que quede en la auditoría). **192/192 tests de backend
  pasando**, `ruff`/`black`/`mypy app` limpios.

### Frontend

- `/admin/marca` (nuevo) — formulario con URL de logo, color primario y
  color de acento (cada color con `<input type="color">` + campo de
  texto hex, mismo valor sincronizado en ambos sentidos) y una tarjeta
  de vista previa en vivo (insignia + las dos franjas de color) que
  refleja lo que se está tecleando antes de guardar. Nuevo ítem "Marca"
  al final del nav de `AdminShell`.
- `AdminShell` — el ítem activo del menú usa `accent_color` como fondo
  cuando la institución lo definió (antes siempre amarillo fijo); sin
  `accent_color`, sigue exactamente igual que siempre.
- Tras guardar, la pantalla hace un reload completo de la página: el
  `AdminShell` ya montado tenía la marca vieja cacheada en su propio
  `useCurrentUser()`, y no existe (ni se justifica sumar solo para esto)
  un mecanismo de estado compartido entre pantallas — un cambio de marca
  no es una acción frecuente.

### Validado en un navegador real

Contra el stack completo en Docker, con el Director real de Happy Face
(no un fixture): `/admin` → ítem "Marca" visible en el nav → formulario
con logo/colores vacíos y vista previa con los valores por defecto →
guardar `primary_color=#148B83`/`accent_color=#FFC93C` con logo vacío →
inspección de red confirma `PATCH /institutions/me` con `200` real y el
body de respuesta con esos colores → tras el reload automático,
`getComputedStyle` del `<aside>` confirma `rgb(20,139,131)` de fondo
real (no solo apariencia) y el ítem activo del menú con
`rgb(255,201,60)` — la lógica de `accent_color` en `AdminShell`
funcionando de punta a punta, no solo en código → volver a
`/admin/marca` y confirmar que los campos vienen precargados con esos
mismos valores tras un reload completo (persistencia real en backend,
no estado de React) → limpieza: se restauraron `primary_color`/
`accent_color`/`logo_url` a `null` y se confirmó por API que Happy Face
quedó exactamente como antes de la prueba (sidebar turquí de siempre).

### Sigue pendiente después de la Fase 26

- ~~Upload real de logo~~ — **construido** en la Fase 29 (ver abajo).
- ~~Hardening de `authorization.py`~~ — **construido** en la Fase 27
  (ver abajo).
- Más de un color personalizable más allá de primario/acento, E2E de
  Playwright committeado (ver Fase 28, en una rama hermana todavía sin
  mergear), paginación de eventos/mensajería/galería.

## Fase 29 — Upload real de logo institucional

Cierra el otro recorte de alcance explícito de la Fase 24: hasta ahora
`logo_url` solo aceptaba una URL externa pegada a mano ("no existe
mecanismo de archivo público sin firma en este proyecto", ver
`FileStorage`/`SECURITY.md`). Esta fase agrega upload real reusando
exactamente esa misma infraestructura de URLs firmadas que ya sirven
boletines/galería — no hizo falta inventar ningún mecanismo de archivo
público nuevo, la premisa original de que "haría falta infraestructura
nueva" no se sostuvo al mirar el código: alcanza con regenerar una URL
firmada en cada respuesta, igual que ya hacen los boletines.

Construido directamente sobre `feature/fase-26-ajustes-institucion` (no
en una rama hermana como las Fases 27/28): toca los mismos archivos que
la Fase 26 ya venía modificando (`Institution`, sus schemas/service/API,
la pantalla `/admin/marca`), así que separarlo habría sumado conflictos
de merge sin beneficio real.

### Backend

- `Institution` gana `logo_storage_key` (nullable) — la key de
  `FileStorage` de un logo subido de verdad, independiente de `logo_url`
  (que se mantiene como opción simple para quien ya tiene su logo en un
  CDN propio). Nunca los dos conviven con sentido: cada `PATCH
  /institutions/me` que incluya `logo_url` limpia `logo_storage_key`, y
  cada subida nueva limpia `logo_url` — decisión explícita para no tener
  que resolver ambigüedad sobre cuál gana.
- `InstitutionBrandingPublic.from_model` pasa de síncrono a `async def`:
  cuando hay `logo_storage_key`, genera una URL de descarga firmada al
  vuelo (nunca se guarda, se regenera en cada respuesta) — mismo patrón
  de corta duración que boletines/galería, nunca un path público directo
  al archivo. Tocó actualizar los 4 call-sites reales (`get_branding_by_
  slug`, `update_own_institution_branding`, el nuevo endpoint de upload,
  y `_to_user_public` en `auth.py` — este último sin necesitar `db` como
  parámetro nuevo, la URL firmada no requiere ninguna consulta).
- `POST /api/v1/institutions/me/logo` (multipart) — mismo patrón que
  `POST /albums/{id}/media`: contenido validado por magic bytes real
  (nunca la extensión/`Content-Type` declarado), JPG/PNG hasta 2MB
  (`validate_logo_file`, límite propio más chico que las fotos de
  galería — un logo no necesita 15MB). Permiso `settings:manage`, mismo
  que el resto de `/institutions/me`.
- `GET /api/v1/institutions/logo/download/{token}` — pública a
  propósito, sin sesión/cookie: el logo tiene que poder mostrarse en
  pantallas públicas (landing, `/g/{slug}/login`) sin que el visitante
  esté autenticado. La autorización ya se validó al emitir el token
  (`settings:manage` del Director que subió el archivo).
- Auditoría: `institution_logo_uploaded`, mismo patrón que el resto.
- 7 tests nuevos en `test_institutions.py` (subir y descargar de
  verdad — bytes exactos, `content-type` real —, subir reemplaza una
  URL pegada, pegar una URL reemplaza un logo subido, rechazar contenido
  inválido, rechazar archivo de más de 2MB, rechazar sin
  `settings:manage`, y que quede en la auditoría). **199/199 tests de
  backend pasando**, `ruff`/`black`/`mypy app` limpios.

### Frontend

- `/admin/marca` — el campo de logo ahora tiene un selector de archivo
  (sube al instante, sin botón "Guardar" aparte) además del campo de
  URL existente.
- **Bug encontrado durante el desarrollo, corregido antes de probar en
  navegador**: si se precargaba el campo de texto con `institution.
  logo_url` tal cual, un logo subido (que ahora es una URL firmada
  interna, no una URL externa) aparecía como texto confuso en ese campo
  — y guardar solo un cambio de color habría reenviado esa URL interna
  como si fuera "pegada a mano", con dos problemas: `422` porque no
  empieza con `http(s)://`, o peor, si hubiera pasado la validación,
  habría borrado el logo subido sin que el Director lo pidiera. Corregido
  con un flag `logoUrlTouched`: el campo de URL arranca vacío cuando el
  logo actual es uno subido, y el `PATCH` solo incluye `logo_url` si el
  Director tocó ese campo a propósito — guardar un color nunca toca el
  logo.

### Validado en un navegador real

Contra el stack completo en Docker, con la institución real Happy Face:
login como Director → `/admin/marca` → campo de URL vacío al inicio →
subir un PNG real con el selector de archivo → inspección de red
confirma `POST /institutions/me/logo` con `200` real → tras el reload,
el `<img>` real del sidebar de `/admin` apunta a `/api/v1/institutions/
logo/download/...` (no la insignia con la letra "H") → esa URL
descarga `200` con `content-type: image/png` y los bytes exactos
**sin ninguna cookie de sesión** (confirmado con `curl` aparte, no solo
en el navegador ya logueado) → volver a `/admin/marca` confirma el
campo de URL vacío (no el token interno) → cambiar **solo** el color
primario y guardar → tras el reload, el logo subido **sigue** en el
sidebar (el caso que más importaba, exactamente el bug de arriba ya
corregido) → limpieza: `PATCH` con `logo_url: null` restauró a Happy
Face a su estado sin marca de antes de la prueba, confirmado por API.

### Sigue pendiente después de la Fase 29

- ~~Hardening de `authorization.py`~~ — **construido** en la Fase 27
  (ver abajo).
- E2E de Playwright committeado (Fase 28, rama hermana todavía sin
  mergear), más de un color personalizable más allá de primario/acento,
  paginación de eventos/mensajería/galería.

## Fase 27 — Hardening de autorización anti-IDOR

Cierra el único de los tres gaps de aislamiento multi-tenant que quedó
sin resolver al final de la Fase 25: las primitivas anti-IDOR de
`app/services/authorization.py` (`user_can_view_student`/`_enrollment`/
`_charge`/`_report`/`_event`/`_album`) reciben un objeto ORM ya cargado y
deciden si el `user` actual puede verlo, pero **nunca comparaban
`institution_id`** — confiaban por completo en que quien las llama ya
haya resuelto el recurso filtrado por institución antes.

**No era un bug explotable hoy**: una auditoría call-site por call-site
(los 7 puntos en `app/api/`, todos vía repositorios que sí filtran por
`institution_id` en la query — `students_repo.get_by_id`,
`events_repo.get_by_id`, etc.) confirmó que ningún endpoint actual pasa
un recurso de otra institución a estas funciones. Es exactamente el
"riesgo latente" que quedó documentado en la Fase 25: el día que un
endpoint nuevo cargue un recurso por ID sin filtrar antes por
institución (por ejemplo con `db.get(Model, id)` directo) y confíe en
que la función anti-IDOR lo iba a bloquear, antes de esta fase **no lo
bloqueaba**.

### Qué se construyó

- Las 3 funciones con `institution_id` como columna directa
  (`user_can_view_student`, `user_can_view_event`,
  `user_can_view_album`) ganan una comparación `entidad.institution_id
  != user.institution_id → False` como primer chequeo, antes de
  cualquier lógica de rol/visibilidad — ni siquiera un evento o álbum
  `PUBLICO` cruza el límite de institución.
- Las otras 3 (`user_can_view_enrollment`/`_charge`/`_report`) no
  necesitaron cambio de código: ya delegaban en `user_can_view_student`
  resolviendo primero el `Student` dueño del recurso, así que heredan el
  guardrail nuevo gratis.
- **Sin cambio de firma**: la sospecha inicial (documentada en la Fase
  25) era que hacía falta cambiar la firma de las 6 funciones y tocar
  todos sus call-sites. No hizo falta — `user.institution_id` y
  `entidad.institution_id` (directo o vía el `Student` que la propia
  función ya carga) alcanzan para el chequeo sin pedir un parámetro
  nuevo. Cero call-sites tocados fuera de `authorization.py`.
- 3 tests nuevos en `test_authorization.py`, cada uno llamando a la
  función directamente (no vía un endpoint, que ya filtraba bien antes
  de esta fase) con un actor DIRECTOR de una institución real contra un
  estudiante/evento/álbum **público** de otra institución real —
  confirmando que antes de esta fase esas tres llamadas devolvían
  `True` (el bug latente) y ahora devuelven `False`. **188/188 tests de
  backend pasando** (dos corridas consecutivas), `ruff`/`black`/`mypy
  app` limpios.

### Validado

Sin navegador (cambio de backend puro, sin superficie de UI): suite
completa de tests corrida dos veces seguidas contra Postgres real, sin
cambios en el resto de los 185 tests preexistentes — confirma que el
guardrail nuevo no afecta ningún flujo legítimo dentro de la misma
institución.

### Nota de rama

Este hardening se construyó en `feature/fase-27-hardening-autorizacion`,
ramificada directamente de `develop` (no de `feature/fase-26-ajustes-
institucion`, que en paralelo agregó autogestión de marca y, ya sobre
esa misma rama, upload de logo en la Fase 29) — son cambios en archivos
completamente distintos, sin relación entre sí. Al mergear las ramas a
`develop`, este archivo tuvo el conflicto trivial esperado (cada rama le
agregó una sección "Fase" nueva al final): resuelto manteniendo todas,
en el orden en que se mergearon. Esta fase no agregó ninguna migración
de Alembic (cambio de lógica pura, sin tocar el esquema), así que no
generó un head adicional que reconciliar.

### Sigue pendiente después de la Fase 27

- E2E de Playwright committeado (Fase 28, ver abajo), más de un color
  personalizable (heredado de la Fase 24/26), paginación de
  eventos/mensajería/galería — sin cambios.

## Fase 28 — E2E de Playwright para los flujos de negocio

Desde la Fase 18, cada fase validó sus pantallas nuevas "a mano" contra
un navegador real (Playwright dirigido ad-hoc, nunca committeado) y dejó
la misma nota pendiente: solo `frontend/e2e/auth.spec.ts` (login/logout/
landing, de la Fase 13) estaba committeado. Esta fase cierra la parte
más valiosa de ese hueco: el golden path de Director (crear estudiante,
crear acudiente, vincularlos, evento y álbum públicos) y el flujo
completo de Acudiente (activar cuenta con el token real, ver a su hijo
vinculado, enviar un mensaje real) — exactamente los dos flujos que la
bitácora de la Fase 18 describe como validados a mano en cada fase.
**No** es cobertura completa de todas las pantallas (roles, usuarios,
auditoría, certificados, marca, paginación siguen sin un spec E2E
committeado) — alcance explícitamente acotado a los dos flujos más
repetidos y de mayor riesgo si se rompen.

### Qué se construyó

- `frontend/e2e/helpers.ts` (nuevo) — `fillReliably` (movido acá desde
  `auth.spec.ts`, ahora compartido) y `extractTokenFromDevEmail`: el
  backend en dev nunca envía correos reales, los deja en sus logs
  (`ConsoleEmailSender`) — mismo mecanismo que ya usan los tests de
  backend vía `caplog`, adaptado a un proceso externo con `docker logs`
  del contenedor del backend.
- `frontend/e2e/admin-core-flows.spec.ts` (nuevo) — golden path de
  Director de punta a punta.
- `frontend/e2e/portal-guardian-flow.spec.ts` (nuevo) — flujo completo
  de Acudiente: Director crea+vincula+invita → token real de los logs →
  activar cuenta en `/activar-cuenta` → login → ver hijo vinculado →
  entrar a su detalle → enviar un mensaje real en `/portal/mensajes` y
  confirmar que persiste tras un reload completo de página.
- `frontend/e2e/auth.spec.ts` — se encontró y corrigió una aserción
  **ya rota** desde la Fase 18: esperaba que el `<h1>` de `/admin`
  mostrara el correo del Director, herencia de cuando `/admin` todavía
  era la pantalla de bienvenida placeholder (antes de la Fase 18). Nadie
  lo notó porque este archivo nunca se corrió de nuevo desde entonces —
  exactamente el riesgo que motiva esta fase. Corregido para verificar
  el `<h1>` real ("Dashboard") y el correo en otro lugar de la pantalla.

### Hallazgo durante la validación — bug real, no solo del test

El primer intento de `portal-guardian-flow.spec.ts` (con el fix de abajo
todavía sin escribir) hizo que el backend reventara con
`sqlalchemy.exc.MultipleResultsFound` al recargar `/portal/mensajes`
después de enviar el mensaje. Causa raíz, ajena por completo al test:
`app.services.messaging.get_or_create_conversation_for_padre` hacía
"leer si existe, si no existe crear" sin ninguna protección a nivel de
base de datos — dos requests casi simultáneos al montar `/portal/mensajes`
(el propio React StrictMode de Next.js en dev monta cada componente dos
veces a propósito para encontrar exactamente este tipo de bug, pero lo
mismo puede pasar en producción con dos pestañas o una recarga rápida)
podían ver ambos "todavía no existe" antes de que ninguno confirmara su
`INSERT`, creando dos `Conversation` para el mismo acudiente. Cualquier
lectura posterior de esa conversación rompía con `MultipleResultsFound`
— mensajería de ese acudiente rota permanentemente, sin forma de
recuperarse sin intervención manual en la base de datos. Este bug
llevaba viviendo en el código desde la Fase 12 y ningún test de backend
lo encontró porque ninguno ejercita dos requests concurrentes reales —
exactamente el tipo de bug para el que sirve un test E2E real.

**Corrección** (`backend/app/db/models/messaging.py`,
`backend/app/services/messaging.py`, migración
`a853e2b178a6_conversation_participants_unique_user`):
`conversation_participants.user_id` gana una restricción `UNIQUE` (solo
el acudiente se guarda como participante — un director nunca — así que
esa columna nunca debería repetirse; ver el comentario en el modelo).
La migración limpia primero cualquier duplicado que ya existiera en la
base (conserva la conversación con más mensajes reales por acudiente,
descarta las demás junto con sus mensajes) antes de crear la
restricción. `get_or_create_conversation_for_padre` ahora captura el
`IntegrityError` que la base de datos lanzaría si pierde la carrera, y
reutiliza la conversación que ganó en vez de propagar el error — la
base de datos, no la app, tiene la última palabra.

Un test de backend directo para esta carrera se intentó y se descartó:
reproducirla con corrutinas reales (`asyncio.gather`) resultó frágil
(contra Postgres local cada operación es tan rápida que el timing casi
nunca coincide) y forzarla con sincronización explícita chocó con un
límite interno de SQLAlchemy async (pre-ping de conexión + greenlet) en
este entorno de test. Como el disparador real (el doble-montaje de
efectos de React StrictMode) es determinista, no un timing incierto, el
propio `portal-guardian-flow.spec.ts` — que sí lo dispara de verdad en
un navegador real — queda como el test de regresión de este bug.

### Validado

`ruff`/`black`/`mypy app` limpios, 185/185 tests de backend pasando (sin
tests nuevos de backend para este fix, ver nota de arriba). Los 7 tests
de Playwright (`auth.spec.ts` + los dos nuevos) pasando en una corrida
completa contra el stack real en Docker — incluyendo
`portal-guardian-flow.spec.ts` de punta a punta después del fix, sin el
crash que el primer intento sí mostró.

### Sigue pendiente después de la Fase 28

Al momento de mergear las Fases 26 (con la 29 adentro), 27 y 28 juntas
a `develop`, el panorama real es:

- Cobertura E2E todavía no incluye: roles, usuarios, auditoría,
  certificados, marca (Fase 26), ni paginación (Fase 23) — alcance
  acotado a propósito a los dos flujos de mayor riesgo (ver arriba).
- Más de un color personalizable más allá de primario/acento,
  paginación de eventos/mensajería/galería — sin cambios.
- Hardening de `authorization.py` y upload real de logo ya estaban
  resueltos por las Fases 27 y 29 respectivamente (ver esas secciones,
  más arriba en este mismo documento) — las notas de "pendiente" de
  cada fase individual quedaron desactualizadas entre sí porque las
  tres ramas se escribieron en paralelo sin verse; esta nota final es
  la que vale.

## Fase 30 — Matricular estudiante y acudiente en un solo paso

Pedido directo del cliente, de usabilidad: matricular un estudiante
nuevo sin acudiente todavía registrado obligaba a tres viajes separados
— crear estudiante en `/admin/estudiantes/nuevo`, crear acudiente en
`/admin/acudientes/nuevo`, volver a la ficha del estudiante a
vincularlos — antes de siquiera poder llegar a `/admin/matriculas/nuevo`
a matricular. Incómodo porque en la práctica estudiante y acudiente casi
siempre se dan de alta juntos, nunca por separado.

### Qué se construyó

Solo frontend — ningún endpoint nuevo, la pantalla ahora orquesta en
secuencia los mismos tres que ya existían (`POST /students`, `POST
/guardians`, `POST /students/{id}/guardians`) antes de `POST
/enrollments`, todos ya con sus propios anti-IDOR/validaciones.

- `/admin/matriculas/nuevo` rediseñada como un único formulario con tres
  bloques — Estudiante, Acudiente, Matrícula — en vez de una sola
  pregunta ("¿qué estudiante?"):
  - **Estudiante**: "Ya existe" (buscador, como antes) o "Nuevo" (los
    mismos campos que `/admin/estudiantes/nuevo`, inline).
  - **Acudiente**: "Vincular después" (comportamiento de siempre, el
    caso de un estudiante que ya tiene acudientes), "Ya existe"
    (buscador + parentesco) o "Nuevo" (los mismos campos que
    `/admin/acudientes/nuevo`, inline, + parentesco).
  - **Matrícula**: año académico y curso, igual que antes.
- Al enviar: crea lo que haga falta (estudiante y/o acudiente), los
  vincula si corresponde, y recién ahí crea la matrícula — un solo clic,
  no cuatro pantallas.
- **Manejo de fallas parciales**: si algo falla a mitad de camino (ej.
  el acudiente ya existe con ese documento y el backend lo rechaza con
  `409`), el mensaje de error deja explícito qué ya quedó creado y da un
  link directo a la ficha del estudiante para continuar manualmente
  desde ahí — nunca se pierde el trabajo ya confirmado ni se deja a la
  Directora sin saber qué pasó.
- **Bug de paginación heredado, corregido de encargo**: el `<select>`
  de estudiante de esta pantalla nunca se migró a `StudentPicker` en la
  Fase 23 (se migró en boletines/certificados/cartera, esta se quedó
  afuera por descuido) — con 500+ estudiantes, la mayoría no aparecían
  en el desplegable. Corregido de paso al reconstruir la pantalla.
- `GuardianPicker` (nuevo, `frontend/components/`) — mismo patrón que
  `StudentPicker` (buscador con debounce contra `GET /guardians?q=...`),
  para el modo "acudiente ya existe".

### Validado en un navegador real

Contra el stack completo en Docker: estudiante nuevo + acudiente nuevo
en el mismo envío → confirmado con `GET /students/{id}/guardians` que
el vínculo quedó real (parentesco correcto, no solo la pantalla
redirigiendo) → matrícula creada y visible tras un reload. Repetido con
estudiante y acudiente **existentes** vía los buscadores, confirmando
que ese camino (el que ya funcionaba) sigue intacto. `lint`/
`type-check` limpios; el `build` de producción se corrió contra el
mismo contenedor que tiene `next dev` corriendo y corrompió el caché de
Turbopack de una ruta (`/admin/matriculas/nuevo` quedó sirviendo la
versión vieja hasta reiniciar el contenedor) — anotado para no repetir:
de acá en adelante, validar con `lint`/`type-check` alcanza, `build` de
producción no se corre más contra un contenedor con `dev` activo.

Nuevo spec E2E committeado, `frontend/e2e/matricula-wizard.spec.ts`
(mismo patrón que la Fase 28): estudiante y acudiente nuevos, matrícula
creada, vínculo confirmado contra el backend real, persistencia
confirmada tras un reload. **8/8 tests de Playwright pasando** (los 7 de
la Fase 28 + este).

### Hallazgo colateral, no corregido (bajo impacto)

Durante esta validación apareció en los logs del backend un
`IntegrityError` real (`UniqueViolationError` en `message_reads`) en
`mark_conversation_read` — misma familia de bug que el de la Fase 28
(dos llamadas casi simultáneas al montar `/portal/mensajes`, otra vez
React StrictMode en dev), pero benigno: el frontend ya ignora el error
de esa llamada (`.catch(() => {})`) y no hay impacto visible para el
acudiente. Documentado para una futura fase de hardening de mensajería,
no corregido ahora por estar fuera del pedido de esta fase.

### Sigue pendiente después de la Fase 30

- Los mismos de siempre: más de un color personalizable, paginación de
  eventos/mensajería/galería, cobertura E2E de roles/usuarios/auditoría/
  certificados/marca.
- ~~Hallazgo colateral de `mark_conversation_read`~~ — **corregido** en
  la Fase 31 (ver abajo).

## Fase 31 — Auditoría de "¿qué falta?" y corrección de dos hallazgos

El cliente pidió un inventario completo de pendientes ("¿qué temas
faltan?") y después pidió empezar a corregirlos. Se compiló el
inventario completo (deuda técnica, recortes de alcance acordados,
funcionalidad del requerimiento original nunca construida, e
infraestructura de producción pendiente) y se resolvieron los dos ítems
de menor riesgo y mayor valor inmediato: la documentación de seguridad
desactualizada y la condición de carrera de bajo impacto que había
quedado documentada, no corregida, al cierre de la Fase 30.

### `SECURITY.md` actualizado hasta la Fase 30

Se había quedado congelado en la Fase 19 — no reflejaba los 3 hallazgos
críticos de aislamiento multi-tenant de la Fase 25, el hardening
anti-IDOR de la Fase 27, ni el fix de mensajería de la Fase 28. Riesgo
real: alguien de seguridad podía leer una versión del estado que ya no
era cierta desde hacía 5 fases. De paso se encontró y corrigió un bug
del propio documento: el título "Incidente detectado en la Fase 5"
aparecía **dos veces**, la segunda con contenido que no tenía nada que
ver (recordatorios generales de buenas prácticas, no un incidente) —
probablemente un copy-paste de la plantilla de sección que nadie
renombró. Se agregaron también dos filas nuevas a la tabla de amenazas
(fuga cross-tenant, condiciones de carrera/TOCTOU) para que el
documento hable el mismo idioma que las fases recientes.

### Condición de carrera en `mark_conversation_read` (hallazgo de la Fase 30)

Mismo patrón exacto que el fix de mensajería de la Fase 28
(`get_or_create_conversation_for_padre`), pero más simple: `MessageRead`
ya tiene una primary key compuesta (`message_id`, `user_id`) que actúa
como restricción única — no hizo falta ninguna migración nueva, solo
capturar el `IntegrityError` que la base de datos ya lanzaba sin que
nadie lo manejara. `mark_conversation_read` ahora descarta ese intento
(y hace `rollback`) en vez de propagar un 500: si dos requests casi
simultáneos calculan el mismo conjunto de "no leídos" antes de que
ninguno confirme su `INSERT`, el segundo pierde la carrera pero el
efecto que le importa al usuario (esos mensajes marcados como leídos)
ya lo logró el primero.

Test de regresión nuevo en `test_messaging.py`, mismo truco
determinista que el de la Fase 28 (evitar corrutinas/timing real, que
resultó frágil esa vez): se inserta directamente la fila "ganadora" como
si otro request ya la hubiera confirmado, y se parchea
`list_unread_message_ids` para que este request la vea igual como "no
leída" — reproduce el efecto observable exacto de la carrera real, sin
pelear con el pool de conexiones async de SQLAlchemy. Confirmado
revirtiendo el fix a mano: el test revienta con el mismo `IntegrityError`
real que apareció en los logs durante la validación de la Fase 30.
**203/203 tests de backend pasando**, `ruff`/`black`/`mypy app`
limpios.

### Sigue pendiente después de la Fase 31

El resto del inventario compilado para el cliente, sin tocar todavía:
más de un color personalizable, paginación de eventos/mensajería/
galería, cobertura E2E de roles/usuarios/auditoría/certificados/marca,
Portal Docente/Portal Estudiante (nunca construidos, el requerimiento
original los marca como "futuro"), sistema de notificaciones de negocio,
`must_change_password` sin ningún flujo que lo active, configuración
institucional sin endpoint API, y todo lo de infraestructura de
producción (despliegue real, monitoreo externo, CI de E2E).

## Fase 32 — `useCurrentUser()` compartido entre pantallas

Sigue con el inventario de la Fase 31. Cierra el pendiente más antiguo
de la lista, arrastrado sin resolver desde la Fase 18: `AdminShell`/
`PortalShell` y cada página que también usa `useCurrentUser()` (ej.
`/admin/marca`, `/admin/mensajeria/{id}`, `/portal/mensajes`) hacían
cada una su propio `GET /api/v1/auth/me`, sin caché ni estado
compartido entre ellas.

### Qué se construyó

- `lib/useCurrentUser.tsx` (renombrado desde `.ts`: ahora tiene JSX) —
  gana `CurrentUserProvider`, un contexto de React que hace el fetch
  una sola vez. `useCurrentUser()` mantiene exactamente la misma firma
  y forma de retorno de siempre (`{status, user}`), así que **ninguno**
  de los 6 archivos que ya lo consumían necesitó cambios — internamente
  ahora lee del contexto si hay un `CurrentUserProvider` ancestro, o
  sigue haciendo su propio fetch si no lo hay (para no romper páginas
  como `/cambiar-contrasena`, alcanzable tanto por Director como por
  Acudiente, fuera de los árboles `/admin` y `/portal`).
- `app/admin/layout.tsx` y `app/portal/layout.tsx` (nuevos) — envuelven
  esas dos rutas con `CurrentUserProvider`. No existía ningún layout
  propio para `/admin`/`/portal` antes de esto (solo el `layout.tsx`
  raíz), así que esto es una capa nueva en el árbol de Next.js, no una
  modificación de una existente.

### Validado en un navegador real

Contra el stack completo en Docker, contando llamadas de red reales a
`/api/v1/auth/me` con Playwright (no asumiendo por el código): en
`/admin/marca` (el caso con más duplicación real — `AdminShell` y la
propia página, ambos usando el hook) pasó de **6 llamadas** a **2**
antes/después del fix — las 2 restantes son el doble-montaje de efectos
de React StrictMode en dev (mismo mecanismo de siempre, no un problema
nuevo), no dos sitios de fetch independientes. `/cambiar-contrasena` y
`/portal` (un solo punto de llamada cada uno, nada que deduplicar) se
mantuvieron exactamente iguales en ambas corridas — confirma que el
fallback para páginas fuera de `/admin`/`/portal` sigue funcionando sin
cambios. `lint`/`type-check` limpios, los 8 tests de Playwright
(Fases 28 y 30) siguen pasando sin cambios.

### Sigue pendiente después de la Fase 32

El resto del inventario de la Fase 31, sin tocar: más de un color
personalizable, paginación de eventos/mensajería/galería, cobertura E2E
de roles/usuarios/auditoría/certificados/marca, Portal Docente/Portal
Estudiante, sistema de notificaciones de negocio, `must_change_password`
sin flujo que lo active, configuración institucional sin endpoint,
infraestructura de producción.

## Fase 33 — Super Admin de plataforma

Pedido explícito del cliente: al ser un SaaS multi-tenant, hace falta un
rol por encima de los Directores que gestione las instituciones mismas
(altas, suspensión) y sus permisos globales — hasta ahora no existía
ninguna cuenta con visión cross-tenant, ni siquiera de solo lectura.
Antes de construir se resolvieron tres decisiones de arquitectura con el
cliente (`AskUserQuestion`): el Super Admin es una **cuenta especial sin
institución** (no una institución ficticia "plataforma"); su alcance
inicial cubre **listar instituciones, suspender/activar una, y ver los
Directores de cada una**; y las materias de un profesor (ver Fase 34)
usan el modelo de **catálogo institucional**.

### Backend

- `User.institution_id` y `Role.institution_id` pasan a `int | None` —
  nullable únicamente para el rol global `SUPERADMIN` (sin institución).
  Cascada de ~94 errores de `mypy` resuelta con un helper reusable
  (`require_institution_id(user) -> int` en `app/core/deps.py`, y su
  equivalente `_require_role_institution_id` en `app/services/roles.py`
  para `Role`) que estrecha el tipo con un `assert` explícito en vez de
  asumirlo — documentado en el propio helper por qué SUPERADMIN es el
  único caso nulo y por qué nunca llega a un endpoint de dominio.
- `Institution.status` (`ACTIVA`/`SUSPENDIDA`) — login rechazado con
  `403` si la institución del usuario está suspendida
  (`InstitutionSuspendedError`).
- Permiso nuevo `platform:manage`, exclusivo del rol global `SUPERADMIN`
  — excluido a propósito del conjunto "todos los permisos" que
  `seed_default_roles` le da a DIRECTOR (si no, cualquier institución
  nueva le daría a su Director acceso a gestionar la plataforma
  completa).
- `GET /platform/institutions` (lista todas las instituciones + sus
  Directores), `POST /platform/institutions/{id}/status` (suspender/
  activar) — ambos exigen `platform:manage`.
- `app/repositories/platform.py` — únicas consultas legítimamente
  cross-tenant del sistema, documentadas como tal.
- Dos bugs de `MissingGreenlet` encontrados y corregidos durante la
  construcción (uno en el `Role` recién creado de
  `seed_platform_role`, otro **preexistente y latente** en
  `roles_repo.get_by_name`, que nunca precargaba `.permissions` — violaba
  la propia garantía de idempotencia de `scripts/seed.py` desde antes de
  esta fase, solo nunca se había vuelto a correr el seed dos veces contra
  una institución ya sembrada hasta ahora).
- 6 tests nuevos en `test_platform.py`. **209/209 tests de backend
  pasando**, `ruff`/`black`/`mypy app` limpios (115 archivos).

### Frontend

- `/plataforma` (nuevo, con su propio `PlataformaShell`) — tabla de
  instituciones con su estado y Directores, botón para suspender/
  activar. `landingPathForRole` redirige `SUPERADMIN` acá tras el login.
- `AdminShell`/`PortalShell` y `/admin/marca` — guardas defensivas para
  `institution: null` (antes asumían que siempre existía).

### Validado

Backend probado con `pytest` + verificación manual vía `curl`/navegador
del rechazo de login al suspender una institución. Usuario de muestra:
`superadmin@happyface.internal` / `CambiarAhora123!`.

### Sigue pendiente después de la Fase 33

Todo lo del inventario de la Fase 31 que seguía sin tocar, más lo nuevo
que esta fase deja explícito: el Super Admin hoy solo lista/suspende
instituciones y ve Directores — no puede editarlos, no hay alta de
Super Admins adicionales desde ningún flujo (a propósito, ver el
comentario en `seed_platform_role`), y no hay pantalla de auditoría
cross-tenant para sus propias acciones.

## Fase 34 — Materias, asignación de profesores y notas (backend
completo; frontend pendiente para mañana)

Pedido explícito del cliente, en el mismo mensaje que motivó la Fase 33:
que exista una sesión de Docente, que los profesores puedan tener uno o
varios cursos y una o varias materias a cargo, y que puedan cargar las
notas de sus estudiantes — más un usuario de muestra por cada rol
(Super Admin, Director, Docente, Padre) para poder ver el flujo completo
de punta a punta. El modelo de materias (catálogo institucional,
decisión ya tomada en la Fase 33) es la base de esta fase.

### Backend — completo y verificado

- `Subject` (materia, catálogo por institución), `TeacherAssignment`
  (un Docente asignado a una combinación curso+materia — un profesor
  puede tener varias filas, una por cada curso/materia a su cargo) y
  `Score` (nota estructurada de un estudiante en una materia+periodo,
  `Numeric(5,2)`, escala 0-100 amplia a propósito para no asumir la
  política de calificación de ninguna institución real) —
  `backend/app/db/models/grading.py`, migración `e549fc129445`.
- `app/services/authorization.user_can_grade` — primitiva anti-IDOR
  nueva, siguiendo el mismo patrón que `user_can_view_student` (Fase 27):
  verifica `institution_id` **primero**, antes de cualquier lógica de
  rol — un DIRECTOR puede calificar cualquier curso+materia de su
  institución, un DOCENTE solo dentro de sus propias asignaciones
  (nunca por tener el rol en general). Se encontró y corrigió este mismo
  gap en el primer borrador propio, antes de escribir ningún test.
- `app/api/v1/grading.py` (nuevo router) — `POST/GET /subjects`,
  `POST /teacher-assignments`, `GET /teacher-assignments/me` (un Docente
  ve sus propias asignaciones sin necesitar permiso de dominio),
  `GET /courses/{id}/subjects/{id}/roster` (libro de calificaciones de
  un curso+materia+periodo, con la nota de cada estudiante si ya la
  tiene), `POST /scores` (crear o editar, upsert), `GET
  /students/{id}/scores` (boletín estructurado, protegido con
  `user_can_view_student`, el mismo guardián que ya protege boletines/
  cartera/matrículas — un Padre solo ve las notas de sus propios hijos).
- Permisos nuevos `scores:read`/`scores:write` — DOCENTE recibe ambos,
  PADRE solo `scores:read`; DIRECTOR los recibe automáticamente (recibe
  siempre "todos los permisos existentes", sin tocar
  `DEFAULT_ROLE_PERMISSIONS`).
- `scripts/seed.py` — usuario Docente de muestra
  (`docente@happyface.internal` / `CambiarAhora123!`) con una
  `TeacherAssignment` real (Jardín A + Matemáticas) y una nota de
  ejemplo ya cargada; el Guardian "Carlos Pérez", que desde la Fase 6
  nunca había tenido cuenta de acceso propia, ahora recibe una
  (`padre@happyface.internal` / `CambiarAhora123!`, vinculado vía
  `Guardian.user_id`).
- Mismo bug de `MissingGreenlet` de la Fase 33 encontrado por segunda
  vez, en un lugar distinto: `roles_repo.get_global_by_name` (usado por
  `seed_platform_role`) tampoco precargaba `.permissions` — apareció al
  re-correr el seed contra una base que ya tenía el rol `SUPERADMIN`
  creado. Corregido con el mismo `.options(selectinload(...))` que ya se
  había aplicado a `get_by_name` en la Fase 33; confirmado corriendo
  `scripts.seed` dos veces seguidas sin error.
- `mypy app scripts` (121 archivos), `ruff`, `black` limpios.

### Backend — completado al día siguiente: tests + endpoint admin de asignaciones

- 11 tests nuevos en `test_grading.py` (crear/listar materias, nombre
  duplicado, asignar Docente idempotente, rechazar rol no-Docente,
  Docente lista sus propias asignaciones, Docente califica su propia
  asignación y ve el roster, rechaza calificar una combinación no
  asignada, rechaza calificar sin matrícula para el periodo, Director
  califica cualquier asignación de su institución, Padre ve las notas de
  su hijo pero no las de un estudiante no vinculado, listado admin por
  institución). Un test más de anti-IDOR cross-institución para
  `user_can_grade` en `test_authorization.py`, mismo patrón que el resto
  de primitivas de la Fase 27.
- **Bug real encontrado por el primer test, no solo del test**:
  `grading_repo.get_teacher_assignment` no precargaba `.subject` —
  el propio endpoint de creación lo usa para recargar la asignación
  antes de responder, y sin el `selectinload` reventaba con
  `MissingGreenlet` en cuanto `TeacherAssignmentPublic.from_model` leía
  `obj.subject.name`. Corregido agregando la carga eager, igual que
  `list_assignments_for_teacher` ya hacía.
- `GET /teacher-assignments` (nuevo, `academic:read`) — vista
  administrativa de todas las asignaciones de la institución
  (opcionalmente filtrada por curso), con el email del Docente resuelto
  vía `JOIN` a `User` (mismo patrón que el email del actor en
  `AuditLog`, Fase 19) — sin este endpoint, el Director no tenía forma
  de ver quién está asignado a qué desde la pantalla de administración.
  `TeacherAssignmentPublic` gana el campo `teacher_email`.
- `GET /users` gana un filtro `role` opcional (`app.repositories.users.
  search`) — sin esto, el selector de Docentes de `/admin/materias`
  dependía de que la cuenta cayera dentro de los primeros 100 usuarios
  de la institución sin filtrar, algo que se rompía en la base de dev
  real (miles de cuentas de prueba acumuladas de fases anteriores).
- DOCENTE gana el permiso `academic:read` (antes solo lo tenían
  DIRECTOR/PADRE) — sin él, un Docente no podía ni siquiera listar los
  años académicos/periodos/cursos para elegir en qué periodo calificar.
- **224/224 tests de backend pasando**, `ruff`/`black`/`mypy app`
  limpios (119 archivos).

### Frontend — completado

- `frontend/lib/api.ts` — tipos y funciones para materias/asignaciones/
  notas; `landingPathForRole` redirige `DOCENTE` a `/docente`
  (antes caía en `/portal`, la vista de Acudiente).
- `/admin/materias` (nuevo) — catálogo de materias (crear/listar) +
  asignación de Docentes a curso+materia (selector de año→curso, materia,
  Docente por email, tabla de asignaciones vigentes del curso elegido).
- `components/DocenteShell.tsx` + `app/docente/layout.tsx` +
  `app/docente/page.tsx` (nuevos) — portal Docente de una sola pantalla
  ("Mis cursos"): elige una de sus asignaciones (curso+materia), año y
  periodo, ve el roster de estudiantes matriculados con su nota actual
  si ya la tiene, y la edita/guarda inline por fila.
  `frontend/components/DocenteShell.tsx` sigue el mismo patrón visual de
  header horizontal que `PortalShell` (no un sidebar como `AdminShell`:
  un Docente no administra la institución).
- `/portal/hijos/[id]` — nueva tarjeta "Notas" con el boletín estructurado
  del hijo (`GET /students/{id}/scores`), junto a Matrícula/Cartera/
  Boletines que ya existían.

### Validado en un navegador real

Flujo completo de punta a punta contra el stack en Docker (script de
Playwright ad-hoc, no committeado, igual que el resto de fases): Director
crea una materia nueva en `/admin/materias` → la asigna a
`docente@happyface.internal` en Jardín A → login como ese Docente en
`/docente` → elige la asignación nueva y el año/periodo → ve a "Juan
Pérez" en el roster (matriculado en ese curso) → carga una nota con
comentario → login como `padre@happyface.internal` → entra a su hijo
vinculado → ve la nota nueva **y** la nota de muestra del seed
(Matemáticas, cargada por `scripts/seed.py`) en la tarjeta "Notas" —
las tres cuentas (Director, Docente, Padre) encadenadas en un solo flujo
real, no cada una probada por separado.

Dos hallazgos durante esta validación, ninguno un bug de esta fase:
la base de dev tiene años académicos con `year` aleatorio (2000-9999)
acumulados de correr `pytest` cientos de veces a lo largo de todo el
proyecto (`tests.factories.create_academic_year`, documentado desde
que se escribió), y al menos un año perdió su flag `is_current` en
algún punto — cualquier pantalla que dependa de "el año actual" sin que
el usuario lo elija a mano puede mostrar un año de prueba random en vez
de 2026 en esta base de dev específica. No afecta a una institución real
(nunca corre `pytest` contra sus propios datos), documentado acá para no
sorprender a quien vuelva a validar manualmente en este mismo entorno.

### Sigue pendiente después de la Fase 34

- ~~Sin spec E2E de Playwright committeado para este flujo~~ —
  **construido** (`frontend/e2e/grading-flow.spec.ts`, ver el cierre de
  la Fase 35 más abajo).
- El resto del inventario de la Fase 31 que seguía sin tocar (paginación
  de eventos/mensajería/galería, Portal Estudiante, notificaciones de
  negocio, etc.) sigue igual — **más de un color personalizable y
  "mejorar el dashboard" se resuelven en la Fase 35** (ver abajo).

## Fase 35 — Marca aplicada a toda la app (no solo el sidebar), tipografía por institución y dashboard rediseñado

Feedback directo del cliente tras usar la Fase 26: pudo cambiar el color
del sidebar, pero "los botones, el tipo de letra... y otras cosas" seguían
con el turquí/tipografía de Happy Face fijos — la marca no se propagaba
más allá de `AdminShell`. Junto con eso, pidió mejorar el aspecto del
dashboard. Alcance acordado con el cliente (`AskUserQuestion`): reusar
`primary_color`/`accent_color` ya existentes en **toda la app** (sin
campos nuevos de color), tipografía desde una **lista curada de Google
Fonts** (nunca texto libre), y dashboard con **pulido visual + gráficos
reales**.

### Por qué no había hecho falta un color de botón aparte

`Button`/`Input`/`Select`/`Textarea` (en `components/ui.tsx`) nunca leían
la marca de la institución — tenían `bg-brand-turquoise-600` fijo a fuego,
mientras que `AdminShell` sí aplicaba `primary_color`/`accent_color` pero
solo al fondo del sidebar y al ítem activo del menú, con estilos inline
propios. La resolución elegida: variables CSS (`--tenant-primary`/
`--tenant-accent`) con su valor por defecto (turquí/amarillo de Happy
Face) declarado una sola vez en `globals.css`, y los tres Shells
(`AdminShell`/`PortalShell`/`DocenteShell`) las sobreescriben en su
contenedor raíz cuando la institución personalizó algo. Cascada normal de
CSS: cualquier `Button`/`Input`/`Select` que ya existía en cualquier
pantalla de `/admin`, `/portal` o `/docente` hereda la marca gratis, sin
tocar cada pantalla una por una. El hover del botón primario se calcula
con `color-mix(in srgb, var(--tenant-primary) 85%, black)` en vez de un
segundo color fijo — no hay forma de precomputar "más oscuro" de un hex
arbitrario elegido por el Director solo con CSS estático.

### Backend

- `Institution.font_family` (nullable, migración `d368be0206f6`) — guarda
  la **clave** de una fuente de un catálogo cerrado
  (`app.schemas.institution.FONT_CHOICES`: inter/poppins/nunito/lora/
  roboto/merriweather/montserrat), nunca el nombre de fuente libre: el
  frontend solo puede aplicar una fuente que haya empaquetado de
  antemano con `next/font/google` (sin red en runtime), así que un valor
  fuera del catálogo no tendría ninguna fuente real que mostrar —
  rechazado con `422` igual que un color inválido.
  `InstitutionBrandingPublic`/`InstitutionBrandingUpdate` lo exponen sin
  tocar `update_branding` (ya aplica cualquier campo del `model_dump`
  genéricamente).
- 2 tests nuevos en `test_institutions.py` (guardar una fuente válida,
  rechazar una desconocida). **222/222 tests de backend pasando**
  (antes de la fase de asignaciones, ver arriba — el número final fue
  224/224 con Fase 34 incluida), `ruff`/`black`/`mypy app` limpios.

### Frontend

- `frontend/lib/fonts.ts` (nuevo) — las 7 fuentes vía `next/font/google`,
  cada una expone una variable CSS (`--font-inter`, etc.); todas se
  cargan en `app/layout.tsx` (`<html className={FONT_VARIABLE_CLASSES}>`)
  para que la variable exista en toda la app, y `fontFamilyCss(key)`
  resuelve la clave guardada en el backend a la variable real (o
  `undefined` si es `null`/desconocida, cayendo a la tipografía de
  siempre).
- `components/ui.tsx` — `Button`/`LinkButton` (variante primaria),
  `Input`/`Textarea`/`Select` migrados de `brand-turquoise-*` fijo a
  `var(--tenant-primary)`. `Badge` y los colores de estado (rojo/
  amarillo semánticos de alerta/mora) **no** se tocaron a propósito: son
  significado, no branding — un tenant con color primario rojo no debe
  volver ambiguo un boletín en mora.
- `AdminShell`/`PortalShell`/`DocenteShell` — el contenedor raíz de cada
  uno declara `--tenant-primary`/`--tenant-accent`/`font-family` inline
  a partir de la institución del usuario actual; sin personalización,
  los tres valores caen a los defaults de `globals.css` (cero cambio
  visual para Happy Face y cualquier institución sin marca propia).
- `/g/[slug]/login` (login por tenant, antes de autenticar) — mismo
  mecanismo, resuelto contra la marca pública por slug en vez de la
  sesión.
- `/admin/marca` — nuevo campo "Tipografía" (`<Select>` con las 7
  opciones + "Predeterminada"), con una tarjeta de vista previa que
  renderiza un texto de muestra en la fuente elegida.
- `components/ui.tsx` gana `StatusBarList` — barra horizontal por
  estado, coloreada con el mismo criterio semántico que `Badge`
  (positivo=turquí, espera=amarillo, negativo=rojo, neutro=gris) pero en
  hex sólido pensado para relleno de barra, no para una píldora de
  fondo pálido. Paleta validada con
  `dataviz/scripts/validate_palette.js` (CVD y contraste OK; el amarillo
  usa el escalón 700, no el 500/600 del resto de la marca, porque es el
  único que pasa 3:1 de contraste como relleno sólido). Cada barra lleva
  su nombre de estado y su valor numérico al lado siempre — la identidad
  nunca depende solo del color, ni falta una leyenda aparte porque cada
  barra ya es autodescriptiva.
- `/admin` (dashboard) rediseñado: tarjetas de indicadores con borde
  superior de acento por tono, un ícono propio cada una (SVG inline,
  sin sumar una librería de íconos nueva), y las dos listas de "por
  estado" (estudiantes/matrículas) que antes eran un `<ul>` de texto
  plano ahora son gráficos de barra reales con `StatusBarList`.

### Validado

- Script de Playwright ad-hoc (no committeado): Director cambia el color
  primario a un color arbitrario (`#8E44AD`) y la tipografía a Poppins →
  guarda → el botón real "Guardar marca" (`<Button variant="primary">`)
  tiene `background-color` computado exactamente `rgb(142, 68, 173)`
  (no una aproximación visual) y el `font-family` computado del sidebar
  contiene "Poppins" — confirma que la propagación funciona de punta a
  punta, no solo en el código. Limpieza incluida en el propio script.
  De paso se encontró y limpió marca residual (`accent_color` en hex,
  sin fuente) que había quedado en Happy Face de una validación manual
  de una fase anterior sin limpiar del todo — ajeno a esta fase, no un
  bug introducido acá.
- Los 8 tests de Playwright committeados (Fases 13/28/30) siguen
  pasando corridos en serie — corridos con la paralelización por
  defecto (4 workers) 3 fallaron por contención de recursos contra el
  mismo stack compartido, no por una regresión real (confirmado
  corriéndolos de nuevo en serie, uno por uno y todos juntos).
- Captura de pantalla del dashboard rediseñado confirmada visualmente
  (jerarquía, íconos, barras por estado con valores legibles).

### Sigue pendiente después de la Fase 35

- El resto del inventario de la Fase 31 sin tocar: Portal Estudiante,
  notificaciones de negocio, `must_change_password` sin flujo que lo
  active, configuración institucional sin endpoint, infraestructura de
  producción — **paginación de eventos/mensajería/galería resuelta en
  la Fase 36** (ver abajo).
- Personalización de marca sigue limitada a `primary_color`/
  `accent_color`/`font_family` — no hay, por ejemplo, un color
  "secundario" distinto de acento, ni personalización de radios/
  sombras/densidad.
- El dashboard ganó gráficos de estado (barras), pero no series de
  tiempo (ej. ingresos por mes) — fuera de alcance de este pedido
  puntual, candidato a una fase futura si el cliente lo pide.
- ~~Sin spec E2E de Playwright committeado para marca/tipografía/
  dashboard~~ — **construido**: `frontend/e2e/grading-flow.spec.ts`
  (Director crea materia y asigna Docente → Docente califica → Padre ve
  la nota, encadenando las tres cuentas reales) y
  `frontend/e2e/branding.spec.ts` (color/tipografía elegidos en
  `/admin/marca` confirmados con el `background-color`/`font-family`
  **computado** de un botón real, no una inspección visual — con
  limpieza en un `finally` para dejar a Happy Face sin marca aunque una
  aserción falle a mitad de camino). **10/10 tests de Playwright
  pasando** corridos en serie (los 8 preexistentes + estos 2).

## Fase 36 — Paginación de eventos, mensajería y galería

Cierra el último punto del recorte de alcance explícito de la Fase 23
("eventos/mensajería/galería quedan fuera... hoy son listas chicas sin
problema real"). Elegido como siguiente tema por el cliente del
inventario de la Fase 31 que seguía abierto.

### Backend

- `GET /events`, `GET /albums` y `GET /conversations` pasan de devolver
  un array plano a `{items, meta: {page, page_size, total, pages}}`,
  mismo contrato que students/guardians/enrollments/cartera/usuarios/
  auditoría desde la Fase 23. `GET /albums/{id}/media` gana el mismo
  contrato (antes tampoco paginaba). `GET /conversations/{id}/messages`
  ya paginaba desde antes pero le faltaba el campo `pages` — inconsistencia
  encontrada de paso y corregida.
- **El obstáculo real no era el `LIMIT`/`OFFSET`**: la visibilidad de un
  PADRE para eventos/álbumes (`PUBLICO`/`SOLO_PADRES`/
  `CURSOS_ESPECIFICOS`) se resolvía trayendo TODAS las filas de la
  institución y filtrando en Python, "de una sola pasada" (decisión
  explícita documentada desde la Fase 12: "el volumen de una institución
  pequeña hace esto más simple"). Paginar sobre eso sin arreglarlo habría
  sido incorrecto: la página 1 de un PADRE podía salir vacía o repetida
  aunque sí tuviera contenido visible más adelante, y el `total` habría
  contado filas que ese PADRE ni siquiera puede ver. Se reescribió la
  regla como una expresión de SQLAlchemy (`_padre_visibility_filter` en
  `app.services.events`/`app.services.gallery`) que corre en el `WHERE`
  de la consulta, antes de contar y antes de paginar — mismo criterio que
  ya usaba el filtrado por acudiente de `students_repo.search` desde
  antes. Mensajería y "media de un álbum" no necesitaron este
  tratamiento: su visibilidad ya se resolvía en SQL (conversaciones) o de
  una vez por álbum antes de listar su contenido (media), nunca por fila.
- **Bug de ordenamiento encontrado por los tests nuevos, no solo de los
  tests**: `Album.created_at.desc()`/`Conversation.created_at.desc()` no
  alcanza para un orden determinístico entre dos filas creadas en la
  misma transacción — `now()` de Postgres es fijo al inicio de la
  transacción, no al momento de cada `INSERT`, así que dos álbumes
  creados en la misma transacción (como en un test) empatan y el
  desempate real queda en manos del plan de ejecución, no garantizado.
  Corregido agregando `Model.id.desc()` como desempate en eventos,
  álbumes y conversaciones.
- 8 tests nuevos (orden + `total`/`pages` para eventos/álbumes/
  conversaciones/media, y que el `total` de un PADRE sea estrictamente
  menor al de un Director cuando hay contenido oculto — la forma robusta
  de probar que el filtro de visibilidad corre antes de paginar sin
  depender de cuántas filas ya existan de corridas de test anteriores,
  ver la nota de la Fase 34 sobre la base de dev acumulando datos).
  **231/231 tests de backend pasando** (dos corridas consecutivas),
  `ruff`/`black`/`mypy app` limpios.

### Frontend

- `lib/api.ts` — `listEvents`/`listConversations`/`listAlbums`/
  `listAlbumMedia` devuelven ahora `{items, meta}` (reusan el `PageMeta`
  ya compartido en el frontend, a diferencia del backend donde cada
  dominio duplica su propio `PageMeta` — se mantuvo esa convención
  existente en vez de refactorizarla sin que nadie lo pidiera).
- `/admin/eventos`, `/portal/eventos`, `/admin/mensajeria`,
  `/admin/galeria`, `/portal/galeria` y `MediaGrid` (usado en la ficha de
  un álbum) ganan el componente `Pagination` ya existente, mismo patrón
  que `/admin/estudiantes` desde la Fase 23.
- `/admin/eventos/nuevo` redirige ahora al detalle del evento recién
  creado (`/admin/eventos/{id}`) en vez de al listado — mismo criterio
  que estudiantes/acudientes desde la Fase 23: con la lista ya paginada,
  un evento recién creado puede no estar en la primera página si ya hay
  eventos con fecha más próxima, así que asumir que aparece ahí dejó de
  ser seguro. `/admin/galeria` ya volvía a la página 1 al crear un álbum,
  así que no necesitó el mismo cambio.

### Validado

- `frontend/e2e/admin-core-flows.spec.ts` (Fase 18/28) necesitó el mismo
  ajuste que ya explicaba su propio comentario para estudiantes/
  acudientes: dejó de buscar el evento recién creado en el listado
  paginado y pasó a verificar el redirect directo a su detalle — la
  paginación de la Fase 36 exponía justo el caso que ese comentario ya
  advertía. Los 10 tests de Playwright committeados pasan corridos en
  serie (dos corridas consecutivas).
- `lint`/`type-check` del frontend limpios.

### Sigue pendiente después de la Fase 36

El resto del inventario de la Fase 31: Portal Estudiante, notificaciones
de negocio, `must_change_password` sin flujo que lo active, configuración
institucional sin endpoint, infraestructura de producción (despliegue
real, monitoreo externo, CI de E2E) — **los dos ítems bien acotados se
resuelven en la Fase 37** (ver abajo); Portal Estudiante e infraestructura
de producción necesitan alcance nuevo, no solo cerrar un hueco, así que
quedan para decidir con el cliente.

## Fase 37 — Forzar cambio de contraseña y configuración institucional (política de mora)

Cierra los dos ítems del inventario de la Fase 31 que eran "cerrar un
hueco ya existente" (campo/tabla/permiso ya armados, sin flujo real
encima) — a diferencia de Portal Estudiante y notificaciones de negocio,
que el propio `requerimientos.md` marca explícitamente como alcance
futuro ("Preparado para implementar posteriormente" / "Portal estudiante
futuro") y necesitan una decisión de producto nueva antes de construirse,
no solo terminar algo a medias.

### Forzar cambio de contraseña

`must_change_password` existía desde la Fase 4 (el campo, el bloqueo en
`get_current_active_user`, y la pantalla `/cambiar-contrasena`) pero nada
en el sistema lo encendía nunca en una cuenta ya activa — solo se
apagaba, al crear la cuenta o al cambiar la contraseña. Sin esto, un
Director no tenía forma de reaccionar ante una contraseña de un Docente
que sospecha comprometida.

- `POST /api/v1/users/{id}/force-password-change` (nuevo, `users:manage`)
  — mismo patrón exacto que `POST /users/{id}/status` (Fase 19): busca al
  usuario en la propia institución, prohíbe forzárselo a sí mismo
  (`SelfPasswordChangeError`, mismo criterio que `SelfStatusChangeError`),
  prende la bandera, deja auditoría (`user_password_change_forced`).
  Nunca genera ni conoce una contraseña nueva — la persona sigue
  definiendo la suya, mismo principio que el resto de los flujos de
  activación/recuperación.
- **Efecto inmediato sin invalidar la sesión**: `get_current_user` ya
  recargaba el usuario desde la base en cada request (no confiaba en el
  blob de Redis) desde la Fase 4 — así que forzar la bandera aplica desde
  el siguiente request autenticado de esa persona, sin desloguearla a la
  fuerza primero. Confirmado con un test que fuerza la bandera, prueba
  que el Docente queda bloqueado (`403`) en su siguiente request real, y
  que cambiar su contraseña de verdad lo desbloquea.
- `/admin/usuarios` — botón "Forzar cambio de contraseña" por fila
  (oculto en la propia fila del actor, mismo criterio que el backend), que
  pasa a mostrar "Cambio de contraseña pendiente" mientras la bandera
  sigue encendida.
- 3 tests nuevos en `test_users.py`.

### Configuración institucional (política de mora)

El modelo `Setting` (clave-valor, JSONB) existía desde la Fase 4 con un
docstring que decía "ver `app.services.settings`" — un módulo que nunca
se llegó a crear. Todo lo que tocaba `Setting` era de solo lectura
(`settings_repo.get_value`, consumido únicamente por
`billing.get_grace_days`) más una única escritura, la del propio
`scripts/seed.py` al sembrar la institución. El permiso `settings:manage`
ya existía sembrado y hasta se exigía en dos endpoints reales — pero
ambos eran de marca (`PATCH /institutions/me`, logo), nunca de
`Setting`: el permiso existía con el nombre correcto atado al feature
equivocado.

- `app/services/settings.py` (nuevo — el módulo que el docstring del
  modelo ya prometía) — `get_mora_policy`/`update_mora_policy`. Expone
  **solo** `grace_days`, el único campo que algún código lee de verdad
  (`billing.get_grace_days`); `auto_block`/`blocked_actions` quedan fijos
  en su default (`False`/`[]`), nunca editables — la decisión de negocio
  aprobada (ver ARCHITECTURE.md) es mora con aviso + cartera, sin bloqueo
  automático todavía, así que exponer un toggle para algo que ningún
  código lee habría sido un control que miente sobre lo que hace.
- `GET/PATCH /api/v1/settings/mora-policy` (nuevo router), bajo
  `settings:manage` — la primera vez que ese permiso protege algo que
  realmente es configuración, no marca.
- `settings_repo` gana `set_value` (upsert) — antes solo tenía lectura.
- `/admin/configuracion` (nuevo) — un campo, "Días de gracia antes de
  mora", con su explicación de que hoy la mora solo avisa, no bloquea
  nada. Nuevo ítem "Configuración" en el nav de `AdminShell`.
- 6 tests nuevos en `test_settings.py` (default cuando nunca se
  configuró, actualizar y que persista, rechazar negativo/irrazonablemente
  grande, aislamiento por rol, auditoría).

### Validado

Script de Playwright ad-hoc (no committeado): Director fuerza el cambio
de contraseña a un Docente invitado y activado de verdad en el mismo
test (no la cuenta compartida del seed, para no romper otros specs que
dependen de su contraseña) → el Docente cae en `/cambiar-contrasena` al
intentar loguearse → editar y persistir `grace_days` en
`/admin/configuracion`, confirmado tras un reload completo de página.
**240/240 tests de backend pasando**, `ruff`/`black`/`mypy app` limpios
(122 archivos). Los 10 tests de Playwright committeados (Fases 13/28/30/
34/35) siguen pasando corridos en serie.

### Sigue pendiente después de la Fase 37

Portal Estudiante, notificaciones de negocio e infraestructura de
producción — los tres necesitan una decisión de alcance con el cliente
antes de construirse, no solo cerrar un hueco (ver el motivo de cada uno
al principio de esta fase). **Portal Estudiante se resuelve en la Fase
38** (ver abajo).

## Fase 38 — Portal Estudiante

El rol ESTUDIANTE existía sembrado desde la Fase 4 con un solo permiso
(`reports:read`) pero sin ningún flujo de alta ni pantalla — el propio
`requerimientos.md` lo marca "preparado para implementar posteriormente".
Antes de construir se resolvieron dos decisiones con el cliente
(`AskUserQuestion`): la cuenta se crea con el mismo patrón que un
Acudiente (el Director le agrega un correo al estudiante desde su ficha y
dispara la invitación), y el portal muestra notas (Score, Fase 34),
eventos/galería de su curso, y su matrícula actual — explícitamente sin
cartera/pagos (eso queda solo para el Acudiente) ni boletines PDF.

### El obstáculo real: las primitivas anti-IDOR asumían solo dos casos

`user_can_view_student`/`user_can_view_event`/`user_can_view_album`
estaban escritas como "PADRE ve solo lo suyo, cualquier otro rol ve
todo" — ese "cualquier otro rol" incluía implícitamente a un futuro
ESTUDIANTE, que habría visto **todos** los estudiantes/eventos/álbumes de
la institución en vez de solo los suyos. Corregido agregando una rama
ESTUDIANTE explícita a cada una de las tres, antes de la rama genérica de
personal — mismo criterio que ya usa la Fase 27 (verificar pertenencia
real, nunca confiar en el rol solo). Para eventos/galería, un ESTUDIANTE
sigue además una regla propia distinta a la de PADRE: `SOLO_PADRES`
**nunca** es visible para un estudiante, sin importar su matrícula — es
literalmente lo que significa el nombre del valor. Confirmado con tests
que verifican explícitamente esa exclusión (`test_events.py`/
`test_gallery.py`), algo que un PADRE sí puede ver.

También se encontró y corrigió de encargo que dar `students:read` a
ESTUDIANTE habría abierto `GET /students` (el listado completo) sin
filtrar — ese permiso es indispensable para que un estudiante pueda
llamar `GET /students/{su_propio_id}`, pero el endpoint de listado nunca
tenía un caso para este rol. Se agregó el mismo tipo de scoping por rol
que ya existía para PADRE (devolver solo el propio registro, nunca la
lista completa).

### Backend

- `Student` gana `user_id` (nullable, único) y `email` — mismo patrón
  exacto que `Guardian.user_id`/`email`, migración `e7d96b7fe44e`.
- `app.services.students` gana `request_account_creation`/
  `activate_account`, copiados función por función de
  `app.services.guardians` con su propio salt
  (`student-account-activation`) — un token de un tipo de cuenta nunca
  sirve para activar otro.
- `POST /students/{id}/create-account` y `POST /auth/activate-student-
  account` (nuevos), mismo contrato que sus equivalentes de Acudiente.
- `enrollments_repo.list_course_ids_for_student` (nuevo) — equivalente a
  `list_course_ids_for_guardian` pero sin el `JOIN` a `StudentGuardian`
  (el estudiante es dueño directo de su matrícula). Los filtros de
  visibilidad en SQL de eventos/galería (Fase 36) ganan una rama
  `_estudiante_visibility_filter` paralela a `_padre_visibility_filter`.
- `DEFAULT_ROLE_PERMISSIONS["ESTUDIANTE"]` pasa de `["reports:read"]` a
  incluir también `students:read`, `enrollments:read`, `scores:read`,
  `events:read`, `gallery:read`.
- `scripts/seed.py` — el estudiante de muestra ya sembrado ("Juan Pérez")
  recibe su propia cuenta (`estudiante@happyface.internal` /
  `CambiarAhora123!`), reusando la nota de Matemáticas ya cargada desde
  la Fase 34 para poder verla de inmediato en el portal nuevo.
- 3 tests nuevos en `test_students.py` (correo obligatorio para invitar,
  flujo completo de activación + acceso acotado a sí mismo, no se puede
  invitar dos veces), 1 en cada uno de `test_events.py`/`test_gallery.py`
  (exclusión de `SOLO_PADRES` + inclusión de `PUBLICO`/curso propio).
  **245/245 tests de backend pasando** (dos corridas consecutivas),
  `ruff`/`black`/`mypy app` limpios (124 archivos).

### Frontend

- `/admin/estudiantes/{id}` — nueva tarjeta "Cuenta del estudiante"
  (correo editable + botón de invitación), mismo patrón que la ficha de
  Acudiente.
- `components/EstudianteShell.tsx` + `app/estudiante/layout.tsx` (nuevos)
  — mismo patrón visual que `PortalShell`, pero con su propio nav
  (Inicio/Eventos/Galería, sin "Mensajes" ni "Mis hijos": un estudiante
  es una sola persona, no una lista, y no tiene mensajería con dirección
  en este alcance).
- `app/estudiante/page.tsx` (Inicio: matrícula actual + notas),
  `app/estudiante/eventos/page.tsx`, `app/estudiante/galeria/page.tsx` +
  `[id]/page.tsx` (reusa `MediaGrid`, ya paginado desde la Fase 36) —
  todos consumen los mismos endpoints ya filtrados por rol en el backend,
  sin lógica de visibilidad nueva en el frontend.
- `activateAccount()` en `lib/api.ts` gana un tercer intento en cadena
  (acudiente → personal → estudiante) para el mismo token pelado.

### Validado

`frontend/e2e/estudiante-flow.spec.ts` (nuevo, committeado): el
estudiante de muestra ve su propia matrícula/notas/eventos/galería: y un
Director invita a un estudiante nuevo de punta a punta (crear → agregar
correo → invitar → activar con el token real del log de desarrollo →
loguearse → ver solo lo suyo). **12/12 tests de Playwright pasando**
corridos en serie (los 10 preexistentes + este archivo).

### Sigue pendiente después de la Fase 38

~~Notificaciones de negocio~~ e infraestructura de producción — ambos
necesitan una decisión de alcance con el cliente antes de construirse.
El resto del inventario de la Fase 31: `must_change_password`/
configuración institucional ya resueltos (Fase 37); paginación de
eventos/mensajería/galería ya resuelta (Fase 36). Notificaciones de
negocio: construidas en la Fase 39.

## Fase 39 — Notificaciones de negocio

La sección 23 del requerimiento pedía "preparar arquitectura" para
notificaciones internas + email (WhatsApp/Push explícitamente
"futuro"), con ejemplos concretos: nuevo boletín, nuevo mensaje,
mensualidad generada/vencida, evento próximo, documento pendiente. El
modelo `Notification` existía desde el esquema inicial pero sin un solo
uso real en toda la base de código — esta fase le construyó encima el
feed interno, el canal de email, y cableó los disparadores con
audiencia resoluble sin necesitar un scheduler nuevo.

### Diseño: reutilizar el patrón de "recalcular al acceder", no un cron

`billing_service.refresh_overdue_charges` ya resolvía "mensualidad
vencida" sin un cron real (se recalcula cada vez que alguien pide
cartera/refresca, política ya aprobada — ver `ARCHITECTURE.md`). Se
reusó exactamente ese mismo punto para notificar en el momento en que
un cargo pasa a `VENCIDA`, en vez de agregar infraestructura de tareas
programadas nueva solo para esto. "Evento próximo" (un recordatorio
N días antes) sí necesitaría un scheduler real que este stack no tiene
— se implementó en su lugar "nuevo evento" (aviso inmediato a la
audiencia del evento en el momento de crearlo), y se dejó "documento
pendiente" sin disparador propio: no hay un momento único y claro en el
dominio actual para dispararlo (a diferencia de los otros cinco), así
que se prefirió no inventar uno en vez de forzar un mal ajuste.

### El obstáculo real: notificar "a todos los DIRECTOR" no escala igual en dev que en producción

La primera versión de `notify_many` hacía un `INSERT` + `flush` por
destinatario dentro de un loop. En producción una institución tiene
unos pocos DIRECTOR — pero la institución "happy-face" sembrada
acumula **690 cuentas DIRECTOR** de meses de corridas de tests
(`create_user(role_name="DIRECTOR")` nunca se limpia entre corridas,
característica ya conocida de este entorno). Enviar un solo mensaje
como Acudiente pasó a disparar 690 round-trips secuenciales a la base,
suficientemente lento como para que specs de Playwright completamente
ajenas a mensajería (`admin-core-flows`, `matricula-wizard`) empezaran
a fallar por `networkidle`/timeout al competir por el pool de
conexiones del engine async. Corregido reescribiendo `notify_many` para
un único `INSERT` masivo (`sqlalchemy.insert(Notification)` con una
lista de filas) en vez de N inserciones individuales — el mismo cambio
que ya hizo repetible el patrón "una acción, un round-trip" en otras
fases. El envío de email sigue siendo un loop (best-effort, nunca
bloquea la notificación interna si falla), pero ya no hace un INSERT
por cada vuelta.

### Otro hallazgo: mis propios correos de "envío" rompían un patrón de test compartido por 14 archivos

Muchos tests (`test_authorization.py`, `test_events.py`,
`test_guardians.py`, etc.) extraen un token de activación con
`next(line for line in caplog.text.splitlines() if "[DEV EMAIL]" in
line)` — el **primer** renglón que matchea. Con las notificaciones por
email de esta fase, una acción anterior en el mismo test (ej. crear un
evento público) ahora también deja renglones "[DEV EMAIL]" en el log
*antes* del correo de activación real, así que ese `next(...)` empezó a
devolver el correo equivocado. Corregido en los 14 archivos
cambiando el patrón a la **última** coincidencia
(`reversed(caplog.text.splitlines())`) — válido en todos los casos
porque la extracción siempre ocurre inmediatamente después de la
acción que dispara el correo que se quiere leer, nunca antes.

### Backend

- `Notification` gana `read_at` (nullable) — cada notificación es de un
  solo usuario, a diferencia de `Message`/`MessageRead` no hace falta
  una tabla de lectura aparte. Migración `a1c2e3f4b5d6`.
- `app.repositories.notifications` / `app.services.notifications`
  (nuevos): `notify_many` (INSERT masivo + email best-effort),
  `list_notifications`, `get_unread_count`, `mark_as_read`,
  `mark_all_as_read`. `mark_as_read`/`mark_all_as_read` confirman su
  propia transacción (mismo motivo que
  `messaging_service.mark_conversation_read`: no pasan por
  `record_audit_event`).
- `GET/POST /notifications*` (nuevo router) — cualquier cuenta
  autenticada ve **solo las suyas** (`user_id` del token de sesión), sin
  necesitar ningún permiso de rol nuevo.
- Disparadores cableados dentro de los servicios existentes (mismo
  punto donde ya se llama `record_audit_event`, misma transacción):
  `messaging_service.send_message` (a la Dirección si escribió un
  Acudiente, al Acudiente participante si escribió Dirección),
  `billing_service.create_charge` (mensualidad generada) y
  `refresh_overdue_charges` (mensualidad vencida, al transicionar a
  `VENCIDA`), `reports_service.upload_report` (nuevo boletín),
  `events_service.create_event` (nuevo evento, audiencia resuelta según
  `visibility` — reverso de los filtros de visibilidad SQL ya
  existentes de la Fase 36/38: `PUBLICO`→Padres+Estudiantes,
  `SOLO_PADRES`→solo Padres, `CURSOS_ESPECIFICOS`→acudientes/estudiantes
  matriculados en esos cursos).
- `guardians_repo.list_user_ids_for_student`,
  `enrollments_repo.list_guardian_user_ids_for_courses`/
  `list_student_user_ids_for_courses`, `users_repo.list_emails_by_ids`
  (nuevos) — resuelven audiencia sin N+1.
- `test_notifications.py` (nuevo, 8 tests: mensaje→notifica al otro
  lado, marcar leída/todas, anti-IDOR de marcar-como-leída ajena,
  mensualidad generada/vencida, boletín nuevo, evento `SOLO_PADRES`
  excluye Estudiante). **253/253 tests de backend pasando**,
  `ruff`/`black`/`mypy app` limpios (127 archivos).

### Frontend

- `components/NotificationBell.tsx` (nuevo) — campana con contador de
  no leídas (poll cada 30s), panel desplegable, marcar una o todas como
  leídas. Se ancla `left-0` en el sidebar oscuro de `AdminShell` (queda
  cerca del borde izquierdo de la pantalla; anclar a la derecha lo
  sacaba del viewport) y `right-0` en el header claro de
  `PortalShell`/`DocenteShell`/`EstudianteShell`.
- Cableado en los 4 shells.

### Validado

`frontend/e2e/notifications.spec.ts` (nuevo, committeado): un Acudiente
le escribe a Dirección, el Director ve subir el contador y lee el
mensaje en la campana. **13/13 tests de Playwright pasando** corridos
en serie — corridos en paralelo (el `workers` por defecto de Playwright,
no `fullyParallel`) se vieron fallas intermitentes preexistentes por
carreras entre specs sobre las mismas cuentas sembradas
(`director@happyface.internal`/`padre@happyface.internal`), confirmado
corriendo el mismo lote con `--workers=1` sin ninguna falla — no es una
regresión de esta fase.

### Sigue pendiente después de la Fase 39

Infraestructura de producción — necesita que el cliente elija
proveedor/dominio y entregue credenciales antes de poder ejecutarse
(deploy/monitoreo ya documentados y probados en dev, nunca contra un
VPS real). Mensajería Docente↔Padre/Docente↔Estudiante/
Director↔Docente (`requerimientos.md` §22, marcada "posteriormente",
nunca construida). ~~Super Admin de plataforma incompleto desde la Fase
33 (no edita instituciones~~ — resuelto en la Fase 40 (~~ni crea otros
Super Admin~~: a propósito, ver Fase 40). Cobertura E2E floja en
roles/usuarios/auditoría/certificados/materias(admin)/configuración
(`plataforma` ya cubierta desde la Fase 40). Logo de marca (Fase 29) no
llega a los PDFs de certificados/boletines, que siguen con un
placeholder. `SECURITY.md` desactualizado desde la Fase 30.

## Fase 40 — Super Admin: editar instituciones + auditoría cross-tenant

De los dos pendientes que la Fase 33 dejó explícitos, solo uno era un
gap real. El código de esa fase ya documentaba por qué el otro es
**intencional, no un olvido**: `seed_platform_role` deja escrito que
"no existe (ni debe existir) un endpoint que cree este rol" — permitir
crear Super Admins desde la API abriría un vector de escalación de
privilegios (una cuenta Super Admin comprometida podría mintear más
Super Admins sin tocar nunca la base de datos directamente). Se
respetó esa decisión y no se construyó ese endpoint; sí se construyeron
los dos pendientes reales: editar instituciones y ver su propia
auditoría cross-tenant.

### Backend

- `PATCH /platform/institutions/{id}` (nuevo) — solo `name`/`type` son
  editables. `slug` queda explícitamente fuera: es la URL de login ya
  repartida a Directores/Acudientes de esa institución, cambiarla
  rompería enlaces guardados; `status` sigue teniendo su propio
  endpoint dedicado (con su propia acción de auditoría,
  `institution_status_changed`, distinta de `institution_updated`).
- `GET /platform/audit-logs` (nuevo) — mismo `AuditLog`/mismo patrón de
  paginación que `GET /audit-logs` (que un Director solo ve de su
  propia institución), pero sin el filtro por `institution_id`: tan
  cross-tenant como `GET /platform/institutions`, con la misma
  justificación ya documentada en `app/repositories/platform.py`.
  Devuelve también el nombre de la institución de cada fila (acá se
  mezclan varias, a diferencia de la vista de un Director).
- `app.repositories.platform.search_all_audit_logs` (nuevo) — mismo
  query que `app.repositories.audit.search` sin el `WHERE
  institution_id`.
- 5 tests nuevos en `test_platform.py` (editar nombre/tipo, 404 sobre
  institución inexistente, 403 para un Director, la edición aparece en
  la auditoría cross-tenant, 403 de esa auditoría para un Director).
  **257/257 tests de backend pasando**, `ruff`/`black`/`mypy app`
  limpios (127 archivos, sin archivos nuevos — todo se agregó a
  módulos ya existentes de la Fase 33).

### Frontend

- `/plataforma` — cada fila de institución gana un botón "Editar" que
  la convierte en un formulario inline (nombre + tipo, sin tocar el
  slug, que sigue mostrándose de solo lectura debajo).
- `/plataforma/auditoria` (nueva) + entrada de nav en `PlataformaShell`
  — misma tabla que `/admin/auditoria`, pero con una columna
  "Institución" adicional (ausente en la vista de un Director, que ya
  sabe cuál es la suya).

### Validado

`frontend/e2e/platform-flow.spec.ts` (nuevo, committeado): registra una
institución nueva de punta a punta (nunca "happy-face" — editarla
hubiera dejado el nombre de la institución sembrada en un estado raro
para el resto de specs y para cualquier demo), la edita como Super
Admin, y confirma el cambio en `/plataforma/auditoria`. Encontrado
durante la validación manual: la primera corrida sí tocó "happy-face"
por error (un spec descartable, nunca committeado) y le dejó un nombre
de prueba — revertido a mano antes de escribir el spec real.
**14/14 tests de Playwright pasando** corridos en serie.

### Sigue pendiente después de la Fase 40

Infraestructura de producción (necesita decisión de proveedor/dominio
del cliente). ~~Mensajería Docente↔Padre/Docente↔Estudiante/
Director↔Docente~~ — construida en la Fase 41. Cobertura E2E floja en
roles/usuarios/auditoría/certificados/materias(admin)/configuración.
~~Logo de marca no llega a los PDFs de certificados~~ — resuelto en la
Fase 41. `SECURITY.md` desactualizado desde la Fase 30 (no documenta
Super Admin, Estudiante, notificaciones ni el módulo de settings).

## Fase 41 — Mensajería Docente↔Padre/Director↔Docente/Docente↔Estudiante + logo real en certificados

Los dos pendientes explícitos de la Fase 40: la sección 22 del
requerimiento marcaba estos tres pares como "posteriormente" (solo
Director↔Padre era parte del alcance inicial), y el certificado PDF
seguía dibujando la insignia placeholder aunque la institución ya
tuviera un logo real subido desde la Fase 29.

### Logo real en certificados

`certificates.py` generaba el PDF con una insignia hardcodeada (círculo
turquí + "H" amarilla) sin mirar nunca `Institution.logo_storage_key`.
Ahora, si la institución subió un logo real (JPG/PNG, nunca un
`logo_url` externo pegado a mano — traerlo por HTTP desde el backend
sería un vector de SSRF), se lee de `FileStorage` y se dibuja centrado
con `reportlab.lib.utils.ImageReader`, preservando el aspect ratio. Si
el logo no existe más en storage o no es decodificable como imagen
(`ImageReader` lanza), cae a la insignia placeholder de siempre — un
logo corrupto nunca debe tumbar la descarga de un certificado. 2 tests
nuevos en `test_certificates.py` (logo real embebido con una imagen
PNG válida generada con Pillow; bytes con firma PNG pero sin datos de
imagen reales, mismo `_fake_png` que ya usa `test_institutions.py`,
confirmando el fallback).

### Mensajería: de "una conversación por padre" a un modelo real de pares

El modelo de `Conversation`/`ConversationParticipant` asumía desde la
Fase 27 que un usuario tenía como máximo UNA conversación en todo el
sistema (`user_id UNIQUE` global) — cierto mientras solo existía
Director↔Padre, donde Dirección nunca se guarda como participante
("cualquier Director responde"). Con Docente↔Padre/Docente↔Estudiante
un mismo Padre puede tener varias conversaciones a la vez (una con
Dirección + una por cada Docente contactado), y ahí sí ambos lados son
personas concretas, no "cualquiera de un rol". Se agregó `Conversation.
kind` (`DIRECTOR_PADRE`/`DIRECTOR_DOCENTE`/`DOCENTE_PADRE`/
`DOCENTE_ESTUDIANTE`) y `ConversationParticipant.counterpart_user_id`
(nulo en los kinds "de rol", la contraparte real en los "de par" — con
DOS filas espejo por conversación de par, una por cada dirección), y el
viejo `UNIQUE(user_id)` global se reemplazó por dos índices únicos
parciales de Postgres: `(kind, user_id) WHERE counterpart_user_id IS
NULL` para los kinds de rol, `(kind, user_id, counterpart_user_id)
WHERE counterpart_user_id IS NOT NULL` para los de par — mismo blindaje
anti-carrera de la Fase 27/28, ahora con la granularidad correcta.

Controlar "quién puede hablar con quién" (texto literal del
requerimiento) para los kinds de par se resuelve reusando primitivas ya
existentes en vez de queries nuevas: un Docente y un Acudiente/
Estudiante solo pueden iniciar conversación si comparten al menos un
curso (`TeacherAssignment.course_id` del docente ∩ `course_ids` del
acudiente/estudiante vía `enrollments_repo`, ya construidas en las
Fases 38/39) — como `course_id` es una PK global (nunca colisiona entre
instituciones), esa intersección ya es también la garantía anti-tenant-
cruzado, sin necesitar un chequeo de institución aparte.

### El obstáculo real: un `assert` que asumía una invariante que solo vale en producción

`get_or_create_guardian_teacher_conversation`/`_student_teacher_
conversation` asumían con un `assert` que "un usuario PADRE/ESTUDIANTE
siempre tiene un Guardian/Student propio" — cierto en el flujo real
(una cuenta se activa siempre a partir de un Guardian/Student ya
existente), pero `tests.factories.create_user(role_name="PADRE")` crea
un `User` suelto sin ese vínculo, para no acoplar cada test a todo el
flujo de activación. El primer test que ejercitó ese camino lo tumbó
con un `AssertionError` (500) en vez de un 403 limpio. Corregido
reemplazando el `assert` por el mismo chequeo que ya hacían las
funciones "iniciadas del lado del Docente" (`if registro is None →
denegar`) — más robusto en general, no solo para el test: un `assert`
nunca debería ser la última línea de defensa de un chequeo de
autorización.

### Backend

- `Conversation.kind`, `ConversationParticipant.kind`/
  `counterpart_user_id` (nuevos) — migración `4d3f41414fe1`, autogenerada
  y ajustada a mano (`server_default` para backfillear filas existentes
  como `DIRECTOR_PADRE`, los dos índices parciales). De paso, corregido
  un desajuste preexistente de la Fase 39 (`ix_notifications_user_id_
  read_at` vivía en una migración pero nunca en el modelo `Notification`
  — `alembic check` lo marcaba como drift constante).
- `app.repositories.messaging` reescrito: `get_role_conversation`/
  `create_role_conversation` generalizan el patrón de la Fase 27 a
  Director↔Docente; `get_pair_conversation`/`create_pair_conversation`
  (nuevos) para los kinds de par; `list_for_user` (nuevo, generaliza
  `list_for_padre`) — un usuario puede tener conversaciones de más de un
  kind ahora; `list_all_for_institution` filtra a los kinds de rol
  (Dirección nunca supervisa Docente↔Padre/Docente↔Estudiante, la
  sección 22 no pide moderación cruzada); `list_contactable_teachers_
  for_guardian/for_student`, `list_contactable_guardians_for_teacher`,
  `list_contactable_students_for_teacher` (nuevos) — la lista de "con
  quién puedo iniciar una conversación todavía no existente".
- `app.services.messaging` — `get_or_create_role_conversation` (nuevo,
  generaliza `get_or_create_conversation_for_padre`, que ahora es un
  alias de compatibilidad), `get_or_create_teacher_guardian_
  conversation`/`_guardian_teacher_conversation` (los dos sentidos del
  mismo par), `get_or_create_teacher_student_conversation`/`_student_
  teacher_conversation`, `NotAllowedToContactError` (nuevo). `send_
  message` generaliza a quién notificar: rol → Dirección si escribió el
  otro lado, participantes en cualquier otro caso (cubre tanto "escribió
  Dirección" como cualquier kind de par).
- `POST /conversations` generalizado (Acudiente o Docente, antes solo
  Acudiente); `POST /conversations/with-teacher|with-guardian|with-
  student` (nuevos); `GET /conversations/contacts` (nuevo, discovery);
  `GET /conversations`/`GET /conversations/{id}` filtran por kind según
  el rol de quien pregunta. `ConversationPublic` gana `kind` y
  `counterpart_label` (quién es "el otro lado" resuelto del lado del
  servidor — el frontend no tiene forma de resolver un `user_id` suelto
  a un nombre).
- `DEFAULT_ROLE_PERMISSIONS["DOCENTE"]` y `["ESTUDIANTE"]` ganan
  `messaging:read`/`messaging:write` (`seed_default_roles` es
  idempotente y resincroniza roles ya existentes, sin migración de
  datos — solo hace falta correr `scripts/seed.py` de nuevo).
- 8 tests nuevos en `test_messaging.py` (Docente↔Dirección, Dirección ve
  ambos kinds de rol por separado, Padre↔Docente con anti-IDOR y
  respuesta simétrica, Docente↔Padre/Estudiante con anti-IDOR, Dirección
  NO puede ver una conversación de par, Estudiante↔Docente). **267/267
  tests de backend pasando**, `ruff`/`black`/`mypy app` limpios.

### Frontend

- `components/MessagingInbox.tsx` (nuevo) — bandeja genérica reusada por
  los 3 roles no-Director: lista de conversaciones existentes (con
  `counterpart_label` + badge de kind) y sección "Nueva conversación"
  con botones según lo que devuelva `GET /conversations/contacts`
  (Dirección para Padre/Docente; Docentes de sus hijos/materias para
  Padre/Estudiante; Acudientes/Estudiantes de sus cursos para Docente).
  Reemplaza el viejo patrón de "auto-abrir la única conversación que
  hay" — ya no alcanza con múltiples conversaciones posibles.
- `/portal/mensajes` reescrita sobre `MessagingInbox`; `/docente/
  mensajes` y `/estudiante/mensajes` (nuevas, mismo componente) — nav
  nuevo en `DocenteShell`/`EstudianteShell`.
- `/admin/mensajeria` y `/admin/mensajeria/{id}` muestran
  `counterpart_label`/tipo en vez de un genérico "Conversación #id" —
  ahora Dirección ve conversaciones con Acudientes Y Docentes mezcladas.

### Validado

`frontend/e2e/docente-messaging-flow.spec.ts` (nuevo, committeado):
Docente↔Padre y Docente↔Estudiante de punta a punta sobre las cuentas
sembradas (`docente@happyface.internal` dicta Matemáticas a "Juan
Pérez" en "Jardín A", el mismo fixture que ya usa `grading-flow.spec.
ts`). `portal-guardian-flow.spec.ts`/`notifications.spec.ts`
actualizados: la bandeja nueva exige abrir/iniciar la conversación
explícitamente en vez de auto-abrirla. **16/16 tests de Playwright
pasando** (una falla aislada de `branding.spec.ts` en la corrida
completa resultó ser la misma flakiness preexistente de carreras entre
specs ya documentada en la Fase 39 — pasa limpio en corridas
individuales).

### Sigue pendiente después de la Fase 41

Infraestructura de producción (necesita decisión de proveedor/dominio
del cliente). ~~Archivos adjuntos en mensajería~~ — construidos en la
Fase 42. Cobertura E2E floja en roles/usuarios/auditoría/certificados/
materias(admin)/configuración. ~~`SECURITY.md` desactualizado desde la
Fase 30~~ — puesto al día en la Fase 42.

## Fase 42 — Archivos adjuntos en mensajería + `SECURITY.md` al día

Pedido explícito del cliente: cerrar el último punto de la sección 22
del requerimiento ("Archivos", nunca implementado ni para Director↔
Padre) y traer `SECURITY.md` al día — quedó congelado en la Fase 30,
sin documentar Super Admin (Fase 33), el hardening de ESTUDIANTE (Fase
38), notificaciones (Fase 39), ni la mensajería expandida (Fase 41). De
paso se confirmó el alcance de mensajería ya cubre lo pedido: los 4
pares (Director↔Padre, Director↔Docente, Docente↔Padre, Docente↔
Estudiante) ya permiten que cada rol involucrado se comunique con los
demás, con historial persistente (nunca se borra un mensaje) y estado
leído/no leído — ninguno de los otros pares mencionados alguna vez en
el requerimiento (Director↔Estudiante, Padre↔Padre, Docente↔Docente)
está pedido en ningún lado; no se inventó ninguno nuevo.

### Backend

- `Message.body` pasa a nullable (un mensaje puede ser solo un archivo,
  sin texto) y gana `attachment_storage_key`/`attachment_filename` —
  migración `4a0f66647071`. `attachment_storage_key` es una key opaca
  (`secrets.token_hex`, igual que `institutions_service.upload_logo`),
  nunca el nombre real del archivo — ese solo se guarda en
  `attachment_filename`, exclusivamente para mostrarlo en el hilo.
- `domain.files.validate_message_attachment_file` (nuevo) — mismo
  formato permitido que un boletín (PDF/JPG/PNG por magic bytes reales,
  nunca extensión/Content-Type declarado), mismo límite de 10MB.
- `POST /conversations/{id}/messages` pasa de JSON a `multipart/form-
  data` (`body` y/o `file`, al menos uno de los dos —
  `EmptyMessageError` si llegan los dos vacíos). `GET .../messages/
  {id}/attachment/download-url` (nuevo, exige ser participante real de
  la conversación — mismo chequeo que ver la conversación) + `GET
  /conversations/messages/attachment/download/{token}` (nuevo, público
  vía token firmado de corta duración) — mismo patrón de URL firmada
  que boletines/galería/logo, nunca un archivo servido por path público
  directo.
- 5 tests nuevos en `test_messaging.py` (adjunto sin texto, rechazo de
  mensaje vacío sin adjunto, rechazo de tipo de archivo inválido,
  descarga real con contenido byte-a-byte + anti-IDOR de quién puede
  pedir la URL de descarga, mensaje sin adjunto no tiene URL de
  descarga). **272/272 tests de backend pasando**, `ruff`/`black`/
  `mypy app` limpios.

### Frontend

- `ConversationThread.tsx` — el formulario de envío se extrae a
  `MessageComposer`, montado con `key={conversationId}` desde el padre:
  cambiar de conversación reinicia el archivo elegido/texto a medio
  escribir con un remount de React en vez de un `setState` manual
  dentro de un efecto (el linter nuevo de React lo marca como
  "cascading renders", con razón). Cada burbuja de mensaje con adjunto
  muestra un botón "📎 nombre-del-archivo.ext" que pide la URL firmada
  al hacer click y la abre en una pestaña nueva — nunca precarga la URL
  de todos los mensajes del hilo de una.

### Validado

`frontend/e2e/messaging-attachments.spec.ts` (nuevo, committeado): un
Acudiente le manda a Dirección un PNG real de 1x1 (generado en un
directorio temporal del SO, nunca dentro del repo) sin ningún texto, y
lo vuelve a descargar confirmando que la URL firmada sirve exactamente
el mismo contenido. **17/17 tests de Playwright pasando** corridos en
serie.

### `SECURITY.md`

Puesto al día con las Fases 33-42: Super Admin de plataforma (permiso
exclusivo `platform:manage`, y por qué crear más Super Admins desde la
API es una no-decisión deliberada, no un olvido — sección nueva de
"Hallazgos"), anti-IDOR de calificaciones (Fase 34), paginación con
filtro de visibilidad en SQL (Fase 36), cierre del pendiente histórico
de "configuración institucional vía API" (Fase 37), el hardening
proactivo de ESTUDIANTE (Fase 38, sección nueva de "Hallazgos"),
auditoría cross-tenant de plataforma (Fase 40), el modelo de mensajería
con índices únicos parciales + el hallazgo de un `assert` usado como
autorización (Fase 41, sección nueva de "Hallazgos"), y adjuntos +
SSRF (Fase 42). La tabla de amenazas OWASP gana una fila nueva (SSRF)
que ya estaba mitigada en la práctica (certificados/adjuntos) pero
nunca aparecía documentada como su propia categoría.

### Sigue pendiente después de la Fase 42

**Infraestructura de producción — decisión tomada, ejecución manual del
cliente.** El cliente eligió el proveedor: una VPC de la capa gratuita
de Oracle Cloud. `DEPLOYMENT.md` ya está escrito específicamente para
ese escenario (Always Free, incluye la nota sobre el shape real ARM
Ampere A1 vs. x86) — queda como guía paso a paso lista para seguir,
sin que me haga falta a mí tocar nada más acá; el cliente la va a
ejecutar él mismo, con sus propias credenciales (nunca compartidas en
este repo ni en esta conversación). Cuando el VPS/dominio existan de
verdad, todavía quedaría conectar el monitoreo externo (Oracle Cloud
alarms / Uptime Kuma, ver `MONITORING.md`) y sumar el job de E2E a CI
(hoy `ci.yml` corre backend/frontend/build de Docker, nunca Playwright)
— ninguno de los dos bloquea el deploy en sí.

Cobertura E2E floja en pantallas administrativas menos críticas
(roles, usuarios, auditoría, certificados, materias del lado admin,
configuración) — nunca bloqueante, cubierto indirectamente por los
tests de backend de cada una. Con esto, no queda ningún pendiente
funcional real dentro del alcance que me corresponde construir.
