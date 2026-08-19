# Seguridad y privacidad — Happy Face

Este sistema maneja información de menores de edad (identidad, salud, fotos,
finanzas familiares). La seguridad no es una fase, es un requisito
transversal a todas las fases del roadmap.

## Modelo de amenazas (OWASP) y mitigaciones

| Amenaza | Mitigación |
|---|---|
| SQL Injection | ORM parametrizado (SQLAlchemy), cero SQL crudo con interpolación de strings |
| XSS | Sanitización de entradas, escape automático de React, CSP vía headers de NGINX |
| CSRF | Cookies `SameSite=Lax/Strict` + verificación de origen en escritura |
| IDOR / BOLA | Cada endpoint que recibe un `id` re-valida pertenencia real del recurso al usuario autenticado (ej. `student_id` ∈ hijos del `user_id` de la sesión), nunca solo por rol |
| Brute force / credential stuffing | Rate limiting en `/api/v1/auth/login` (ver `infra/nginx/nginx.conf`), backoff progresivo, bloqueo temporal, auditoría de intentos fallidos |
| Session hijacking | Cookies `httpOnly` + `Secure` + `SameSite`, rotación de session id al login, invalidación en Redis al logout/cambio de contraseña |
| Broken access control / privilege escalation | RBAC evaluado en backend en cada request, permisos explícitos, tests de autorización por rol en CI |
| Path traversal / file upload attacks | Nombres de archivo generados por el sistema, validación de extensión + MIME real + tamaño máximo, storage fuera del contenedor (Object Storage) |
| Mass assignment | DTOs explícitos de entrada; nunca deserializar el body directo sobre el modelo ORM |
| Fuga de archivos privados | URLs firmadas con expiración corta, nunca bucket público, verificación de autorización antes de emitir la URL |
| Fuga cross-tenant (multi-institución) | Toda consulta que resuelve un recurso por `id` filtra primero por `institution_id` de la sesión; las primitivas anti-IDOR además verifican `institution_id` por sí mismas como segunda capa, sin depender de que el caller lo haya hecho bien |
| Condiciones de carrera (TOCTOU) | Invariantes de negocio reforzadas con restricciones `UNIQUE` a nivel de base de datos, nunca solo un `SELECT` previo en la app — la app maneja el conflicto (`IntegrityError`) en vez de asumir que su propia lectura sigue siendo válida al momento de escribir |

Principio aplicado a toda funcionalidad nueva: antes de construirla, se
documenta explícitamente "¿cómo podría abusar de esto un usuario malicioso?" y
su mitigación — especialmente en autenticación, archivos, datos de menores,
pagos, mensajes y fotografías.

## Privacidad de datos de menores (Colombia)

- **Ley 1581 de 2012**: el tratamiento de datos de menores está prohibido
  salvo que sea de naturaleza pública, y siempre debe responder al interés
  superior del niño. Autoridad: Superintendencia de Industria y Comercio (SIC).
- **Decreto 1377 de 2013**, artículo 12: el representante legal otorga la
  autorización de tratamiento; debe respetar el interés superior del menor y
  asegurar sus derechos fundamentales.

Implicaciones de diseño:

1. Autorización explícita y **versionada** del acudiente al matricular
   (tratamiento de datos + uso de imagen), con fecha y quién la otorgó.
2. Minimización: solo se recolectan los campos que se usan operativamente;
   información médica sensible es una categoría reforzada con acceso auditado.
3. Fotos/videos de menores nunca públicos por defecto.
4. Procedimiento (aunque sea manual al inicio) para que un acudiente solicite
   corrección o eliminación de los datos de su hijo.

**Esto es una guía de ingeniería, no un dictamen legal.** El texto final de
autorización de tratamiento de datos debe validarse con asesoría legal antes
de producción real.

## Estado de las mitigaciones de la tabla anterior

- **Implementado (Fase 4)**: hashing de contraseñas (Argon2), sesiones
  opacas en Redis + cookie `httpOnly`/`Secure`/`SameSite`, invalidación de
  sesión en logout y en cambio/reseteo de contraseña, bloqueo de cuenta tras
  intentos fallidos, RBAC (`app.core.deps.require_permission`) evaluado en
  cada request, auditoría de login/logout/cambio de contraseña.
- **Implementado (Fase 5)**: IDOR/BOLA concreto en `/students/{id}` — ver
  `app.services.authorization.user_can_view_student`. Un acudiente sin
  vínculo recibe `404` (no `403`, para no confirmar que el recurso existe).
  El mismo principio se extendió en fases posteriores a matrículas,
  mensualidades, boletines, eventos, mensajería y galería — ver
  `app.services.authorization` completo.
- **Implementado (Fase 9)**: file upload — nombres de archivo generados por
  el sistema (nunca el original del usuario), validación de contenido real
  por magic bytes (nunca solo extensión/MIME declarado), tamaño máximo,
  storage fuera del contenedor (volumen Docker dedicado hoy, adaptador
  listo para Oracle Object Storage en la Fase 16). Descarga vía URL firmada
  de corta duración, nunca un path público directo.
- **Implementado (Fase 14)**: CSP real en NGINX (antes la tabla de arriba
  la daba por hecha y no existía — ver el hallazgo más abajo), rate
  limiting extendido a todos los endpoints de autenticación (no solo
  login), `SECRET_KEY` no puede quedarse en su valor por defecto fuera de
  desarrollo (falla al arrancar en vez de operar con un hueco silencioso),
  documentación de la API (Swagger/ReDoc) deshabilitada fuera de
  desarrollo.
- **Implementado (Fase 19)**: gestión de usuarios (invitar/listar/activar/
  desactivar) y visor de auditoría vía API — ver `POST /api/v1/users/invite`
  y `GET /api/v1/audit-logs` en API.md.
- **Implementado (Fase 20)**: `PUT /api/v1/roles/{id}/permissions` — ya no
  hace falta editar `scripts/seed.py` a mano para cambiar qué puede hacer
  un rol. Guardrail explícito: rechaza cualquier cambio que deje el
  sistema sin ningún rol con `users:manage` (nadie podría volver a
  gestionar usuarios ni deshacer el propio cambio).
- **Implementado (Fases 24/25)**: SaaS multi-tenant real. La Fase 25 hizo
  una auditoría completa de aislamiento entre instituciones y corrigió 3
  fugas cross-tenant reales — ver "Hallazgos de la Fase 25" más abajo.
- **Implementado (Fase 27)**: las primitivas anti-IDOR
  (`app.services.authorization`) verifican `institution_id` por sí
  mismas como segunda capa, en vez de depender solo de que el caller
  haya resuelto el recurso filtrado por institución — ver "Hallazgos de
  la Fase 27" más abajo.
- **Implementado (Fase 28)**: `conversation_participants.user_id` gana
  una restricción `UNIQUE` — cierra una condición de carrera real
  (`get_or_create_conversation_for_padre`) que podía dejar a un
  acudiente con la mensajería rota permanentemente. Ver la fila
  "Condiciones de carrera" de la tabla de arriba.
- **Implementado (Fase 29)**: upload real de logo institucional
  (`POST /api/v1/institutions/me/logo`) sigue exactamente el mismo
  patrón de URL firmada de corta duración que boletines/galería —
  nunca un archivo servido por path público directo.
- **Pendiente, sin fase asignada**: configuración institucional vía API
  (hoy solo existe por acceso directo a la base) — ver la nota en API.md,
  sección "Grupos de endpoints planeados".
- **Pendiente, hallazgo de bajo impacto (Fase 30)**: `mark_conversation_read`
  puede lanzar una condición de carrera benigna similar a la de la Fase 28
  (`IntegrityError` en `message_reads` bajo doble-montaje de React) — el
  frontend ya ignora esa llamada específica (`.catch(() => {})`) así que
  no hay impacto visible para el acudiente, pero conviene aplicarle el
  mismo patrón de la Fase 28 (constraint + manejo explícito del conflicto)
  en una futura fase de hardening de mensajería.

### Incidente detectado en la Fase 5 (corregido antes de mergear)

La primera versión de `user_can_view_student` decidía el alcance por
"¿existe un `Guardian` vinculado a este `user_id`?" en vez de por el ROL de
la cuenta. Resultado: una cuenta con rol PADRE que **todavía no** tenía un
`Guardian` vinculado (el caso normal antes de que la Fase 6 termine de
asociarlo) caía en la rama "no es acudiente → acceso total", exactamente al
revés de lo que se buscaba. Los tests de integración (`test_padre_cannot_
view_unrelated_student_by_id`, `test_padre_without_linked_children_sees_
empty_list`) lo detectaron antes de mergear a `develop`. Corrección: la
decisión ahora se toma por `user.role.name`, y solo dentro de la rama PADRE
se resuelve el `Guardian` — si no existe, el resultado es "sin acceso", no
"acceso total". Ver el commit de la Fase 5 para el diff completo.

### Hallazgos de la Fase 14 (auditoría completa contra la tabla de amenazas)

Se revisó cada fila de la tabla de amenazas contra el código real (no solo
contra lo que la documentación decía) y se corrigieron cuatro huecos reales:

1. **CSP inexistente**: la tabla de amenazas decía "CSP vía headers de
   NGINX" desde la Fase 0, pero `infra/nginx/nginx.conf` nunca tuvo esa
   directiva — un caso de documentación aspiracional nunca implementada.
   Agregada (`default-src 'self'` + explícitamente sin orígenes externos
   para scripts/estilos/imágenes/fuentes, salvo `'unsafe-inline'` como
   concesión pragmática para el script de hidratación de Next.js — ver el
   comentario en `nginx.conf` sobre por qué no vale la pena una CSP basada
   en nonces todavía).
2. **Rate limiting incompleto**: solo `/api/v1/auth/login` tenía
   `limit_req` en NGINX. `/forgot-password` quedaba abierto a spam/
   enumeración por timing sin ninguna fricción; `/reset-password` y
   `/activate-account` sin protección adicional frente a fuerza bruta
   (aunque el token en sí, firmado con HMAC, es inviable de adivinar).
   Extendido el mismo `limit_req zone=auth_zone` a los cuatro endpoints.
3. **`SECRET_KEY` sin red de seguridad**: `Settings.secret_key` tenía un
   valor por defecto público (`"change-me-in-env"`, literal en el código
   fuente) y nada impedía arrancar en producción sin sobreescribirlo. Ese
   valor firma los tokens de reseteo de contraseña, activación de cuenta y
   descarga de boletines/fotos — con el default conocido, cualquiera podría
   forjar un token válido para tomar cualquier cuenta o descargar cualquier
   archivo. `get_settings()` ahora falla al arrancar (`RuntimeError`) si
   `APP_ENV` no es `development` y `SECRET_KEY` sigue en su default.
4. **Documentación de la API expuesta en producción**: Swagger UI/ReDoc/
   `openapi.json` quedaban siempre habilitados — reconocimiento gratis
   (lista completa de endpoints y schemas) para quien ataque la API real,
   sin aportar nada a un usuario real (no hay UI pública que los consuma).
   Deshabilitados fuera de desarrollo en `app.main.create_app`.

También se encontró (documentado en API.md) que el grupo de endpoints de
administración (`/users /roles /permissions /audit-logs`) nunca tuvo una
fase real asignada tras la planeación inicial de FASE 0 — resuelto en las
Fases 19/20 (ver arriba). Solo queda pendiente `/settings` (configuración
institucional, ej. política de mora), hoy únicamente editable por acceso
directo a la base.

### Hallazgos de la Fase 25 (auditoría de aislamiento multi-tenant)

Con el producto ya confirmado como SaaS multi-tenant (Fase 24), se hizo
una auditoría dedicada — dos frentes en paralelo revisando cada endpoint
que recibe un `id` de recurso, con datos reales de más de una institución
conviviendo — y se encontraron y corrigieron 2 fugas críticas y 1 de
hardening:

1. **`DELETE /students/{id}/guardians/{guardian_id}`** no validaba que el
   estudiante perteneciera a la institución del actor antes de borrar el
   vínculo, a diferencia de su endpoint hermano (`POST`, que sí lo hacía)
   — cualquier cuenta con `guardians:write` podía desvincular un acudiente
   real de un estudiante de **otra institución**.
2. **`PUT /roles/{id}/permissions`**: `Role`/`RolePermission` eran tablas
   **globales** (decisión tomada antes de que existiera multi-tenant
   real) — un Director de una institución podía editar el catálogo de
   permisos compartido y afectar instantáneamente a todas las demás.
   Corregido: `Role` pasa a ser por institución, cada una clona su propio
   catálogo al darse de alta.
3. **`GET /audit-logs`**: el filtro exponía a cualquier institución las
   filas de auditoría sin actor (altas de instituciones nuevas, intentos
   de login fallidos con un correo inexistente) — `AuditLog` gana una
   columna `institution_id` real, explícita en cada uno de los ~39
   call-sites que registran un evento (sin default, para que cada caller
   lo piense en vez de olvidarlo en silencio).

**Hallazgo de hardening, documentado entonces y resuelto en la Fase 27**:
las primitivas anti-IDOR (`user_can_view_student`, etc.) no verificaban
`institution_id` por sí mismas — dependían de que el caller ya hubiera
resuelto el recurso filtrado por institución. No era explotable en ese
momento (todos los call-sites reales filtraban bien), pero sí un riesgo
latente para el próximo endpoint que no repitiera el patrón.

### Hallazgos de la Fase 27 (hardening de las primitivas anti-IDOR)

Cierra el hallazgo de hardening de la Fase 25. `user_can_view_student`,
`user_can_view_event` y `user_can_view_album` ahora comparan
`entidad.institution_id != user.institution_id` como primer chequeo,
antes de cualquier lógica de rol o visibilidad — ni siquiera un evento o
álbum marcado `PUBLICO` cruza el límite de institución.
`user_can_view_enrollment`/`_charge`/`_report` no necesitaron cambio de
código: ya delegaban en `user_can_view_student`, así que heredan el
guardrail nuevo gratis. Sin cambio de firma en ninguna de las 6 funciones
ni en sus call-sites — `user.institution_id` y el `institution_id` del
propio recurso (directo o vía el `Student` que la función ya carga)
alcanzan para el chequeo.

## Recordatorios generales

- Nunca contraseñas en texto plano: hashing con salt (Argon2) — ver arriba.
- Nunca `.env` ni secretos reales en Git — solo `.env.example` con placeholders.
- Nunca datos reales de niños en desarrollo, CI, issues, PRs, capturas o logs
  (usar siempre seed data ficticio).
- Reportar cualquier hallazgo de seguridad directamente a quien administra el
  repositorio; no abrir issues públicos con detalles explotables.
