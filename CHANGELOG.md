# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Unreleased]

### Added

- Análisis y arquitectura de FASE 0 (roles, MVP, modelo de datos, seguridad,
  privacidad de datos de menores, stack, roadmap).
- Esqueleto del monolito modular backend (FastAPI): estructura de carpetas
  `api/services/repositories/domain/infrastructure/db/core`, `/health` y `/ready`.
- Esqueleto del frontend (Next.js 16 + TypeScript + Tailwind v4) con landing
  placeholder.
- Docker Compose base/dev/prod, configuración de NGINX como reverse proxy.
- Documentación base: `ARCHITECTURE.md`, `DATABASE.md`, `API.md`,
  `SECURITY.md`, `DEPLOYMENT.md`, `CONTRIBUTING.md`.
- CI (GitHub Actions): lint, type-check, tests y build multi-arch (amd64/arm64)
  para backend y frontend.
- Fase 3 — Base de datos: 33 tablas (SQLAlchemy 2.0), migración inicial con
  Alembic (patrón async, aplicada automáticamente al arrancar el backend),
  seed de desarrollo idempotente (`scripts/seed.py`), hashing de contraseñas
  con Argon2 (`app/core/security.py`). CI ahora aplica/revierte migraciones y
  corre el seed contra un Postgres real en cada push.
- Fase 4 — Auth/RBAC: sesiones opacas en Redis (no JWT) con cookie httpOnly,
  login/logout/me/change-password/forgot-password/reset-password, bloqueo de
  cuenta tras intentos fallidos, invalidación de todas las sesiones al
  cambiar contraseña, auditoría de cada intento de login/logout/cambio de
  contraseña, y `require_permission()` como dependencia RBAC evaluada contra
  la base de datos. Adaptador de email de desarrollo (`ConsoleEmailSender`)
  para probar el flujo de recuperación de contraseña sin proveedor real
  todavía. 20 tests (unit + integración contra Postgres/Redis reales).
- Fase 5 — Estudiantes: CRUD completo, máquina de estados (`app.domain.
  students`), soft delete (solo para `PREINSCRITO` sin historial), búsqueda
  paginada (nombre/documento/estado/rango de edad), edad calculada
  automáticamente. Primera implementación real de la protección anti-IDOR/
  BOLA (`user_can_view_student`): un acudiente solo ve a sus propios hijos.
- Fase 6 — Padres/Acudientes: CRUD de acudientes (con búsqueda por documento
  antes de duplicar), vínculo N:N estudiante↔acudiente
  (`relationship_type`/`is_primary_contact`/`financial_responsible`/
  `can_pickup`), y el flujo completo de alta de cuenta por enlace de
  activación de un solo uso (48h) — el acudiente define su propia
  contraseña, nunca una temporal generada por el sistema. Permisos nuevos
  `guardians:read_self`/`guardians:write_self` para que un acudiente
  consulte/edite su propio perfil sin poder ver el de otros. Test de
  extremo a extremo que amarra las Fases 4/5/6: crear estudiante y
  acudiente → vincularlos → activar cuenta → login → el acudiente ve
  exactamente a su hijo, nada más.
- Fase 7 — Estructura académica y Matrículas: CRUD de años académicos (con
  "año actual" único), periodos configurables (no se asume que sean 4 —
  sección 21), grados y cursos activables/desactivables, tipos de documento
  requeridos para matrícula. Módulo de Matrículas con máquina de estados
  (`app.domain.enrollments`) que además sincroniza el estado del estudiante
  (confirmar `MATRICULADO` avanza al estudiante de `PREINSCRITO`), checklist
  automático de documentos requeridos al matricular, historial de matrículas
  por estudiante, y el mismo anti-IDOR de estudiantes aplicado a matrículas.
- Fase 8 — Mensualidades/Pagos/Cartera: generación de mensualidades,
  registro/anulación de pagos (nunca se borran, solo se anulan con motivo),
  descuentos/recargos (monto fijo XOR porcentaje), anulación de mensualidad
  completa, y la política de mora aprobada en FASE 0 (`app.domain.billing`):
  solo cambia el estado visible en cartera (`PENDIENTE`→`VENCIDA` tras el
  periodo de gracia configurable), nunca bloquea nada automáticamente. Saldo
  y estado siempre se recalculan a partir de los pagos/ajustes reales, nunca
  se guardan como un número aparte que se pueda desincronizar.
- Fase 9 — Boletines: abstracción `FileStorage` (Protocol) con adaptador
  `LocalFileStorage` de desarrollo (volumen Docker dedicado, `_resolve()`
  a prueba de path traversal) — interina hasta cablear Oracle Object
  Storage en la Fase 16 sin tocar el resto del código. Subida de boletines
  (`POST /reports`, multipart) con validación real de contenido por magic
  bytes (PDF/JPEG/PNG, nunca solo extensión/MIME declarado) y tamaño máximo
  (10MB). Cada boletín nuevo para la misma combinación estudiante+año+periodo
  crea una versión nueva, nunca sobreescribe la anterior. Descarga vía URL
  firmada de corta duración (`GET /reports/{id}/download-url` →
  `GET /reports/download/{token}`, sin sesión/cookie en el segundo paso a
  propósito, igual que una URL prefirmada real de Object Storage — la
  autorización ya se validó al emitir el token). Mismo anti-IDOR que el
  resto del dominio (`user_can_view_report`, `404` no `403`).
- Fase 10 — Dashboard: `GET /api/v1/dashboard/summary`, indicadores
  administrativos recalculados en cada request (nunca cacheados ni
  desincronizables): estudiantes por estado y total "activos", matrículas
  por estado del año académico marcado como actual, cartera (saldo total
  abierto y en mora, reutilizando `app.domain.billing.summarize_charge` —
  la misma función pura de la Fase 8, no una copia con su propia lógica de
  cálculo) e ingresos del mes en curso. Nuevo permiso `dashboard:read`,
  reservado solo a Director (sección 4 del requerimiento: un padre nunca ve
  indicadores agregados de toda la institución).
- Fase 11 — Landing pública: landing real (hero, módulos, CTA), página de
  política de tratamiento de datos (`/privacidad`, borrador de ingeniería
  pendiente de revisión legal — ver esa página), y el flujo real de
  autenticación en el navegador: `/login` contra `POST /api/v1/auth/login`,
  guard de cliente (`lib/useCurrentUser.ts`) que revalida sesión vía
  `GET /api/v1/auth/me` y redirige a `/login` si no hay sesión válida, y
  shells mínimos autenticados `/admin`/`/portal` con logout real. Todo
  probado de extremo a extremo con un navegador real contra el stack
  completo en Docker (login con contraseña incorrecta → mensaje de error
  real del backend, login correcto → redirección por rol, sesión persiste
  al recargar, logout invalida la sesión, acceso directo a `/admin` sin
  sesión redirige a `/login`).
- Fase 12 — Eventos, Mensajería básica y Galería:
  - **Eventos**: CRUD con máquina de estados propia (`app.domain.events`,
    `PROGRAMADO`→`CANCELADO`/`FINALIZADO`, ambos terminales) y visibilidad
    de tres niveles (`PUBLICO`/`SOLO_PADRES`/`CURSOS_ESPECIFICOS`) validada
    siempre en el backend.
  - **Mensajería básica**: un acudiente solo puede hablar con dirección
    (nunca con otro acudiente), conversación idempotente (no crea un hilo
    nuevo cada vez), mensajes con recibo de lectura (`MessageRead`) y
    conteo de no leídos. Cualquier Director de la institución ve y
    responde cualquier conversación — incluidas las creadas antes de que
    ese Director existiera (ver el bug de diseño corregido antes de mergear
    en la sección Fixed).
  - **Galería**: mismo patrón de visibilidad de tres niveles que Eventos
    (`AlbumPrivacy`), reutilizando la abstracción `FileStorage` de la
    Fase 9 para subir fotos (JPG/PNG, validación real por magic bytes, máx.
    15MB) y descargarlas vía URL firmada — con su propio salt
    (`MEDIA_DOWNLOAD_SALT`) para que un token de galería nunca sirva para
    descargar un boletín. El video queda fuera de esta fase a propósito.
  - Permisos nuevos `events:read`/`events:write`, `messaging:read`/
    `messaging:write`, `gallery:read`/`gallery:write`; asignados a
    DIRECTOR (todos) y PADRE (solo lectura de eventos/galería, lectura y
    escritura de mensajería) según la tabla de roles de la sección 4 del
    requerimiento. DOCENTE recibe lectura de eventos/galería (su
    mensajería con padres de su curso queda explícitamente para una fase
    futura, no es MVP).
  - 129/129 tests pasando (dos corridas consecutivas), validado además de
    extremo a extremo contra el stack real en Docker: un acudiente crea una
    conversación, dirección responde, el acudiente marca como leído y el
    contador baja a cero; una foto sube y se descarga por su URL firmada.
- Fase 13 — Testing exhaustivo:
  - Aislamiento real por test: `backend/tests/conftest.py` envuelve cada
    test en una transacción con SAVEPOINT que se revierte al terminar
    (`join_transaction_mode="create_savepoint"`), y las factories que
    crean datos directamente (no solo las peticiones HTTP) quedan atadas
    a la misma transacción. Resuelve la limitación de aislamiento marcada
    varias veces en fases anteriores — verificado insertando 129 tests
    creadores de datos y confirmando que el conteo de filas en la base de
    test no cambia entre corridas completas consecutivas.
  - Base de datos de test dedicada (`happyface_test`), separada de la de
    desarrollo — nunca vuelve a acumular cientos de estudiantes de prueba
    en la base con la que se navega manualmente la app.
  - Unit tests nuevos para lógica pura que solo tenía cobertura indirecta
    vía integración: `app.domain.enrollments`/`app.domain.events`
    (máquinas de estado) y `app.domain.files.validate_photo_file`.
  - Primer suite de E2E real con Playwright (`frontend/e2e/auth.spec.ts`),
    contra el stack completo en Docker: formaliza la validación manual de
    la Fase 11 en tests committeados y repetibles (`npm run test:e2e`).
    Ver la sección "Testing" de ARCHITECTURE.md por qué **no** está en el
    workflow de CI todavía (requiere su propio job con Docker Compose) —
    marcado como pendiente explícito, no como hecho.
  - 146/146 tests de backend pasando (dos corridas consecutivas).
- Fase 14 — Hardening de seguridad: auditoría completa contra la tabla de
  amenazas de SECURITY.md (contra el código real, no contra lo que la
  documentación decía). Cuatro huecos reales encontrados y corregidos —
  ver el detalle en SECURITY.md, sección "Hallazgos de la Fase 14":
  Content-Security-Policy real en NGINX (no existía pese a que la tabla de
  amenazas la daba por hecha desde la Fase 0), rate limiting extendido de
  solo `/auth/login` a los cuatro endpoints de autenticación
  (`/forgot-password`/`/reset-password`/`/activate-account` también),
  `SECRET_KEY` ya no puede quedarse en su valor por defecto público fuera
  de desarrollo (`get_settings()` falla al arrancar en vez de operar con
  un hueco silencioso), y Swagger/ReDoc/`openapi.json` deshabilitados
  fuera de desarrollo. Documentado además un hueco operativo real (no de
  seguridad): el grupo de endpoints de administración de usuarios/roles/
  auditoría nunca tuvo una fase asignada tras la planeación inicial —
  ver la nota en API.md.
- Fase 15 — Docker de producción: `HEALTHCHECK`/`healthcheck:` reales en
  los cinco servicios (`backend` vía `/health` con `urllib` de la stdlib,
  `frontend` vía `wget --spider`, `redis` vía `redis-cli ping`, `nginx` vía
  `curl -f /health`, `postgres` en desarrollo vía `pg_isready`) — `backend`
  ahora depende de que Redis (y Postgres, en desarrollo) reporten sanos, no
  solo "iniciados" (`depends_on: condition: service_healthy`, en forma
  larga explícita en ambos overrides para que el merge de Compose no lo
  pierda silenciosamente). `frontend/Dockerfile` cambia `npm install` por
  `npm ci` en la etapa `deps` para una imagen reproducible (instala
  exactamente lo que dice `package-lock.json`, nunca resuelve versiones
  por su cuenta). Verificado con un rebuild completo del stack: los cinco
  contenedores reportan `healthy`, y backend/E2E pasan sin fallos contra
  el stack reconstruido.
- Fase 16/17 — Despliegue, backups y monitoreo (documentación + runbooks,
  no un despliegue real — sin credenciales de Oracle Cloud ni dominio
  confirmado, ver la nota en el roadmap de ARCHITECTURE.md):
  - **HTTPS**: `infra/nginx/nginx.conf` ahora sirve
    `/.well-known/acme-challenge/` siempre (seguro sin dominio, requisito
    de Certbot); `infra/nginx/nginx.prod-ssl.conf.example` es la plantilla
    completa con `listen 443 ssl` + redirección HTTP→HTTPS, validada de
    verdad con `nginx -t` contra un certificado autofirmado de prueba
    (nginx no puede arrancar con un `ssl_certificate` que no existe, así
    que no se pudo dejar como config activa sin un dominio real). Nuevo
    servicio `certbot` en `docker-compose.prod.yml` para la renovación
    automática. Procedimiento paso a paso completo en DEPLOYMENT.md,
    sección "HTTPS con Let's Encrypt".
  - **Rotación de logs**: `docker-compose.yml` agrega `x-logging` (driver
    `json-file`, 10MB x 3 archivos) a los cinco servicios — sección 22 del
    requerimiento original, nunca implementada hasta ahora; sin esto el
    log de cada contenedor crecía sin límite.
  - **Backups**: `scripts/backup_db.sh`/`restore_db.sh`, probados de
    verdad (no solo escritos) con un ciclo completo backup → restaurar en
    una base nueva → verificar que los datos coinciden, contra un
    Postgres real de desarrollo. Ver BACKUPS.md para el detalle completo
    y qué queda pendiente de probar contra producción real.
  - **Monitoreo**: MONITORING.md documenta lo que ya existe y está
    probado (healthchecks de contenedor de la Fase 15, logs
    estructurados con rotación) frente a lo que depende de credenciales
    reales de Oracle Cloud (alarmas nativas, un monitor externo de
    uptime tipo Uptime Kuma).
- Fase 18 — UI completa (panel Director + portal Acudiente, agregada tras
  cerrar la Fase 17, no estaba en el roadmap original de FASE 0): las 15
  pantallas que faltaban, contra la API real ya construida y probada en
  las Fases 3-12, ya sin placeholders.
  - Sistema de diseño con los colores de marca pedidos (amarillo, rojo,
    azul turquí, blanco) como tokens de Tailwind v4 en `app/globals.css`
    — turquí como color primario, amarillo para acentos/estados de
    espera, rojo para acciones destructivas y mora.
  - `lib/api.ts` extendido con funciones tipadas para los 10 dominios de
    negocio (antes solo cubría auth). Componentes compartidos nuevos:
    `AdminShell`/`PortalShell` (layout con navegación), `ui.tsx`
    (Button/Card/Table/Badge/Alert/etc.), `ConversationThread` y
    `MediaGrid` (reutilizados entre el panel y el portal, en vez de
    duplicar la lógica de mensajería/galería dos veces).
  - Panel Director: dashboard, estudiantes (CRUD + vínculo de
    acudientes), acudientes (CRUD + invitación de cuenta), estructura
    académica, matrículas (con checklist de documentos), cartera (pagos/
    ajustes/anulación), boletines (subida), eventos, mensajería, galería.
  - Portal Acudiente: sus hijos vinculados, detalle por hijo (matrícula/
    estado de cuenta/boletines con descarga por URL firmada),
    mensajería con dirección, eventos y galería visibles según su rol.
  - Validado en un navegador real (Playwright, no committeado — ver
    progress.md) contra el stack completo en Docker: flujo de Director
    de extremo a extremo con inspección de red (crear estudiante → crear
    acudiente → vincular → crear evento → crear álbum, cada `POST`
    confirmado con `201` real) y flujo de Acudiente con una cuenta
    activada de verdad vía el token de los logs de desarrollo (no una
    cuenta ya armada de antes): ver a su hijo vinculado, entrar al
    detalle, enviar un mensaje real y verlo aparecer, ver eventos/galería.
  - Documentado explícitamente lo que queda fuera (gestión de usuarios/
    roles/auditoría sin endpoint todavía, E2E no committeado para estas
    pantallas, paginación real pendiente en listados grandes) — ver
    progress.md, sección "Qué queda fuera, todavía".
- Fase 19 — Usuarios, roles y auditoría: resuelve el hueco operativo real
  documentado en API.md tras la Fase 14 — no había ninguna forma de que un
  Director gestionara otras cuentas ni consultara la auditoría salvo por
  acceso directo a la base.
  - Backend: `POST /api/v1/users/invite` (solo DIRECTOR/DOCENTE — PADRE
    sigue teniendo su propio flujo vía `Guardian`, ESTUDIANTE sin flujo de
    alta todavía), `POST /api/v1/auth/activate-staff-account` (mismo
    principio que la activación de acudientes: la persona define su propia
    contraseña con un enlace de un solo uso, nunca una temporal — token
    firmado con un salt distinto para que no sirva para el otro flujo),
    `GET /api/v1/users`, `POST /api/v1/users/{id}/status` (bloquea
    explícitamente que un Director se auto-desactive por accidente),
    `GET /api/v1/roles` (con sus permisos), `GET /api/v1/audit-logs`
    (paginado, filtrable). Los permisos `users:manage`/`audit:read` ya
    existían en `scripts/seed.py` desde la Fase 4 — no hizo falta reseed.
  - Frontend: `/admin/usuarios`, `/admin/auditoria`, y `/activar-cuenta` —
    esta última tampoco existía para acudientes hasta ahora (ese flujo
    solo se había probado contra la API directamente). Como el token de
    acudiente y el de personal usan salts distintos y no hay forma de
    saber cuál es solo mirando el token, la página intenta primero
    `/activate-account` y reintenta con `/activate-staff-account` si el
    backend lo rechaza.
  - Validado en un navegador real: invitar un docente → extraer el token
    real de los logs de desarrollo del backend → activar la cuenta →
    login exitoso redirigido a `/portal` → los eventos
    `staff_account_invited`/`staff_account_activated` visibles en
    `/admin/auditoria` con el email real.
- Fase 20 — Edición de permisos por rol: resuelve el primero de los
  pendientes documentados al cierre de la Fase 19 — `GET /api/v1/roles`
  era de solo lectura, cambiar qué puede hacer un rol requería editar
  `scripts/seed.py` a mano y correr el seed de nuevo.
  - Backend: `PUT /api/v1/roles/{id}/permissions` (mismo permiso
    `users:manage`), reemplaza la lista completa de permisos de un rol.
    Guardrail nuevo: como el modelo es rol → permisos (no usuario →
    permisos), el riesgo real no es que un Director se quite permisos a
    sí mismo, sino que le quite `users:manage` al rol DIRECTOR completo y
    nadie pueda volver a gestionar usuarios o roles — el endpoint rechaza
    con `400` cualquier cambio que dejaría el sistema sin ningún rol con
    ese permiso (verificado contra todos los roles, no solo el que se
    edita). También rechaza con `400` cualquier código de permiso
    desconocido. Cada cambio queda en el log de auditoría
    (`role_permissions_updated`, con los permisos antes/después). 5 tests
    nuevos (actualizar permisos, rechazar sin el permiso `users:manage`,
    rechazar código desconocido, bloquear el auto-bloqueo del sistema
    completo, y que el cambio aparezca en la auditoría). 169/169 tests de
    backend pasando.
  - Frontend: `/admin/roles` — una tarjeta por rol con un checkbox por
    cada permiso del catálogo (24 permisos, sin hardcodear la lista —se
    arma dinámicamente a partir de lo que devuelve la API) y un botón de
    guardar por rol.
  - Validado en un navegador real: cambiar un permiso no crítico en
    DOCENTE y confirmar que persiste tras recargar la página (con
    inspección de red, `PUT` con `200` real); intentar quitarle
    `users:manage` al rol DIRECTOR y confirmar que la API responde `400`,
    la UI muestra el mensaje de error real (no uno genérico) y el cambio
    no se guarda.
- Fase 21 — Recuperación/cambio de contraseña (UI): resuelve un hueco
  distinto a los anteriores, encontrado al auditar si "ya estaban todas
  las vistas" — el backend tenía desde la Fase 4 los endpoints
  `forgot-password`/`reset-password`/`change-password` sin ninguna
  pantalla. `/login` ni tenía un enlace de recuperación, y un usuario con
  `must_change_password: true` quedaba bloqueado con un mensaje pidiendo
  contactar al Director en vez de poder resolverlo él mismo.
  - Frontend: `/recuperar-contrasena` (pide el enlace, siempre muestra el
    mensaje genérico anti-enumeración que ya devolvía el backend),
    `/restablecer-contrasena` (mismo patrón que `/activar-cuenta`: token
    precargado desde la URL, editable), `/cambiar-contrasena` (requiere
    sesión activa vía `useCurrentUser()`; es también el destino real del
    cambio obligatorio — `/login` ahora redirige ahí en vez de bloquear
    con un mensaje). Link "¿Olvidaste tu contraseña?" en `/login` y
    "Cambiar contraseña" en `AdminShell`/`PortalShell`. Los avisos de
    éxito tras restablecer/cambiar (`/login?notice=...`) reusan el
    `message` que devuelve la propia API, no texto hardcodeado en el
    frontend. No se tocó nada del backend — los 3 endpoints y sus tests
    ya existían y estaban cubiertos.
  - Corrección de documentación: `API.md` describía el token de
    `reset-password` como "de un solo uso", pero es un JWT firmado
    stateless que no se marca como usado — un mismo token es válido
    varias veces dentro de la hora de vigencia. Corregido, y el frontend
    no promete "este enlace ya fue usado" en ningún mensaje.
  - Validado en un navegador real de punta a punta: pedir recuperación →
    extraer el token real del log de desarrollo del backend → intentar
    restablecer con un token inventado (`400` real, mensaje real) →
    restablecer con el token real → caer en `/login` con el aviso →
    login con la contraseña nueva → cambiarla voluntariamente desde el
    link del panel → confirmar que la sesión vieja quedó invalidada
    (login de nuevo requerido) → login con la contraseña restaurada.
- Fase 22 — Pulido de marca, logo placeholder y certificados por año:
  responde feedback directo del cliente (colores de marca no aplicados
  de forma consistente, diseño "muy minimalista", falta de un logo) y
  agrega una feature nueva sin precedente en el roadmap.
  - Frontend — marca: `components/Logo.tsx` (insignia circular
    placeholder + wordmark, reutilizable, con variante clara/oscura)
    reemplaza el texto plano "Happy Face" en los 9 puntos de la UI donde
    aparecía. Corregidos los colores genéricos de Tailwind
    (`bg-gray-900`, `text-red-600`) que habían quedado en la landing
    pública y en el botón/error de `/login` — ahora usan la paleta de
    marca (`brand-turquoise`/`brand-yellow`/`brand-red`) igual que el
    resto del panel. Landing con hero en degradé turquí, acentos de
    color por módulo y footer turquí oscuro; páginas de login/activar-
    cuenta/recuperar-restablecer-cambiar-contraseña con borde superior
    de acento y sombra más marcada. Mismo layout de siempre — sin
    restructurar, solo más pulido, según lo acordado con el cliente.
  - Backend — certificados: primera generación de PDF real del proyecto
    (los boletines son upload manual, no generado) — se agrega
    `reportlab` como dependencia nueva, sin requerir dependencias de
    sistema. `GET /api/v1/students/{id}/certificates` lista los años
    académicos elegibles de un estudiante (matrícula en estado
    `MATRICULADO` o `RETIRADO` — un retiro a mitad de año también da
    derecho al certificado de ese año, decisión de negocio confirmada
    explícitamente), con el grado cursado y el rango de fechas de ese
    año. `GET /api/v1/students/{id}/certificates/{academic_year_id}/
    download-url` + `GET /api/v1/certificates/download/{token}` — mismo
    patrón de URL firmada que boletines/galería, pero el PDF se genera
    al vuelo en cada descarga (no se persiste en `FileStorage`, el token
    carga los datos necesarios para regenerarlo). Sin permiso nuevo ni
    reseed: reutiliza `reports:read` con la misma primitiva anti-IDOR
    (`user_can_view_student`) que ya protege boletines/matrículas/
    cartera. 7 tests nuevos. 176/176 tests de backend pasando.
  - Frontend — certificados: `/admin/certificados` — elegir un
    estudiante, ver sus años elegibles con grado/fechas/estado, y
    descargar el PDF de cualquiera de ellos.
  - Validado en un navegador real de punta a punta: crear año académico
    + grado + curso + estudiante + matrícula real vía API, pasarla a
    `MATRICULADO`, listar el período elegible en `/admin/certificados`,
    descargar el PDF real y confirmarlo visualmente (logo, nombre de la
    institución, datos del estudiante, rango de fechas, grado, fecha de
    emisión en español, línea de firma) — no solo que la descarga
    respondiera `200`.
- Fase 23 — Paginación real en listados grandes: resuelve el pendiente
  que venía repitiéndose desde la Fase 18. Auditoría confirmó que el
  backend ya paginaba de verdad en 6 de 9 dominios (estudiantes,
  acudientes, matrículas, cartera, usuarios, auditoría — cada uno con
  `page`/`page_size`, `LIMIT/OFFSET` + `count()`, respuesta `{items,
  meta}`), pero el frontend descartaba el `meta` y pedía todo de una
  vez; se volvió un bug real en la Fase 22 al acumular 500+ estudiantes
  en desarrollo, cuando el `<select>` plano de estudiante en boletines/
  certificados/cartera dejó de traer a la mayoría (solo los primeros
  100). Eventos/mensajería/galería quedan **fuera de esta fase** por
  decisión conjunta con el cliente — no paginan en el backend todavía y
  hoy son listas chicas sin problema real.
  - `components/ui.tsx`: `Pagination` nuevo (botones Anterior/Siguiente
    + indicador de página, no se renderiza si hay una sola página) —
    agregado a estudiantes/acudientes/matrículas/cartera/usuarios/
    auditoría, sin tocar el backend (ya devolvía `meta` completo).
  - `components/StudentPicker.tsx` (nuevo): combobox con buscador contra
    `GET /students?q=...` (debounce 250ms, mismo patrón que ya usan
    estudiantes/acudientes/auditoría) — reemplaza el `<select>` plano en
    los 3 puntos donde realmente fallaba: `/admin/boletines`,
    `/admin/certificados`, y el formulario de nueva mensualidad en
    `/admin/cartera`.
  - Validado en un navegador real contra la base de dev real (500
    estudiantes, 2789 registros de auditoría, 92 acudientes): confirmado
    que "Siguiente" en estudiantes/auditoría trae nombres/registros
    distintos (paginación real, no solo cliente), y que el buscador de
    estudiante encuentra a alguien que estaba más allá de la posición
    100 (invisible antes de esta fase) en los 3 formularios corregidos.
- Fase 24 — SaaS: alta de instituciones + branding por tenant: el
  cliente confirmó que el producto es un SaaS multi-tenant (no una
  instalación única para Happy Face) y eligió resolver primero, juntos,
  el alta de instituciones nuevas y que cada una vea su propia marca.
  Resolución de tenant por **path** (`/g/{slug}/login`), no por
  subdominio — decisión explícita del cliente, evita depender de DNS/SSL
  wildcard, que no existe hoy.
  - Backend: `Institution` gana `slug` (único), `logo_url` (URL externa
    pegada, no upload — no existe mecanismo de archivo público sin firma
    en este proyecto) y `primary_color` (un hex). Migración con backfill
    (`slug='happy-face'` para la fila existente antes de aplicar `NOT
    NULL`). `POST /api/v1/institutions/signup` (público) crea la
    institución y reusa, sin tocarlo, el flujo de activación por token
    ya existente (`activate_staff_account`, mismo endpoint
    `/auth/activate-staff-account` que ya usan las invitaciones de
    personal) para el primer Director — el rol `DIRECTOR` es global, no
    por institución, así que no hace falta crearlo. `GET /api/v1/
    institutions/by-slug/{slug}` (público) expone la marca para
    `/g/{slug}/login`. `UserPublic`/`GET /auth/me` ahora incluyen la
    marca de la institución del usuario — el panel se "tematiza" solo,
    sin llamada nueva. Nginx: el endpoint de signup se agrega a la
    misma zona de rate limit que login/forgot-password (público, mismo
    riesgo de abuso); de paso se corrige que `activate-staff-account`
    nunca había quedado cubierto por esa zona desde la Fase 19. 6 tests
    nuevos. **182/182 tests de backend pasando.**
  - Frontend: `/registro` (alta de institución, con chequeo de
    disponibilidad del slug en vivo), `/g/[slug]/login` (login con
    logo/nombre/color de esa institución antes de autenticar).
    `Logo.tsx` acepta `logoUrl`/`primaryColor` opcionales — sin ninguno
    de los dos, Happy Face se ve exactamente igual que siempre.
    `AdminShell`/`PortalShell` aplican el color de marca del usuario
    actual (sidebar, nav activo) con fallback a los colores de siempre
    cuando la institución no personalizó nada.
  - Personalización deliberadamente acotada: un solo color (no la
    paleta turquí/amarillo/rojo completa) y solo `/login` tiene variante
    con marca antes de autenticar — el resto de pantallas públicas
    (activar-cuenta, recuperar-contraseña) quedan genéricas por ahora.
  - Validado en un navegador real de punta a punta con una institución
    *de verdad* nueva (no Happy Face): `/registro` → token real de los
    logs de dev → `/activar-cuenta` → setear un color de marca →
    login → confirmar que `/admin` se ve con ese color (con inspección
    del `background-color` real vía JS, no solo visualmente) →
    `/g/{slug}/login` muestra la misma marca antes de loguearse →
    volver a loguearse como Director de Happy Face y confirmar que su
    panel sigue exactamente igual (cero regresión, mismo color turquí de
    siempre) → slug inexistente muestra el mensaje de error correcto.
- Fase 25 — Correcciones de aislamiento multi-tenant: la auditoría de
  aislamiento pendiente al cierre de la Fase 24 (dos frentes paralelos
  revisando cada endpoint que recibe un ID de recurso) confirmó y
  corrigió 2 fugas críticas cross-tenant, ya explotables, y documentó un
  hallazgo de hardening.
  - `Role`/`RolePermission` pasan de tablas globales a por institución:
    `Role` gana `institution_id` + `UniqueConstraint(institution_id,
    name)`. Cada institución nueva clona su propio catálogo de 4 roles
    al darse de alta (`app.services.roles.seed_default_roles`,
    compartido entre `scripts/seed.py` y `request_institution_signup`).
    Migración con clonado de roles + reasignación de `users.role_id`
    para cualquier cantidad de instituciones preexistentes (no solo la
    primera), validada en vivo contra la base de dev con su segunda
    institución real de la Fase 24. `PUT /roles/{id}/permissions` y
    `GET /roles` ahora exigen `institution_id` en sus consultas; un
    `role_id` de otra institución ya no resuelve (404 en vez de operar
    sobre una tabla global).
  - `AuditLog` gana una columna `institution_id` real (nullable a
    propósito: el único caso legítimo sin institución es un login
    fallido con un correo que no corresponde a ningún tenant).
    `record_audit_event` exige ahora `institution_id` explícito en sus
    ~39 call-sites de 12 servicios, sin default. Migración con backfill
    en dos pasos preciso. `GET /audit-logs` filtra directo por
    `AuditLog.institution_id` en vez de depender de un `OR`/JOIN a
    `User` que exponía cross-tenant cualquier fila sin actor.
  - `unlink_guardian_from_student` (`DELETE
    /students/{id}/guardians/{guardian_id}`) valida ahora que el
    estudiante pertenezca a la institución del actor, igual que su
    endpoint hermano.
  - Pendiente documentado, de hardening y no un bug conocido: las
    primitivas anti-IDOR (`app/services/authorization.py`) no verifican
    `institution_id` por sí mismas — dependen de que el caller ya haya
    resuelto el recurso filtrado por institución.
  - Tests nuevos de aislamiento cross-tenant en `test_roles.py` y
    `test_audit.py`. **185/185 tests de backend pasando**,
    `ruff`/`black`/`mypy app` limpios. Ambas migraciones validadas con
    round-trip (`downgrade`/`upgrade`) contra Postgres real.

### Fixed

- Fase 28: `get_or_create_conversation_for_padre` hacía "leer si existe,
  si no crear" sin protección a nivel de base de datos — dos requests
  casi simultáneos al montar `/portal/mensajes` (React StrictMode monta
  cada componente dos veces a propósito en dev, pero lo mismo puede
  pasar en producción con dos pestañas o una recarga rápida) podían
  crear dos `Conversation` para el mismo acudiente, y cualquier lectura
  posterior reventaba con `MultipleResultsFound` — mensajería rota
  permanentemente sin intervención manual en la base de datos. Bug
  presente desde la Fase 12, encontrado con un test E2E de Playwright
  real (`portal-guardian-flow.spec.ts`), no con un test de backend.
  Corrección: `conversation_participants.user_id` gana una restricción
  `UNIQUE` (migración con limpieza de duplicados previos incluida), y el
  servicio captura el `IntegrityError` de perder la carrera para
  reutilizar la conversación ganadora en vez de propagar el error.
- Fase 5: corregido un bug de autorización encontrado por los propios tests
  antes de mergear — `user_can_view_student` decidía el alcance por si
  existía un `Guardian` vinculado en vez de por el rol de la cuenta, dejando
  sin querer acceso total a cualquier cuenta PADRE todavía no vinculada. Ver
  SECURITY.md, sección "Incidente detectado en la Fase 5".
- Fase 25: `app.services.guardians.activate_account` resolvía el rol
  PADRE por nombre sin filtrar por institución — al convertir `Role` en
  una tabla por institución (este mismo fix), la consulta empezaba a
  reventar con `MultipleResultsFound` en cuanto existiera más de una
  institución. Encontrado por la suite completa de tests al correrla
  tras el cambio de modelo, antes de mergear.
- Fase 8: una mensualidad recién creada reventaba con `MissingGreenlet` al
  serializar la respuesta — sus colecciones `payments`/`adjustments` nunca se
  cargaron con `selectinload`, y ni leerlas ni asignarlas dentro de un
  `AsyncSession` puede disparar un lazy-load implícito (solo `await session.
  execute(...)` puede). Corrección: el router vuelve a pedir el cargo recién
  creado vía `billing_repo.get_charge` (que sí precarga esas relaciones)
  antes de serializarlo — mismo patrón que ya usaba `enrollments` para sus
  documentos.
- Fases 7-9: varios archivos de test dibujaban el `year` de un año académico
  al azar de rangos parcialmente superpuestos dentro del mismo espacio
  compartido (2000-9999, límite del schema) sobre una base de datos de
  desarrollo/CI que persiste entre corridas, causando colisiones (`409`)
  intermitentes tras muchas ejecuciones repetidas. Corrección definitiva (no
  solo ampliar el rango otra vez): helper único `create_academic_year()` en
  `tests/factories.py` que reintenta ante un `409` en vez de asumir que el
  año elegido siempre está libre; todos los archivos de test afectados ahora
  lo usan en lugar de generar el año inline. Verificado con dos corridas
  completas consecutivas de la suite (101/101 en ambas).
- Fase 11: `infra/nginx/nginx.conf` no reenviaba el `Upgrade`/`Connection`
  de un WebSocket hacia el frontend — invisible mientras la landing era
  estática, pero al probar el login real (primer componente de cliente
  interactivo) a través de NGINX, el WebSocket de HMR de `next dev` fallaba
  con `404` en el handshake y la hidratación de React quedaba a medias:
  el botón "Ingresar" hacía un submit nativo del navegador (`GET /login?`)
  en vez de disparar el `fetch` real. Sin este fix era indetectable
  probando solo con `curl`/`fetch` directo — hacía falta un navegador real.
  Corrección: `map $http_upgrade $connection_upgrade` + `proxy_http_version
  1.1`/`proxy_set_header Upgrade/Connection` en el `location /`. Verificado
  con un navegador real (Playwright) contra el stack completo en Docker.
- Fase 12: durante el desarrollo (antes de mergear) se encontraron y
  corrigieron dos bugs propios en el primer borrador de `user_can_view_event`/
  `user_can_view_album`:
  - Visibilidad `PUBLICO` exigía por error tener un `Guardian` vinculado
    antes de devolver acceso — el mismo tipo de bug que el incidente de la
    Fase 5 (SECURITY.md), esta vez en el chequeo de visibilidad en vez del
    de propiedad: "público" dejaba de serlo para un acudiente recién
    activado sin ningún hijo vinculado todavía. Corregido para que
    `PUBLICO` sea siempre visible, sin excepción, evaluado antes de
    resolver el `Guardian`.
  - Diseño original de mensajería: los usuarios DIRECTOR se guardaban como
    `ConversationParticipant` fijos en el momento de crear la conversación,
    así que un Director creado *después* quedaba excluido de las
    conversaciones que ya existían. Corregido antes de escribir los tests:
    ahora solo el acudiente es un participante guardado; cualquier
    DIRECTOR de la institución puede ver/responder cualquier conversación
    por rol, nunca por una lista fija congelada en el momento de creación.
    Cubierto explícitamente por
    `test_new_director_sees_conversation_created_before_they_existed`.
- Fase 13: la primera versión del test E2E de login era intermitente bajo
  carga — mismo tipo de problema de hidratación que el bug de NGINX de la
  Fase 11, esta vez sin NGINX de por medio: `page.fill()` puede escribir el
  valor en el DOM antes de que React termine de hidratar el formulario, y
  en cuanto la hidratación reconcilia el input controlado, lo pisa de
  vuelta a `""` — el submit terminaba enviando campos vacíos (`422` con
  ambos campos en blanco). Una verificación inmediata después de `fill()`
  no lo detectaba porque el pisado ocurre un instante después, no antes.
  Corrección: `fillReliably()` en `frontend/e2e/auth.spec.ts` reintenta
  rellenar y confirma el valor después de una pausa, en vez de asumir que
  un solo `fill()` es suficiente. Verificado con cuatro corridas completas
  consecutivas de la suite E2E sin fallos.
