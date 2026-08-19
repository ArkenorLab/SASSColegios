# Arquitectura — Happy Face

Este documento resume la arquitectura aprobada en la FASE 0 (análisis completo
en el historial del proyecto). Es la referencia viva para las siguientes fases.

## Principio

Monolito modular. Explícitamente **no** microservicios, Kubernetes, Kafka,
event sourcing ni CQRS — no hay justificación de escala para esa complejidad
con una sola institución y una VPS gratuita.

## Diagrama de producción

```text
Internet
   │ HTTPS (Let's Encrypt / Certbot)
   ▼
NGINX (reverse proxy, TLS, security headers, rate limit, routing)
   ├── www.dominio.com  → Frontend Next.js (landing + login + apps)
   └── app.dominio.com  → Frontend Next.js (cookies de sesión con scope reducido)
          │
          ▼
   Backend FastAPI (API REST versionada /api/v1)
          │
          ├── PostgreSQL — solo red interna Docker (o instancia externa del VPS)
          ├── Redis — solo red interna Docker (sesiones, cache, rate limit)
          └── Oracle Object Storage — fotos, videos, boletines, documentos,
              vía URLs firmadas temporales, nunca acceso público directo
```

PostgreSQL y Redis nunca se exponen a Internet (sección 45/48 del
requerimiento). Los archivos (fotos, boletines, documentos) nunca se guardan
dentro de un contenedor Docker: viven en Object Storage.

## Backend — capas del monolito modular

```text
app/
  api/            routers/controllers por dominio (students, enrollments, payments...)
  schemas/        DTOs Pydantic de entrada/salida — nunca exponer modelos ORM directo
  services/       lógica de negocio (reglas de mora, cálculo de cartera, checks de RBAC)
  repositories/   acceso a datos (SQLAlchemy), aislado de la lógica de negocio
  domain/         entidades y reglas puras (estados válidos, transiciones)
  infrastructure/ adapters de storage, email, cache — para cambiar de proveedor sin tocar services
  db/             engine/sesión SQLAlchemy, modelos ORM, migraciones Alembic (desde Fase 3)
  core/           config, logging, seguridad, middlewares
```

Regla dura: la autorización (RBAC, pertenencia de un recurso al usuario
autenticado) se valida siempre en `services`/`api`, nunca solo en el frontend.
Ver `SECURITY.md` para el detalle de anti-IDOR/BOLA.

## Frontend — rutas (desde la Fase 11, completo desde las Fases 18/19)

```text
/                      Landing pública (marketing, sin autenticación)
/privacidad            Política de tratamiento de datos personales (Ley 1581/2012)
/login                 Formulario real contra POST /api/v1/auth/login
/registro              Alta de una institución nueva (SaaS, Fase 24) + su primer Director
/g/[slug]/login        Login con la marca de esa institución (logo/nombre/color) antes de autenticar
/activar-cuenta        Activación de cuenta (acudiente O personal — intenta ambos endpoints)
/recuperar-contrasena  Solicita el enlace de recuperación (mensaje genérico, anti-enumeración)
/restablecer-contrasena Define una contraseña nueva con el token del enlace de recuperación
/cambiar-contrasena    Requiere sesión activa; también el destino del cambio obligatorio
                       (`must_change_password`) tras el login

/admin                 Dashboard con indicadores reales (DIRECTOR)
/admin/estudiantes     Listar/crear/editar; detalle con acudientes/matrículas/cartera/boletines
/admin/acudientes      Listar/crear; detalle con invitación de cuenta
/admin/academico       Años, periodos, grados, cursos, tipos de documento
/admin/matriculas      Listar/crear; detalle con transición de estado y checklist
/admin/cartera         Listar/generar mensualidades; detalle con pagos/ajustes/anulación
/admin/boletines       Subir boletín + historial por estudiante
/admin/certificados    Un PDF por año académico cursado/matriculado (generado al vuelo, Fase 22)
/admin/eventos         Listar/crear; detalle con transición de estado
/admin/mensajeria      Conversaciones con acudientes + hilo
/admin/galeria         Álbumes + subida de fotos
/admin/usuarios        Invitar/listar/activar/desactivar cuentas DIRECTOR/DOCENTE
/admin/auditoria       Log de auditoría, filtrable por acción/recurso

/portal                Mis hijos (filtrado automático por el backend para PADRE)
/portal/hijos/[id]     Matrícula, estado de cuenta, boletines (con descarga por URL firmada)
/portal/mensajes       Conversación con dirección (idempotente)
/portal/eventos        Eventos visibles según su rol/curso
/portal/galeria        Álbumes visibles según su rol/curso
```

`lib/api.ts` centraliza el fetch: rutas siempre relativas (`/api/v1/...`),
`credentials: "include"` en cada request — nunca token en `localStorage`, la
cookie httpOnly hace todo el trabajo. `lib/useCurrentUser.ts` es el guard de
cliente: cualquier página protegida llama a `GET /api/v1/auth/me` al montar y
redirige a `/login` si no hay sesión válida — la misma revalidación contra la
base de datos en cada request que ya usa el backend (`get_current_user`),
nunca un valor cacheado en el navegador.

**Sistema de diseño**: colores de marca (amarillo, rojo, azul turquí,
blanco) como tokens de Tailwind v4 (`app/globals.css`, `@theme`) — turquí
como color primario (navegación, botones, enlaces), amarillo para acentos y
estados de espera, rojo para acciones destructivas/alertas/mora. Ver
`progress.md` para el detalle completo de la Fase 18 (qué se construyó, qué
se validó de verdad contra el backend real con un navegador, y qué queda
fuera todavía).

## Stack y justificación

| Capa | Elección | Motivo |
|---|---|---|
| Frontend | Next.js 16 + TypeScript + Tailwind v4 | SSR/SEO para la landing y SPA para portal/admin en un solo framework. El build (`next build`) corre en CI, nunca en la VPS. |
| Backend | FastAPI + Python 3.12 | Async nativo, tipado con Pydantic, buen ecosistema para hashing/rate-limit/validación con datos sensibles. |
| Base de datos | PostgreSQL | Relacional, constraints fuertes, soporta JSONB para campos semi-estructurados sin perder integridad. |
| Cache/Sesiones | Redis | Sesiones revocables (ver Autenticación) y rate limiting. `maxmemory` acotado para no competir por RAM en la VPS gratuita. |
| Reverse proxy | NGINX | TLS, security headers, rate limit, routing — soporta bien ARM64. |
| Infraestructura | Docker + Docker Compose | Suficiente para una sola VPS; Kubernetes sería sobreingeniería. |
| Testing E2E | Playwright | Mejor soporte multiplataforma/ARM64 que Cypress; corre en los runners de CI, no en la VPS de producción. |
| Generación de PDF | ReportLab (Fase 22) | Primera generación de PDF real del proyecto (los boletines son upload manual, no generado). Sin dependencias de sistema (a diferencia de WeasyPrint/wkhtmltopdf, que necesitan Pango/Cairo o Chromium headless), así que no complica el `Dockerfile` del backend. |

### Autenticación

Sesión opaca en Redis + cookie `httpOnly`/`Secure`/`SameSite=Lax` — **no** JWT
guardado en el navegador. Un JWT en el cliente no se puede revocar antes de
expirar; una sesión en Redis sí, de forma instantánea (cambio de contraseña,
bloqueo de cuenta, logout remoto). Esto es crítico porque el sistema maneja
datos de menores y necesita poder cortar el acceso de inmediato ante una
cuenta comprometida. Se implementa en la Fase 4.

### Alta de cuentas de padres

Enlace de activación de un solo uso con expiración de 48 horas (el padre
define su propia contraseña), no contraseña temporal generada por el sistema
— ver `app.services.guardians.request_account_creation`/`activate_account`.

### Multi-institución (SaaS)

**Confirmado con el cliente: el producto es un SaaS multi-tenant** — la
visión de negocio no es una sola instalación para Happy Face, sino una
plataforma que distintas guarderías/colegios puedan usar, cada una con
sus propios datos aislados. La Fase 24 resuelve los dos gaps más directos:

- ~~Branding hardcodeado~~ — **resuelto**. `Institution` tiene `slug`
  (único, usado en la URL), `logo_url`/`logo_storage_key`, `primary_color`
  y `accent_color` (Fase 26 — un segundo hex para que el ítem activo del
  menú de `AdminShell` siga contrastando cuando `primary_color` ya pinta
  el fondo del sidebar completo). `UserPublic`/`GET /auth/me` incluyen
  la marca de la institución del usuario, así que `AdminShell`/
  `PortalShell`/`Logo` se "tematizan" solos apenas resuelven la sesión —
  sin llamada nueva. Desde la Fase 26, el propio Director edita esos
  campos cuando quiera vía `PATCH /api/v1/institutions/me`
  (`/admin/marca`) — antes solo se podían cargar una vez, en el momento
  del alta. Personalización deliberadamente acotada a dos colores (no la
  paleta turquí/amarillo/rojo completa) y solo `/login` tiene variante
  con marca antes de autenticar (`/g/{slug}/login`) — `activar-cuenta`/
  `recuperar-contrasena`/etc. siguen genéricas (sus tokens ya cargan
  `institution_id`, funcionan igual, solo no se ven personalizadas
  todavía). ~~Logo solo por URL externa pegada~~ — **resuelto en la
  Fase 29**: `POST /api/v1/institutions/me/logo` sube un archivo real
  reusando la misma infraestructura de `FileStorage`/URLs firmadas que
  ya sirven boletines/galería (`GET /institutions/logo/download/{token}`,
  pública a propósito para que se vea en pantallas sin autenticar) — la
  premisa original de que hacía falta "un mecanismo de archivo público
  sin firma" no era necesaria: alcanza con regenerar la URL firmada en
  cada respuesta, igual que ya hacen los boletines.
- ~~Sin onboarding~~ — **resuelto**. `POST /api/v1/institutions/signup`
  (público) crea la `Institution`, clona su propio catálogo de 4 roles
  (`Role` es por institución desde la Fase 25, ver más abajo) y reusa el
  flujo de activación por token ya existente
  (`app.services.users.activate_staff_account`, sin tocarlo) para que el
  primer Director defina su propia contraseña — mismo principio de
  siempre, nunca una temporal generada por el sistema. Pantalla
  `/registro`.
- **Sin selector de institución vía subdominio** — resuelto por path,
  no por subdominio (decisión explícita del cliente: evita depender de
  DNS/SSL wildcard, que no existe hoy). Solo `/login` tiene esa variante
  con slug; el resto del panel no necesita el slug en la URL porque la
  sesión ya resuelve `User.institution_id` server-side.
- ~~Aislamiento no auditado con datos reales de más de un tenant~~ —
  **auditado en la Fase 25** (dos frentes paralelos revisando cada
  endpoint que recibe un ID de recurso, con datos reales de más de una
  institución conviviendo). Confirmó y corrigió 2 fugas críticas: `Role`/
  `RolePermission` eran tablas **globales** (un Director podía editar el
  catálogo de permisos compartido y afectar a todas las instituciones —
  ahora `Role` tiene `institution_id`, cada institución nueva clona su
  propio catálogo de 4 roles al darse de alta) y `AuditLog` filtraba
  cross-tenant las filas sin actor, ej. altas de instituciones nuevas
  (ahora tiene una columna `institution_id` real, nullable solo para el
  caso legítimo sin tenant — un login fallido con un correo que no
  existe). Detalle completo en `progress.md`, sección Fase 25.
- ~~Hardening pendiente de las primitivas anti-IDOR~~ — **resuelto en
  la Fase 27**. `app/services/authorization.py` no verificaba
  `institution_id` por sí mismo, dependía de que el caller ya hubiera
  resuelto el recurso filtrado por institución — no era un bug
  explotable hoy (todos los call-sites ya filtraban bien), pero sí un
  riesgo latente para el próximo endpoint que no repitiera el patrón.
  Ahora `user_can_view_student`/`_event`/`_album` comparan
  `institution_id` ellas mismas como primer chequeo (ni un recurso
  `PUBLICO` cruza el límite de institución); `_enrollment`/`_charge`/
  `_report` lo heredan gratis por delegar en `user_can_view_student`.

Detalle completo de las Fases 24-27 (qué se construyó, qué se validó, y
qué queda fuera) en `progress.md`.

## Base de datos compartida en el VPS

El VPS de Oracle ya tiene una instancia de PostgreSQL compartida con otra
aplicación. Happy Face usa una **base de datos y un rol dedicados** dentro de
esa misma instancia (aislamiento sin levantar un Postgres adicional). En
desarrollo local se sigue usando un contenedor Postgres propio
(`docker-compose.dev.yml`); `DATABASE_URL` es la única variable que cambia
entre entornos. Ver `DEPLOYMENT.md`.

## Testing (desde la Fase 13)

**Backend** — unit (`app.domain.*`, funciones puras, sin DB) + integration
(API + Postgres/Redis reales, incluyendo los casos negativos de RBAC/anti-
IDOR — no basta con probarlo "en teoría"). Cada test corre dentro de su
propia transacción con SAVEPOINT, revertida al terminar
(`backend/tests/conftest.py`): ni las peticiones HTTP ni las factories que
crean datos directamente dejan residuos para el siguiente test, incluso
cuando la app hace `commit()` internamente (`join_transaction_mode=
"create_savepoint"` de SQLAlchemy). En CI esto corre sobre el Postgres
efímero del workflow; en local, contra una base de test dedicada
(`happyface_test`, separada de la de desarrollo) — ver CONTRIBUTING.md.

**Frontend E2E** — Playwright (`frontend/e2e/`), contra el stack real en
Docker (NGINX + frontend + backend + Postgres + Redis), nunca mocks: cubre
el flujo de login real (credenciales inválidas muestran el error real del
backend, login correcto redirige por rol, la sesión persiste al recargar
vía la cookie httpOnly, logout la invalida, acceso directo a una ruta
protegida sin sesión redirige a `/login`). Corre con `npm run test:e2e`
(ver CONTRIBUTING.md) — **todavía no está en el workflow de CI**: sumarlo
requeriría un job que levante el stack completo con Docker Compose,
espere los healthchecks y siembre datos, lo cual es una pieza de
infraestructura de CI en sí misma; se deja marcado como pendiente explícito
en vez de fingir que ya corre automático.

## Roadmap

```text
FASE 0   Análisis y arquitectura                    ✔ completada
FASE 1   Aprobación de decisiones pendientes         ✔ completada (parcial — ver abajo)
FASE 2   Inicialización del proyecto                 ✔ completada
FASE 3   Base de datos (modelo definitivo, migraciones, seeds)  ✔ completada
FASE 4   Auth/RBAC                                    ✔ completada
FASE 5   Estudiantes                                  ✔ completada
FASE 6   Padres/Acudientes                             ✔ completada
FASE 7   Grados/Cursos/Año académico + Matrículas + documentos  ✔ completada
FASE 8   Mensualidades/Pagos/Cartera + política de mora  ✔ completada
FASE 9   Boletines                                    ✔ completada
FASE 10  Dashboard                                     ✔ completada
FASE 11  Landing pública                               ✔ completada
FASE 12  Eventos + Mensajería básica + Galería         ✔ completada
FASE 13  Testing exhaustivo (unit/integration/E2E)      ✔ completada
FASE 14  Hardening de seguridad                         ✔ completada
FASE 15  Docker de producción                           ✔ completada
FASE 16  Despliegue en Oracle Cloud                     ✔ documentado (sin ejecutar — ver nota)
FASE 17  Monitoring + Backups verificados               ✔ documentado (backups probados; monitoreo externo pendiente)
FASE 18  UI completa: panel Director + portal Acudiente ✔ completada
FASE 19  Usuarios, roles y auditoría                    ✔ completada
FASE 20  Edición de permisos por rol                    ✔ completada
FASE 21  Recuperación/cambio de contraseña (UI)         ✔ completada
FASE 22  Pulido de marca + logo + certificados por año  ✔ completada
FASE 23  Paginación real en listados grandes            ✔ completada
FASE 24  SaaS: alta de instituciones + branding por tenant ← este commit
```

**Fases 18 a 24** no estaban en el roadmap original de FASE 0 — se
agregan después de cerrar la Fase 17, a solicitud explícita. La Fase 18
resuelve el hueco documentado en la sección "Frontend — rutas" (arriba):
`/admin` y `/portal` eran solo placeholders pese a que toda la
funcionalidad de negocio ya existía y estaba probada en la API. La Fase 19
resuelve el hueco operativo que quedó documentado en API.md tras la Fase
14: no había ninguna forma de que un Director gestionara otras cuentas ni
consultara la auditoría salvo por acceso directo a la base. La Fase 20
resuelve el primero de los pendientes documentados al cierre de la Fase
19: `GET /api/v1/roles` era de solo lectura, así que cambiar qué puede
hacer un rol requería editar `scripts/seed.py` a mano y correr el seed de
nuevo. La Fase 21 resuelve un hueco distinto, encontrado al auditar si
"ya estaban todas las vistas": el backend tenía desde la Fase 4 los
endpoints de recuperar/restablecer/cambiar contraseña sin ninguna
pantalla — `/login` no dejaba avanzar a un usuario con
`must_change_password: true`, solo le mostraba un mensaje pidiéndole
contactar al Director. La Fase 22 responde feedback directo del cliente
sobre la Fase 18 (colores de marca no aplicados de forma consistente en
la landing/login, falta de un logo, diseño "muy minimalista") y agrega
una feature nueva sin precedente en el roadmap: certificados en PDF, uno
por cada año académico que un estudiante cursó o en el que quedó
matriculado. La Fase 23 resuelve el pendiente de "paginación real en
listados grandes" que venía repitiéndose desde la Fase 18 — el backend ya
paginaba de verdad en 6 de 9 dominios, pero el frontend descartaba el
`meta` y pedía todo de una vez; se volvió un bug real en la Fase 22
cuando la base de dev acumuló 500+ estudiantes y el buscador de
boletines/certificados/cartera dejó de encontrar a la mayoría. La Fase 24
resuelve, a pedido explícito del cliente, dos de los tres gaps documentados
en la sección "Multi-institución (SaaS)" de arriba: alta de instituciones
sin tocar la base a mano, y que cada una vea su propio nombre/logo/color
desde el primer login — ver esa sección para el detalle técnico completo.
Detalle de qué se construyó y qué se validó de verdad contra el backend
real (para todas las fases de esta lista) en `progress.md`.

Decisiones aprobadas hasta ahora: accesos de infraestructura ya existen
(Oracle Cloud, GitHub, dominio), recorte de Mensajería/Eventos fuera del MVP,
política de mora sin bloqueo automático (solo aviso + cartera). Decisiones aún
abiertas (no bloquean la Fase 2, sí bloquean fases posteriores): shape exacto
del VPS (Ampere ARM vs x86), nombre real del dominio, testing E2E con
Playwright, alcance de facturación electrónica DIAN, idioma único vs i18n.

**Nota sobre las Fases 16/17**: "accesos ya existen" (arriba) nunca vino con
las credenciales concretas (IP del VPS, nombre real de dominio, acceso SSH)
— siguen siendo dos de las decisiones "aún abiertas" de la lista de arriba,
sin resolver. Por eso estas dos fases se completaron como documentación y
herramientas *listas para ejecutar* (runbooks paso a paso, el servicio
`certbot`, `scripts/backup_db.sh`/`restore_db.sh` probados de verdad contra
un Postgres real), no como un despliegue real ya hecho — ver DEPLOYMENT.md,
BACKUPS.md y MONITORING.md para el detalle exacto de qué se pudo probar y
qué queda pendiente de ejecutar el día que existan esas credenciales.
