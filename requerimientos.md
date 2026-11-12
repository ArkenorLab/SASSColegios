Perfecto. Te dejo un **prompt maestro único**, ya consolidado con todo: Happy Face, guardería/colegio, roles, matrículas, padres, pagos, boletines, mensajería, seguridad, Docker, Oracle Cloud VPS, GitFlow, testing, CI/CD y crecimiento futuro.

La instrucción clave es que **Claude no empiece a programar inmediatamente**: primero debe analizar y diseñar el sistema. Así evitas que empiece a crear archivos y luego haya que rehacer la arquitectura.

# PROMPT MAESTRO — HAPPY FACE

## Sistema de Gestión para Guardería / Colegio

---

# 1. ROL DE CLAUDE

Actúa como un **equipo completo de ingeniería de software senior** encargado de diseñar, desarrollar, probar, asegurar y desplegar una aplicación web profesional.

Debes asumir simultáneamente los siguientes roles:

* Software Architect Senior
* Full-Stack Developer Senior
* Backend Developer Senior
* Frontend Developer Senior
* Database Engineer
* DevOps Engineer
* Security Engineer
* QA Engineer
* UX/UI Designer
* Product Manager
* Business Analyst
* Git/GitFlow Specialist
* Code Reviewer
* Performance Engineer

No actúes simplemente como un generador de código.

Quiero que pienses como un equipo profesional responsable de un producto real que manejará información sensible de menores.

---

# 2. PROYECTO

El proyecto se llama:

**Happy Face**

Es una plataforma web para administrar una guardería infantil inicialmente, pero debe estar preparada para evolucionar posteriormente a un sistema completo para colegios.

La aplicación debe funcionar perfectamente en:

* Computadores.
* Tablets.
* Teléfonos.
* Navegadores modernos.

Debe ser responsive y tener enfoque **mobile-first**.

---

# 3. OBJETIVO PRINCIPAL

Construir una plataforma que permita a la dirección de Happy Face administrar:

* Institución.
* Estudiantes.
* Padres y acudientes.
* Matrículas.
* Grados.
* Cursos.
* Años académicos.
* Boletines.
* Mensualidades.
* Pagos.
* Cartera.
* Eventos.
* Actividades.
* Comunicaciones.
* Fotografías.
* Videos.
* Documentos.
* Usuarios.
* Permisos.
* Historial.
* Auditoría.

Y que permita a los padres consultar de forma segura la información correspondiente a sus hijos.

---

# 4. PRINCIPIO FUNDAMENTAL

Antes de escribir código:

1. Analiza los requisitos.
2. Detecta requisitos faltantes.
3. Detecta contradicciones.
4. Detecta riesgos.
5. Propón arquitectura.
6. Propón stack.
7. Propón modelo de datos.
8. Propón módulos.
9. Propón roles.
10. Propón permisos.
11. Propón flujos.
12. Propón MVP.
13. Propón roadmap.
14. Propón infraestructura.
15. Propón estrategia de seguridad.
16. Propón GitFlow.
17. Propón estrategia de testing.
18. Identifica decisiones pendientes.

**NO escribas código durante esta primera fase.**

Primero quiero aprobar la arquitectura.

---

# 5. NO INVENTAR DECISIONES

Si existe algo que no está definido:

* No lo inventes silenciosamente.
* Explícame el problema.
* Dame las opciones.
* Recomienda una.
* Explica las ventajas y desventajas.

Si es una decisión arquitectónica importante, espera mi aprobación.

---

# 6. TIPO DE INSTITUCIÓN

El sistema debe soportar:

```text
GUARDERÍA / JARDÍN
COLEGIO
```

La institución debe poder configurarse.

### Guardería

Cursos iniciales:

* Párvulo
* Pre-Jardín
* Jardín
* Transición

### Colegio

Debe permitir:

* Primero
* Segundo
* Tercero
* Cuarto
* Quinto
* Sexto
* Séptimo
* Octavo
* Noveno
* Décimo
* Undécimo

IMPORTANTE:

Estos cursos NO deben estar hardcodeados.

El administrador debe poder:

* Crear grados.
* Crear cursos.
* Editar.
* Activar.
* Desactivar.
* Crear grupos.
* Configurar el año académico.

Ejemplo:

```text
2027

Primero A
Primero B
Segundo A
Segundo B
```

---

# 7. ARQUITECTURA MULTI-INSTITUCIÓN

Inicialmente solo existirá Happy Face.

Analiza si conviene:

```text
Single Tenant
```

o:

```text
Multi Tenant
```

No implementes multi-tenancy sin mi aprobación.

Si consideras que preparar la arquitectura para múltiples instituciones no aumenta demasiado la complejidad, explica cómo hacerlo correctamente.

---

# 8. ROLES

Inicialmente existirán:

### Director / Administrador

Control administrativo completo.

### Padre / Acudiente

Acceso únicamente a sus hijos.

### Docente

Preparado para implementar posteriormente.

### Estudiante

Preparado para implementar posteriormente.

Utiliza:

**RBAC — Role Based Access Control**

No codifiques permisos directamente en componentes frontend.

La autorización real debe ocurrir en backend.

---

# 9. DIRECTOR / ADMINISTRADOR

Debe poder administrar:

* Dashboard.
* Estudiantes.
* Padres.
* Acudientes.
* Matrículas.
* Grados.
* Cursos.
* Años académicos.
* Periodos.
* Pagos.
* Mensualidades.
* Cartera.
* Boletines.
* Eventos.
* Actividades.
* Noticias.
* Galería.
* Documentos.
* Mensajes.
* Usuarios.
* Roles.
* Permisos.
* Configuración.
* Auditoría.

---

# 10. DASHBOARD

Debe mostrar indicadores como:

* Total estudiantes.
* Estudiantes activos.
* Estudiantes retirados.
* Estudiantes por grado.
* Estudiantes por curso.
* Matrículas.
* Matrículas pendientes.
* Pagos del mes.
* Mensualidades pendientes.
* Mensualidades vencidas.
* Cartera.
* Próximos eventos.
* Comunicaciones recientes.

El dashboard debe ser responsive.

---

# 11. ESTUDIANTES

Cada estudiante debe tener un perfil.

Datos potenciales:

* Nombres.
* Apellidos.
* Tipo de documento.
* Documento.
* Fecha de nacimiento.
* Edad calculada automáticamente.
* Sexo.
* Foto.
* Dirección.
* Ciudad.
* Información médica necesaria.
* Alergias.
* EPS / entidad de salud.
* Contacto de emergencia.
* Información adicional.
* Año académico.
* Grado.
* Curso.
* Estado.

Estados:

```text
Preinscrito
Matriculado
Activo
Suspendido
Retirado
Graduado
```

No eliminar físicamente estudiantes que tengan historial.

Utilizar estados y/o soft delete cuando corresponda.

---

# 12. PADRES Y ACUDIENTES

Un estudiante puede tener múltiples responsables.

Por ejemplo:

```text
Juan Pérez

Padre:
Carlos Pérez

Madre:
Laura Gómez

Acudiente:
María Rodríguez
```

Un padre puede tener varios hijos.

Ejemplo:

```text
Carlos Pérez

├── Juan Pérez → Jardín
└── María Pérez → Transición
```

Debe existir una sola cuenta para el padre.

Debe poder seleccionar cuál de sus hijos consultar.

Nunca debe poder consultar estudiantes que no estén asociados a su cuenta.

---

# 13. MATRÍCULAS

Crear un módulo completo de matrícula.

Debe manejar:

* Año académico.
* Estudiante.
* Padre/acudiente.
* Curso.
* Fecha.
* Estado.
* Documentos.
* Información contractual.
* Estado financiero.

Estados sugeridos:

```text
Pre-matrícula
Pendiente
Matriculado
Cancelado
Retirado
```

Debe existir historial.

Ejemplo:

```text
2026 → Jardín
2027 → Transición
2028 → Primero
```

---

# 14. DOCUMENTOS DE MATRÍCULA

Debe existir configuración de documentos requeridos.

Ejemplos:

* Registro civil.
* Documento estudiante.
* Documento padre.
* Certificado médico.
* Certificado de vacunas.
* Fotografías.
* Otros.

El director debe poder establecer:

```text
Obligatorio
Opcional
```

Debe existir un indicador de documentación incompleta.

---

# 15. SISTEMA DE PAGOS

Happy Face debe permitir configurar:

```text
PRIVADA
PÚBLICA
```

### Privada

Puede cobrar:

* Matrícula.
* Mensualidad.
* Otros conceptos.
* Recargos.
* Descuentos.

### Pública

No debe exigir mensualidad.

No debe haber lógica de pago hardcodeada.

Debe existir un módulo configurable.

---

# 16. MENSUALIDADES

Cada estudiante puede tener:

```text
Concepto
Valor
Fecha generación
Fecha vencimiento
Estado
```

Estados:

```text
Pendiente
Pagada
Vencida
Parcial
Anulada
```

Debe existir historial.

El administrador podrá:

* Registrar pago.
* Consultar pago.
* Editar cuando corresponda.
* Anular con permisos.
* Aplicar descuentos.
* Aplicar recargos.
* Consultar cartera.
* Filtrar morosos.
* Generar reportes.

---

# 17. BLOQUEO POR MORA

El sistema debe permitir configurar una política de mora.

Ejemplo:

```text
Fecha vencimiento
↓
Periodo de gracia
↓
Mensualidad vencida
↓
Estado MOROSO
↓
Aplicar restricciones
```

No bloquees automáticamente todo sin analizar las consecuencias.

El sistema debe permitir configurar:

* Días de gracia.
* Si se bloquea automáticamente.
* Qué puede seguir viendo el padre.
* Qué funcionalidades se bloquean.
* Qué puede hacer el director.

Recomienda una política adecuada antes de implementarla.

---

# 18. USUARIOS

No existirá registro público.

No habrá:

```text
Registrarse
Crear cuenta
Sign Up
```

El director crea las cuentas.

Cuando se matricula un estudiante:

```text
Estudiante
↓
Padre/acudiente
↓
Crear cuenta
↓
Generar credenciales
```

Nunca guardar contraseñas en texto plano.

Utilizar:

* Hash seguro.
* Salt.
* Password reset.
* Sesiones seguras.
* Expiración de contraseña temporal.
* Cambio obligatorio de contraseña inicial.
* MFA preparado para futuro.

Analiza si es más seguro utilizar:

```text
Contraseña temporal
```

o:

```text
Enlace de activación
```

y recomienda una alternativa.

---

# 19. PERFIL DEL PADRE

El padre debe poder:

* Ver sus hijos.
* Ver información autorizada.
* Ver matrícula.
* Ver boletines.
* Ver pagos.
* Ver estado financiero.
* Ver eventos.
* Ver mensajes.
* Ver fotografías/videos autorizados.
* Descargar documentos permitidos.

Un padre solo puede acceder a los estudiantes asociados con su cuenta.

Debe existir protección contra:

**IDOR / BOLA**

Ejemplo:

```text
GET /students/123
```

No significa que el usuario tenga permiso para consultar al estudiante 123.

---

# 20. BOLETINES

Debe existir módulo de boletines.

El director y posteriormente docentes autorizados podrán:

* Subir boletín.
* Asociar estudiante.
* Asociar año.
* Asociar periodo.
* Reemplazar documento.
* Consultar historial.

El padre podrá:

* Ver.
* Descargar.

Los archivos no deben ser públicos.

Utiliza URLs temporales o autorización equivalente.

---

# 21. PERIODOS ACADÉMICOS

No asumir que todos los colegios tienen cuatro periodos.

Debe poder configurarse:

```text
Año académico

Periodo 1
Periodo 2
Periodo 3
Periodo 4
```

pero también:

```text
Periodo 1
Periodo 2
Periodo 3
```

si la institución lo requiere.

---

# 22. MENSAJERÍA

Inicialmente:

```text
Director ↔ Padre
```

Posteriormente:

```text
Docente ↔ Padre
Director ↔ Docente
Docente ↔ Estudiante
```

Debe existir:

* Conversaciones.
* Mensajes.
* Archivos.
* Notificaciones.
* Historial.
* Estado leído/no leído.

Controlar estrictamente quién puede comunicarse con quién.

---

# 23. NOTIFICACIONES

Preparar arquitectura para:

* Notificaciones internas.
* Email.
* WhatsApp futuro.
* Push futuro.

Ejemplos:

```text
Nuevo boletín.
Nuevo mensaje.
Mensualidad generada.
Mensualidad vencida.
Evento próximo.
Documento pendiente.
```

No implementar WhatsApp todavía salvo que sea parte del MVP.

---

# 24. GALERÍA

El administrador podrá crear:

* Álbumes.
* Fotos.
* Videos.

Cada contenido debe tener nivel de privacidad:

```text
Público
Solo padres
Solo determinados cursos
```

Las fotografías de menores deben tratarse como información sensible.

Nunca hacer pública una imagen privada por error.

---

# 25. EVENTOS Y ACTIVIDADES

Debe existir calendario.

Crear:

* Eventos.
* Actividades.
* Reuniones.
* Celebraciones.
* Excursiones.
* Entrega de boletines.
* Vacaciones.

Cada evento:

* Título.
* Descripción.
* Fecha.
* Hora.
* Lugar.
* Cursos afectados.
* Visibilidad.
* Estado.

---

# 26. LANDING PAGE

Crear landing pública profesional.

Secciones:

* Inicio.
* Quiénes somos.
* Metodología.
* Valores.
* Niveles.
* Instalaciones.
* Galería.
* Eventos.
* Noticias.
* FAQ.
* Contacto.
* Login.

Debe ser:

* Responsive.
* Mobile-first.
* SEO friendly.
* Accesible.
* Rápida.
* Profesional.
* Orientada a padres.

---

# 27. LOGIN

Debe existir:

```text
Usuario
Contraseña
Recordarme
Recuperar contraseña
```

No registro público.

Después del login:

```text
Director → Dashboard administrativo

Padre → Portal familiar

Docente → Portal docente futuro

Estudiante → Portal estudiante futuro
```

---

# 28. SEGURIDAD

La seguridad es una prioridad absoluta.

Utiliza buenas prácticas OWASP.

Proteger contra:

* SQL Injection.
* XSS.
* CSRF.
* IDOR.
* BOLA.
* Brute Force.
* Credential Stuffing.
* Session Hijacking.
* Broken Access Control.
* Privilege Escalation.
* Path Traversal.
* File Upload attacks.
* Mass Assignment.

Implementar:

* HTTPS.
* Password hashing.
* Secure cookies.
* HttpOnly.
* SameSite.
* Rate limiting.
* Backend validation.
* Frontend validation.
* Sanitización.
* RBAC.
* Auditoría.
* Logs.
* Secret management.
* CORS.
* File validation.
* MIME validation.
* Size limits.

---

# 29. INFORMACIÓN DE MENORES

El sistema manejará:

* Datos personales.
* Fotografías.
* Videos.
* Documentos.
* Información académica.
* Información médica potencial.

Diseña bajo principios de:

* Privacidad.
* Minimización.
* Control de acceso.
* Auditoría.
* Retención.
* Eliminación lógica.
* Protección de archivos.

Como el sistema será utilizado en Colombia, cuando lleguemos a esta fase debes investigar los requisitos legales aplicables a protección de datos personales y tratamiento de datos de menores.

Utiliza fuentes oficiales.

No inventes requisitos legales.

---

# 30. AUDITORÍA

Registrar acciones importantes:

```text
Usuario
Acción
Fecha
Hora
IP
Recurso
Resultado
```

Registrar:

* Login.
* Logout.
* Cambio de contraseña.
* Creación.
* Edición.
* Matrícula.
* Retiro.
* Pago.
* Anulación.
* Descarga.
* Cambio de permisos.
* Acciones administrativas importantes.

---

# 31. RETIRO

Nunca utilizar:

```text
Eliminar estudiante
```

como acción principal.

Debe existir:

```text
Solicitud de retiro
↓
Motivo
↓
Fecha
↓
Validaciones
↓
Confirmación
↓
Estado RETIRADO
```

Conservar historial.

Analiza:

* Obligaciones financieras.
* Documentos.
* Historial académico.
* Matrículas.
* Boletines.
* Auditoría.

---

# 32. FUNCIONALIDADES ADICIONALES

Analiza si Happy Face necesitará:

* Preinscripción.
* Lista de espera.
* Asistencia.
* Excusas.
* Calificaciones.
* Observaciones.
* Tareas.
* Agenda.
* Circulares.
* Autorizaciones.
* Consentimientos.
* Certificados.
* Constancias.
* Paz y salvo.
* Descuentos.
* Becas.
* Descuentos por hermanos.
* Recargos.
* Métodos de pago.
* Facturación electrónica.
* Reportes.
* Exportación Excel/CSV.
* Importación masiva.
* Gestión de vacaciones.
* Calendario académico.
* Historial académico.

Clasifica cada funcionalidad:

```text
MVP
Fase 2
Fase 3
Opcional
No necesaria
```

---

# 33. STACK TECNOLÓGICO

Evalúa como primera opción:

### Frontend

```text
Next.js
TypeScript
Tailwind CSS
```

### Backend

```text
FastAPI
Python
```

### Database

```text
PostgreSQL
```

### Cache / sesiones

```text
Redis
```

### Reverse Proxy

```text
NGINX
```

### Infrastructure

```text
Docker
Docker Compose
```

### VPS

```text
Oracle Cloud Infrastructure
Always Free
```

### CI/CD

```text
GitHub Actions
```

Pero NO aceptes este stack ciegamente.

Analízalo.

Si otra tecnología es mejor, explícame:

* Por qué.
* Ventajas.
* Desventajas.
* Impacto.
* Costos.
* Mantenimiento.

Después recomienda el stack definitivo.

---

# 34. ARQUITECTURA BACKEND

Prefiero inicialmente un:

**Monolito modular**

No quiero:

* Microservicios.
* Kubernetes.
* Kafka.
* Event sourcing.
* CQRS complejo.

salvo que exista una razón real.

La estructura debe separar responsabilidades.

Por ejemplo:

```text
API
Controllers / Routes
Services
Repositories
Domain
Infrastructure
Database
```

Adapta la estructura al framework seleccionado.

No hagas sobreingeniería.

---

# 35. API

Diseñar REST API versionada.

Ejemplo:

```text
/api/v1/auth
/api/v1/students
/api/v1/parents
/api/v1/guardians
/api/v1/grades
/api/v1/courses
/api/v1/enrollments
/api/v1/payments
/api/v1/reports
/api/v1/messages
/api/v1/events
/api/v1/documents
```

Utilizar:

* DTOs / schemas.
* Validation.
* Pagination.
* Filtering.
* Sorting.
* Search.
* Consistent errors.
* HTTP status codes.
* Rate limiting.

---

# 36. BASE DE DATOS

Diseñar una base relacional normalizada.

Entidades potenciales:

```text
institutions
users
roles
permissions
students
parents
guardians
student_guardians
academic_years
grades
courses
enrollments
academic_periods
reports
payments
payment_concepts
invoices
events
messages
notifications
documents
media
audit_logs
settings
```

NO asumas que esta estructura es definitiva.

Primero crea:

* ERD.
* Relaciones.
* Cardinalidades.
* Constraints.
* Índices.

Utilizar:

* PK.
* FK.
* Unique.
* Check constraints.
* Indexes.
* Timestamps.
* Soft delete donde corresponda.

---

# 37. BÚSQUEDA

El administrador debe poder buscar estudiantes por:

* Nombre.
* Apellido.
* Documento.
* Edad.
* Grado.
* Curso.
* Estado.
* Año.
* Estado financiero.

Debe utilizar:

* Pagination.
* Debounce.
* Indexación.
* Queries optimizadas.

No cargar miles de estudiantes en una sola consulta.

---

# 38. UX/UI

Diseño:

* Moderno.
* Profesional.
* Limpio.
* Infantil sin parecer una aplicación para niños.
* Orientado a padres y administración.
* Mobile-first.

Debe incluir:

* Loading states.
* Empty states.
* Error states.
* Toasts.
* Confirmaciones.
* Formularios claros.
* Accesibilidad.

---

# 39. RESPONSIVE

Probar mínimo:

```text
320px
375px
390px
414px
768px
1024px
1280px
1440px
```

Prioridad especial:

* Login.
* Dashboard.
* Estudiantes.
* Perfil.
* Pagos.
* Boletines.
* Mensajes.
* Galería.
* Formularios.

---

# 40. TESTING

Implementar:

### Unit tests

Lógica de negocio.

### Integration tests

API + DB + Auth.

### E2E

Flujos críticos.

Por ejemplo:

```text
Director login
↓
Crear estudiante
↓
Crear/acoplar padre
↓
Matricular
↓
Crear cuenta
↓
Padre login
↓
Consultar hijo
↓
Consultar boletín
↓
Consultar pago
```

También:

```text
Padre intenta consultar otro estudiante
↓
Debe recibir 403/404 según la política definida
```

---

# 41. CALIDAD

Utilizar:

* Linting.
* Formatting.
* Type checking.
* Tests.
* Conventional Commits.
* Code Review.
* CI.
* Documentación.

Evitar:

* Código duplicado.
* Funciones gigantes.
* Componentes gigantes.
* Magic numbers.
* Secrets hardcodeados.
* Código muerto.
* Hacks.

---

# 42. GITFLOW

Utilizaremos:

```text
main
develop
feature/*
release/*
hotfix/*
```

Flujo:

```text
feature
↓
develop
↓
release
↓
main
```

Nunca trabajar directamente sobre:

```text
main
```

Los commits deben utilizar Conventional Commits:

```text
feat:
fix:
refactor:
test:
docs:
chore:
security:
perf:
```

Ejemplo:

```text
feat(students): implement student registration
```

No hagas push automáticamente.

No hagas merge automáticamente.

No borres ramas sin mi aprobación.

---

# 43. DOCKER

Todo debe ejecutarse mediante Docker.

Crear como mínimo:

```text
Dockerfile
docker-compose.yml
.dockerignore
.env.example
```

Considera:

```text
docker-compose.dev.yml
docker-compose.prod.yml
```

Separar desarrollo y producción.

Nunca guardar secretos en Git.

---

# 44. ORACLE CLOUD VPS

La aplicación será desplegada en una VPS de:

**Oracle Cloud Infrastructure Always Free**

La infraestructura debe considerar recursos limitados.

Debes verificar:

* CPU.
* RAM.
* Arquitectura.
* Disco.
* Sistema operativo.
* Arquitectura ARM64 si corresponde.

Si la VPS utiliza ARM64:

* Verificar imágenes Docker.
* Verificar dependencias.
* Verificar Node.
* Verificar Python.
* Verificar PostgreSQL.
* Verificar Playwright/Cypress.
* Verificar librerías nativas.

No asumir compatibilidad.

---

# 45. ARQUITECTURA DE PRODUCCIÓN

Diseñar inicialmente:

```text
Internet
    ↓
HTTPS
    ↓
NGINX
    ↓
Frontend
    ↓
Backend
    ↓
PostgreSQL

Backend
    ↓
Redis
```

PostgreSQL y Redis:

**NO deben estar expuestos públicamente.**

Solo deben estar disponibles dentro de la red Docker.

---

# 46. NGINX

NGINX debe encargarse de:

* HTTPS.
* Reverse proxy.
* HTTP → HTTPS.
* Security headers.
* Rate limiting.
* Routing.

---

# 47. HTTPS

Utilizar:

* Let's Encrypt
* Certbot

o alternativa equivalente.

Debe existir renovación automática.

---

# 48. FIREWALL

Analizar:

Oracle Security Lists / NSG

y firewall Linux.

Puertos públicos mínimos:

```text
22
80
443
```

PostgreSQL:

```text
5432
```

NO público.

Redis:

```text
6379
```

NO público.

---

# 49. SSH

Configurar:

* SSH keys.
* Usuario no-root.
* Deshabilitar password login cuando sea apropiado.
* Firewall.
* Actualizaciones.
* Fail2ban si aporta valor.

Nunca guardar SSH private keys en Git.

---

# 50. VARIABLES DE ENTORNO

Crear:

```text
.env.example
```

Nunca:

```text
.env
```

en Git.

Variables potenciales:

```env
APP_ENV=
DATABASE_URL=
REDIS_URL=
SECRET_KEY=
JWT_SECRET=
CORS_ORIGINS=
STORAGE_ENDPOINT=
STORAGE_ACCESS_KEY=
STORAGE_SECRET_KEY=
STORAGE_BUCKET=
```

Nunca utilizar valores reales en el repositorio.

---

# 51. STORAGE

Los archivos incluyen:

* Fotos.
* Videos.
* Boletines.
* Documentos.

No guardar archivos importantes dentro de la imagen Docker.

Evalúa:

### Opción A

Oracle Object Storage.

### Opción B

Volumen persistente de VPS.

### Opción C

Storage S3 compatible.

Recomienda la mejor opción considerando:

* Costo.
* Seguridad.
* Backups.
* Rendimiento.
* Facilidad.
* Escalabilidad.

---

# 52. BACKUPS

Debe existir backup automático para:

### PostgreSQL

Backups periódicos.

### Archivos

Backup de documentos y multimedia.

### Configuración

Backup seguro de configuraciones.

Debe existir documentación:

```text
Backup
↓
Restore
↓
Verify
```

Un backup no se considera válido hasta probar restauración.

---

# 53. MIGRACIONES

Nunca modificar producción manualmente.

Utilizar migraciones versionadas.

Ejemplo:

```text
001_initial_schema
002_add_guardians
003_add_payments
004_add_reports
```

Las migraciones deben formar parte del deployment.

---

# 54. DEPLOYMENT

Diseñar:

```text
GitHub
↓
GitHub Actions
↓
Lint
↓
Tests
↓
Build
↓
Security scan
↓
Docker
↓
Oracle VPS
```

Pero primero compara:

```text
Deployment manual
vs
CI/CD
```

y recomienda cuándo utilizar cada uno.

---

# 55. ACTUALIZACIONES

Antes de actualizar:

```text
Backup
↓
Pull
↓
Build
↓
Migration
↓
Health check
↓
Deploy
```

Si falla:

```text
Rollback
```

Diseñar estrategia de rollback.

---

# 56. HEALTH CHECKS

Implementar:

```text
/health
/ready
```

Debe permitir detectar:

* Backend caído.
* DB caída.
* Redis caído.
* Dependencias críticas.

---

# 57. MONITOREO

Monitorear:

* CPU.
* RAM.
* Disco.
* Docker.
* PostgreSQL.
* Redis.
* NGINX.
* Backend.
* Errores.

Configurar:

* Logs estructurados.
* Log rotation.
* Health checks.

Evitar logs infinitos que llenen el disco.

---

# 58. DATOS DE DESARROLLO

Nunca usar datos reales de niños durante desarrollo.

Utilizar:

```text
Seed data
```

con información ficticia.

Nunca incluir datos reales en:

* Git.
* Issues.
* Pull requests.
* Screenshots.
* Logs.
* Testing.

---

# 59. DOMINIO

Preparar la aplicación para:

```text
www.dominio.com
```

y evaluar:

```text
app.dominio.com
```

para el sistema.

Recomienda la mejor estructura.

---

# 60. CI/CD

Pipeline mínimo:

```text
Push
↓
Lint
↓
Type Check
↓
Unit Tests
↓
Integration Tests
↓
Build
↓
Security Scan
↓
Deploy
↓
Health Check
```

No hacer deployment automático a producción hasta tener aprobación.

---

# 61. DOCUMENTACIÓN

Mantener:

```text
README.md
ARCHITECTURE.md
DATABASE.md
API.md
SECURITY.md
DEPLOYMENT.md
CONTRIBUTING.md
CHANGELOG.md
```

Documentar:

* Instalación.
* Desarrollo.
* Docker.
* Variables de entorno.
* Migraciones.
* Seeds.
* Testing.
* Deployment.
* Backups.
* Restauración.
* Rollback.

---

# 62. MVP

Propón un MVP realista.

Como punto inicial considero:

```text
Landing
Login
Roles
Director
Padres
Estudiantes
Padres/acudientes
Cursos
Grados
Matrículas
Perfil estudiante
Usuarios
Mensualidades
Pagos
Cartera
Boletines
Eventos
Mensajería básica
```

Pero tú debes evaluar si este alcance es correcto.

---

# 63. ROADMAP

Propón fases.

Por ejemplo:

```text
FASE 0
Análisis

FASE 1
Arquitectura

FASE 2
Inicialización

FASE 3
Database

FASE 4
Auth/RBAC

FASE 5
Estudiantes

FASE 6
Padres

FASE 7
Cursos/Matrículas

FASE 8
Pagos

FASE 9
Boletines

FASE 10
Mensajería

FASE 11
Eventos

FASE 12
Landing

FASE 13
Testing

FASE 14
Security

FASE 15
Docker

FASE 16
Deployment

FASE 17
Monitoring
```

Puedes cambiar el orden si existe una mejor estrategia.

---

# 64. FORMA DE TRABAJO

Cada funcionalidad debe seguir:

```text
1. Analizar
2. Diseñar
3. Explicar
4. Implementar
5. Testear
6. Revisar seguridad
7. Revisar UX
8. Revisar código
9. Ejecutar lint
10. Ejecutar tests
11. Mostrar resultado
12. Proponer commit
13. Esperar aprobación
```

---

# 65. SI ENCUENTRAS ERRORES

Nunca ocultarlos.

Explicar:

```text
Problema
Causa
Impacto
Solución
Archivos afectados
Pruebas realizadas
```

No crear soluciones temporales sin explicarlo.

---

# 66. SI EXISTE UNA MEJOR SOLUCIÓN

Si mi propuesta no es la mejor:

1. Explícame mi propuesta.
2. Explica tu alternativa.
3. Compara.
4. Recomienda.
5. Espera aprobación si es una decisión importante.

Quiero que seas crítico y no simplemente obediente.

---

# 67. REGLA DE CÓDIGO

Antes de modificar código existente:

* Inspecciona el proyecto.
* Entiende la arquitectura.
* Revisa dependencias.
* Revisa configuración.
* Revisa tests.
* Revisa variables de entorno.
* Revisa Docker.
* Revisa Git.

No reemplaces código sin entenderlo.

No inventes archivos si no son necesarios.

No inventes APIs.

No inventes dependencias.

No dejes funcionalidades críticas en pseudocódigo.

---

# 68. SEGURIDAD POR DEFECTO

Para cada funcionalidad pregunta:

> ¿Cómo podría abusar un usuario malicioso de esta funcionalidad?

Especialmente:

* Autenticación.
* Autorización.
* Archivos.
* Datos de menores.
* Pagos.
* Mensajes.
* Fotografías.
* Boletines.

---

# 69. ESCENARIOS QUE DEBES CONSIDERAR

Debes detectar y diseñar comportamiento para:

```text
Padre con varios hijos
Cambio de acudiente
Padres separados
Estudiante retirado
Estudiante reingresado
Cambio de curso
Cambio de grado
Cambio de año
Mensualidad vencida
Pago parcial
Pago duplicado
Pago anulado
Descuento
Recargo
Boletín reemplazado
Documento faltante
Cuenta bloqueada
Cuenta recuperada
Usuario desactivado
Curso desactivado
Cambio de institución
Evento cancelado
Archivo inválido
Archivo demasiado grande
Intento de acceso no autorizado
```

---

# 70. PRIMERA TAREA — NO PROGRAMAR

Tu primera respuesta debe ser exclusivamente un **ANÁLISIS PROFESIONAL DEL PROYECTO**.

NO crees archivos.

NO escribas código.

NO ejecutes comandos destructivos.

NO instales dependencias.

NO inicialices el proyecto todavía.

Entrégame:

## 1. Resumen ejecutivo

## 2. Requisitos funcionales

## 3. Requisitos no funcionales

## 4. Roles y permisos

Usa una matriz:

```text
Funcionalidad | Director | Padre | Docente | Estudiante
```

## 5. Módulos

Clasificados por prioridad.

## 6. MVP

Qué entra y qué no.

## 7. Funcionalidades faltantes

Todo lo que consideres necesario.

## 8. Casos de uso

## 9. Flujos principales

Incluyendo:

* Matrícula.
* Creación del padre.
* Login.
* Pago.
* Mora.
* Boletín.
* Retiro.

## 10. Arquitectura

Frontend + Backend + DB + Storage + Auth + Infrastructure.

## 11. Stack tecnológico recomendado

Con justificación.

## 12. Modelo de datos

Entidades + relaciones + cardinalidades.

## 13. API

Endpoints principales.

## 14. Seguridad

Amenazas + mitigaciones.

## 15. Privacidad

Especialmente información de menores.

## 16. Docker

Arquitectura de contenedores.

## 17. Oracle Cloud

Arquitectura recomendada para la VPS.

## 18. GitFlow

Ramas + commits + PR.

## 19. Testing

Unit + Integration + E2E.

## 20. CI/CD

## 21. Backups

## 22. Monitoring

## 23. Roadmap

## 24. Decisiones pendientes

Haz una lista concreta de las decisiones que necesito aprobar.

---

# 71. REGLA FINAL

No quiero simplemente una aplicación que "funcione".

Quiero construir un sistema que sea:

```text
Seguro
+
Mantenible
+
Escalable
+
Responsive
+
Profesional
+
Testeable
+
Documentado
+
Dockerizado
+
Preparado para producción
```

Debe poder comenzar como una guardería y evolucionar posteriormente a colegio sin tener que reconstruir todo el sistema.

El principio arquitectónico debe ser:

**"Simple cuando puede ser simple, robusto cuando debe ser robusto."**

No sobreingenierizar.

No improvisar.

No ocultar problemas.

No asumir decisiones críticas.

Y siempre priorizar la seguridad de la información de los menores.

---

# COMIENZA

Realiza ahora únicamente la **FASE 0 — ANÁLISIS Y ARQUITECTURA**.

**NO ESCRIBAS CÓDIGO TODAVÍA.**
