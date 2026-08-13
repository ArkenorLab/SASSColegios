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
- **Pendiente**: file upload/Object Storage llega en la Fase 9.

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

## Reglas operativas

- Nunca contraseñas en texto plano: hashing con salt (Argon2) — ver arriba.
- Nunca `.env` ni secretos reales en Git — solo `.env.example` con placeholders.
- Nunca datos reales de niños en desarrollo, CI, issues, PRs, capturas o logs
  (usar siempre seed data ficticio).
- Reportar cualquier hallazgo de seguridad directamente a quien administra el
  repositorio; no abrir issues públicos con detalles explotables.
