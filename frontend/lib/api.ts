export type InstitutionBranding = {
  name: string;
  slug: string;
  logo_url: string | null;
  primary_color: string | null;
  accent_color: string | null;
  font_family: string | null;
};

export type InstitutionBrandingUpdate = {
  logo_url?: string | null;
  primary_color?: string | null;
  accent_color?: string | null;
  font_family?: string | null;
};

export type CurrentUser = {
  id: number;
  email: string;
  role: string;
  must_change_password: boolean;
  // `null` solo para un Super Admin de plataforma (Fase 33, rol
  // SUPERADMIN) — nunca para una cuenta de institución.
  institution: InstitutionBranding | null;
};

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

/**
 * Todas las llamadas usan rutas relativas ("/api/v1/...") a propósito: en
 * producción y en Docker Compose, NGINX enruta / (frontend) y /api/ (backend)
 * bajo el mismo origen (ver infra/nginx/nginx.conf), así la cookie de sesión
 * httpOnly siempre viaja same-origin — nunca hay que configurar CORS.
 */
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const isFormData = init?.body instanceof FormData;
  const response = await fetch(path, {
    ...init,
    credentials: "include",
    headers: isFormData
      ? init?.headers
      : {
          "Content-Type": "application/json",
          ...init?.headers,
        },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    // FastAPI serializa HTTPException como {"detail": "..."} por defecto; en
    // errores de validación (422) "detail" es una LISTA de objetos, no un
    // string — hay que distinguir los dos casos explícitamente.
    let message = "Ocurrió un error inesperado.";
    if (body && typeof body === "object" && "detail" in body) {
      const detail = (body as { detail: unknown }).detail;
      if (typeof detail === "string") {
        message = detail;
      } else if (Array.isArray(detail)) {
        message = detail
          .map((e) => (e && typeof e === "object" && "msg" in e ? String(e.msg) : String(e)))
          .join(" — ");
      }
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

function qs(params: Record<string, string | number | boolean | undefined | null>): string {
  const entries = Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "");
  if (entries.length === 0) return "";
  return "?" + entries.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`).join("&");
}

// ---------------------------------------------------------------------------
// Auth
// ---------------------------------------------------------------------------

export function login(email: string, password: string, rememberMe: boolean) {
  return request<CurrentUser>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password, remember_me: rememberMe }),
  });
}

export function logout() {
  return request<{ message: string }>("/api/v1/auth/logout", { method: "POST" });
}

export function fetchCurrentUser() {
  return request<CurrentUser>("/api/v1/auth/me");
}

/**
 * A dónde redirigir tras un login exitoso, según el rol — ver sección 4 del
 * requerimiento (RBAC): Director administra, Padre solo consulta a sus hijos.
 */
export function landingPathForRole(role: string): string {
  if (role === "SUPERADMIN") return "/plataforma";
  if (role === "DIRECTOR") return "/admin";
  if (role === "DOCENTE") return "/docente";
  if (role === "ESTUDIANTE") return "/estudiante";
  return "/portal";
}

// ---------------------------------------------------------------------------
// Plataforma (Fase 33 — Super Admin, gestiona instituciones)
// ---------------------------------------------------------------------------

export type PlatformInstitution = {
  id: number;
  name: string;
  slug: string;
  type: "GUARDERIA" | "COLEGIO";
  status: "ACTIVA" | "SUSPENDIDA";
  created_at: string;
  director_emails: string[];
};

export function listPlatformInstitutions() {
  return request<PlatformInstitution[]>("/api/v1/platform/institutions");
}

export function updateInstitutionStatus(id: number, status: "ACTIVA" | "SUSPENDIDA") {
  return request<PlatformInstitution>(`/api/v1/platform/institutions/${id}/status`, {
    method: "POST",
    body: JSON.stringify({ status }),
  });
}

export function updatePlatformInstitution(
  id: number,
  payload: { name: string; type: "GUARDERIA" | "COLEGIO" },
) {
  return request<PlatformInstitution>(`/api/v1/platform/institutions/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export type PlatformAuditLogPublic = {
  id: number;
  institution_id: number | null;
  institution_name: string | null;
  user_id: number | null;
  user_email: string | null;
  action: string;
  resource_type: string;
  resource_id: number | null;
  ip_address: string | null;
  result: "EXITO" | "FALLO";
  extra: Record<string, unknown> | null;
  created_at: string;
};

export function listPlatformAuditLogs(
  params: { action?: string; resource_type?: string; page?: number; page_size?: number } = {},
) {
  return request<{ items: PlatformAuditLogPublic[]; meta: PageMeta }>(
    `/api/v1/platform/audit-logs${qs(params)}`,
  );
}

/**
 * Tres endpoints distintos (acudiente / personal / estudiante) firman el
 * token con un salt distinto — no hay forma de saber cuál es solo mirando
 * el token. En el correo/log de desarrollo llega un token pelado, sin
 * distinguir cuál es (ver app.services.guardians/app.services.users/
 * app.services.students) — la página de activación intenta acudiente
 * primero, después personal, y por último estudiante (Fase 38).
 */
export async function activateAccount(token: string, password: string): Promise<void> {
  try {
    await request<{ message: string }>("/api/v1/auth/activate-account", {
      method: "POST",
      body: JSON.stringify({ token, password }),
    });
    return;
  } catch (err) {
    if (!(err instanceof ApiError) || err.status !== 400) throw err;
  }
  try {
    await request<CurrentUser>("/api/v1/auth/activate-staff-account", {
      method: "POST",
      body: JSON.stringify({ token, password }),
    });
    return;
  } catch (err) {
    if (!(err instanceof ApiError) || err.status !== 400) throw err;
  }
  await request<{ message: string }>("/api/v1/auth/activate-student-account", {
    method: "POST",
    body: JSON.stringify({ token, password }),
  });
}

export function signupInstitution(payload: {
  institution_name: string;
  slug: string;
  institution_type: "GUARDERIA" | "COLEGIO";
  director_email: string;
}) {
  return request<{ message: string }>("/api/v1/institutions/signup", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getInstitutionBranding(slug: string) {
  return request<InstitutionBranding>(`/api/v1/institutions/by-slug/${slug}`);
}

export function updateInstitutionBranding(payload: InstitutionBrandingUpdate) {
  return request<InstitutionBranding>("/api/v1/institutions/me", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function uploadInstitutionLogo(file: File) {
  const formData = new FormData();
  formData.set("file", file);
  return request<InstitutionBranding>("/api/v1/institutions/me/logo", {
    method: "POST",
    body: formData,
  });
}

export function forgotPassword(email: string) {
  return request<{ message: string }>("/api/v1/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function resetPassword(token: string, newPassword: string) {
  return request<{ message: string }>("/api/v1/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({ token, new_password: newPassword }),
  });
}

export function changePassword(currentPassword: string, newPassword: string) {
  return request<{ message: string }>("/api/v1/auth/change-password", {
    method: "POST",
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });
}

// ---------------------------------------------------------------------------
// Estudiantes
// ---------------------------------------------------------------------------

export type StudentStatus = "PREINSCRITO" | "MATRICULADO" | "ACTIVO" | "SUSPENDIDO" | "RETIRADO" | "GRADUADO";

export type StudentListItem = {
  id: number;
  first_name: string;
  last_name: string;
  doc_number: string | null;
  age: number;
  status: StudentStatus;
};

export type StudentPublic = StudentListItem & {
  // Correo de la cuenta propia del estudiante (Fase 38) — nunca el de un
  // acudiente ni el de contacto de emergencia.
  email: string | null;
  has_account: boolean;
  doc_type: string | null;
  birth_date: string;
  sex: string;
  address: string | null;
  city: string | null;
  medical_info: string | null;
  allergies: string | null;
  eps: string | null;
  emergency_contact_name: string | null;
  emergency_contact_phone: string | null;
};

export type PageMeta = { page: number; page_size: number; total: number; pages: number };

export type StudentCreate = {
  first_name: string;
  last_name: string;
  email?: string | null;
  doc_type?: string | null;
  doc_number?: string | null;
  birth_date: string;
  sex: string;
  address?: string | null;
  city?: string | null;
  medical_info?: string | null;
  allergies?: string | null;
  eps?: string | null;
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
};

export type StudentUpdate = Partial<Omit<StudentCreate, "birth_date" | "sex">>;

export function listStudents(params: {
  q?: string;
  status?: StudentStatus;
  min_age?: number;
  max_age?: number;
  page?: number;
  page_size?: number;
}) {
  return request<{ items: StudentListItem[]; meta: PageMeta }>(
    `/api/v1/students${qs(params)}`,
  );
}

export function getStudent(id: number) {
  return request<StudentPublic>(`/api/v1/students/${id}`);
}

export function createStudentAccount(id: number) {
  return request<{ message: string }>(`/api/v1/students/${id}/create-account`, {
    method: "POST",
  });
}

export function createStudent(payload: StudentCreate) {
  return request<StudentPublic>("/api/v1/students", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateStudent(id: number, payload: StudentUpdate) {
  return request<StudentPublic>(`/api/v1/students/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function changeStudentStatus(id: number, status: StudentStatus) {
  return request<StudentPublic>(`/api/v1/students/${id}/status`, {
    method: "POST",
    body: JSON.stringify({ status }),
  });
}

export function deleteStudent(id: number) {
  return request<void>(`/api/v1/students/${id}`, { method: "DELETE" });
}

export function listStudentGuardians(studentId: number) {
  return request<StudentGuardianPublic[]>(`/api/v1/students/${studentId}/guardians`);
}

export function linkGuardianToStudent(
  studentId: number,
  payload: {
    guardian_id: number;
    relationship_type: GuardianRelationshipType;
    is_primary_contact?: boolean;
    financial_responsible?: boolean;
    can_pickup?: boolean;
  },
) {
  return request<StudentGuardianPublic>(`/api/v1/students/${studentId}/guardians`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function unlinkGuardianFromStudent(studentId: number, guardianId: number) {
  return request<void>(`/api/v1/students/${studentId}/guardians/${guardianId}`, {
    method: "DELETE",
  });
}

export function listStudentEnrollments(studentId: number) {
  return request<EnrollmentPublic[]>(`/api/v1/students/${studentId}/enrollments`);
}

export function listStudentCharges(studentId: number) {
  return request<TuitionChargePublic[]>(`/api/v1/students/${studentId}/charges`);
}

export function listStudentReports(studentId: number) {
  return request<ReportPublic[]>(`/api/v1/students/${studentId}/reports`);
}

// ---------------------------------------------------------------------------
// Acudientes
// ---------------------------------------------------------------------------

export type GuardianRelationshipType = "PADRE" | "MADRE" | "ACUDIENTE" | "OTRO";

export type GuardianPublic = {
  id: number;
  first_name: string;
  last_name: string;
  doc_type: string;
  doc_number: string;
  phone: string | null;
  email: string | null;
  address: string | null;
  has_account: boolean;
};

export type StudentGuardianPublic = {
  guardian: GuardianPublic;
  relationship_type: GuardianRelationshipType;
  is_primary_contact: boolean;
  financial_responsible: boolean;
  can_pickup: boolean;
};

export type GuardianCreate = {
  first_name: string;
  last_name: string;
  doc_type: string;
  doc_number: string;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
};

export function listGuardians(params: { q?: string; page?: number; page_size?: number } = {}) {
  return request<{ items: GuardianPublic[]; meta: PageMeta }>(`/api/v1/guardians${qs(params)}`);
}

export function getGuardian(id: number) {
  return request<GuardianPublic>(`/api/v1/guardians/${id}`);
}

export function createGuardian(payload: GuardianCreate) {
  return request<GuardianPublic>("/api/v1/guardians", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateGuardian(id: number, payload: Partial<GuardianCreate>) {
  return request<GuardianPublic>(`/api/v1/guardians/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function createGuardianAccount(id: number) {
  return request<{ message: string }>(`/api/v1/guardians/${id}/create-account`, {
    method: "POST",
  });
}

export function getMyGuardianProfile() {
  return request<GuardianPublic>("/api/v1/guardians/me");
}

// ---------------------------------------------------------------------------
// Académico: años, periodos, grados, cursos, tipos de documento
// ---------------------------------------------------------------------------

export type AcademicYearPublic = {
  id: number;
  year: number;
  start_date: string;
  end_date: string;
  is_current: boolean;
};

export type AcademicPeriodPublic = {
  id: number;
  name: string;
  order: number;
  start_date: string;
  end_date: string;
};

export type GradePublic = { id: number; name: string; order: number; active: boolean };

export type CoursePublic = {
  id: number;
  grade_id: number;
  academic_year_id: number;
  name: string;
  capacity: number | null;
  active: boolean;
};

export type DocumentRequirement = "OBLIGATORIO" | "OPCIONAL";

export type DocumentTypePublic = {
  id: number;
  name: string;
  requirement: DocumentRequirement;
  active: boolean;
};

export function listAcademicYears() {
  return request<AcademicYearPublic[]>("/api/v1/academic-years");
}

export function createAcademicYear(payload: {
  year: number;
  start_date: string;
  end_date: string;
  is_current?: boolean;
}) {
  return request<AcademicYearPublic>("/api/v1/academic-years", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function setCurrentAcademicYear(id: number) {
  return request<AcademicYearPublic>(`/api/v1/academic-years/${id}/set-current`, {
    method: "POST",
  });
}

export function listAcademicPeriods(yearId: number) {
  return request<AcademicPeriodPublic[]>(`/api/v1/academic-years/${yearId}/periods`);
}

export function createAcademicPeriod(
  yearId: number,
  payload: { name: string; order: number; start_date: string; end_date: string },
) {
  return request<AcademicPeriodPublic>(`/api/v1/academic-years/${yearId}/periods`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listGrades() {
  return request<GradePublic[]>("/api/v1/grades");
}

export function createGrade(payload: { name: string; order: number }) {
  return request<GradePublic>("/api/v1/grades", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateGrade(id: number, payload: { name?: string; order?: number; active?: boolean }) {
  return request<GradePublic>(`/api/v1/grades/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function listCourses(params: { academic_year_id?: number; grade_id?: number } = {}) {
  return request<CoursePublic[]>(`/api/v1/courses${qs(params)}`);
}

export function createCourse(payload: {
  grade_id: number;
  academic_year_id: number;
  name: string;
  capacity?: number | null;
}) {
  return request<CoursePublic>("/api/v1/courses", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateCourse(
  id: number,
  payload: { name?: string; capacity?: number | null; active?: boolean },
) {
  return request<CoursePublic>(`/api/v1/courses/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function listDocumentTypes() {
  return request<DocumentTypePublic[]>("/api/v1/document-types");
}

export function createDocumentType(payload: { name: string; requirement?: DocumentRequirement }) {
  return request<DocumentTypePublic>("/api/v1/document-types", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateDocumentType(
  id: number,
  payload: { name?: string; requirement?: DocumentRequirement; active?: boolean },
) {
  return request<DocumentTypePublic>(`/api/v1/document-types/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

// ---------------------------------------------------------------------------
// Matrículas
// ---------------------------------------------------------------------------

export type EnrollmentStatus = "PRE_MATRICULA" | "PENDIENTE" | "MATRICULADO" | "CANCELADO" | "RETIRADO";

export type EnrollmentPublic = {
  id: number;
  student_id: number;
  academic_year_id: number;
  course_id: number;
  status: EnrollmentStatus;
  enrolled_at: string | null;
  withdrawn_at: string | null;
  withdrawal_reason: string | null;
};

export type EnrollmentDocumentStatus = "PENDIENTE" | "SUBIDO" | "APROBADO" | "RECHAZADO";

export type EnrollmentDocumentPublic = {
  document_type: DocumentTypePublic;
  status: EnrollmentDocumentStatus;
  uploaded_at: string | null;
};

export function listEnrollments(params: {
  academic_year_id?: number;
  course_id?: number;
  status?: EnrollmentStatus;
  page?: number;
  page_size?: number;
}) {
  return request<{ items: EnrollmentPublic[]; meta: PageMeta }>(
    `/api/v1/enrollments${qs(params)}`,
  );
}

export function getEnrollment(id: number) {
  return request<EnrollmentPublic>(`/api/v1/enrollments/${id}`);
}

export function createEnrollment(payload: {
  student_id: number;
  academic_year_id: number;
  course_id: number;
  enrolled_by_guardian_id?: number | null;
}) {
  return request<EnrollmentPublic>("/api/v1/enrollments", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function changeEnrollmentStatus(id: number, status: EnrollmentStatus) {
  return request<EnrollmentPublic>(`/api/v1/enrollments/${id}/status`, {
    method: "POST",
    body: JSON.stringify({ status }),
  });
}

export function listEnrollmentDocuments(id: number) {
  return request<EnrollmentDocumentPublic[]>(`/api/v1/enrollments/${id}/documents`);
}

export function updateEnrollmentDocumentStatus(
  enrollmentId: number,
  documentTypeId: number,
  status: EnrollmentDocumentStatus,
) {
  return request<EnrollmentDocumentPublic>(
    `/api/v1/enrollments/${enrollmentId}/documents/${documentTypeId}/status`,
    { method: "POST", body: JSON.stringify({ status }) },
  );
}

// ---------------------------------------------------------------------------
// Mensualidades / Pagos / Cartera
// ---------------------------------------------------------------------------

export type PaymentConceptType = "MATRICULA" | "MENSUALIDAD" | "OTRO";
export type TuitionChargeStatus = "PENDIENTE" | "PAGADA" | "VENCIDA" | "PARCIAL" | "ANULADA";
export type PaymentStatus = "ACTIVO" | "ANULADO";
export type AdjustmentType = "DESCUENTO" | "RECARGO";

export type PaymentConceptPublic = {
  id: number;
  name: string;
  concept_type: PaymentConceptType;
  active: boolean;
};

export type PaymentPublic = {
  id: number;
  amount: string;
  method: string;
  paid_at: string;
  receipt_number: string;
  status: PaymentStatus;
  void_reason: string | null;
};

export type AdjustmentPublic = {
  id: number;
  adjustment_type: AdjustmentType;
  amount: string | null;
  percentage: string | null;
  reason: string;
};

export type TuitionChargePublic = {
  id: number;
  student_id: number;
  concept_id: number;
  period_label: string;
  amount: string;
  due_date: string;
  status: TuitionChargeStatus;
  balance: string;
  paid: string;
  payments: PaymentPublic[];
  adjustments: AdjustmentPublic[];
};

export function listPaymentConcepts() {
  return request<PaymentConceptPublic[]>("/api/v1/payment-concepts");
}

export function createPaymentConcept(payload: { name: string; concept_type: PaymentConceptType }) {
  return request<PaymentConceptPublic>("/api/v1/payment-concepts", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listCharges(params: { status?: TuitionChargeStatus; page?: number; page_size?: number }) {
  return request<{ items: TuitionChargePublic[]; meta: PageMeta }>(`/api/v1/charges${qs(params)}`);
}

export function getCharge(id: number) {
  return request<TuitionChargePublic>(`/api/v1/charges/${id}`);
}

export function createCharge(payload: {
  student_id: number;
  enrollment_id: number;
  concept_id: number;
  period_label: string;
  amount: string;
  generated_at: string;
  due_date: string;
}) {
  return request<TuitionChargePublic>("/api/v1/charges", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function registerPayment(chargeId: number, payload: { amount: string; method: string }) {
  return request<TuitionChargePublic>(`/api/v1/charges/${chargeId}/payments`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function voidPayment(chargeId: number, paymentId: number, reason: string) {
  return request<TuitionChargePublic>(`/api/v1/charges/${chargeId}/payments/${paymentId}/void`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export function addAdjustment(
  chargeId: number,
  payload: { adjustment_type: AdjustmentType; amount?: string | null; percentage?: string | null; reason: string },
) {
  return request<TuitionChargePublic>(`/api/v1/charges/${chargeId}/adjustments`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function cancelCharge(chargeId: number, reason: string) {
  return request<TuitionChargePublic>(`/api/v1/charges/${chargeId}/cancel`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export function refreshOverdueCharges() {
  return request<{ updated: number }>("/api/v1/charges/refresh-overdue", { method: "POST" });
}

// ---------------------------------------------------------------------------
// Boletines
// ---------------------------------------------------------------------------

export type ReportPublic = {
  id: number;
  student_id: number;
  academic_year_id: number;
  academic_period_id: number;
  version: number;
  uploaded_by_user_id: number;
  uploaded_at: string;
};

export function uploadReport(payload: {
  student_id: number;
  academic_year_id: number;
  academic_period_id: number;
  file: File;
}) {
  const formData = new FormData();
  formData.set("student_id", String(payload.student_id));
  formData.set("academic_year_id", String(payload.academic_year_id));
  formData.set("academic_period_id", String(payload.academic_period_id));
  formData.set("file", payload.file);
  return request<ReportPublic>("/api/v1/reports", { method: "POST", body: formData });
}

export function getReportDownloadUrl(id: number) {
  return request<{ url: string; expires_in: number }>(`/api/v1/reports/${id}/download-url`);
}

// ---------------------------------------------------------------------------
// Certificados (Fase 22)
// ---------------------------------------------------------------------------

export type CertificatePeriod = {
  academic_year_id: number;
  year: number;
  grade_name: string;
  start_date: string;
  end_date: string;
  status: "MATRICULADO" | "RETIRADO";
};

export function listStudentCertificates(studentId: number) {
  return request<CertificatePeriod[]>(`/api/v1/students/${studentId}/certificates`);
}

export function getCertificateDownloadUrl(studentId: number, academicYearId: number) {
  return request<{ url: string; expires_in: number }>(
    `/api/v1/students/${studentId}/certificates/${academicYearId}/download-url`,
  );
}

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------

export type DashboardSummary = {
  academic_year: number | null;
  students_by_status: Record<StudentStatus, number>;
  total_active_students: number;
  enrollments_by_status: Record<EnrollmentStatus, number>;
  cartera: {
    total_balance: string;
    total_overdue: string;
    overdue_count: number;
    open_charges_count: number;
  };
  payments_this_month: { total: string; count: number };
};

export function getDashboardSummary() {
  return request<DashboardSummary>("/api/v1/dashboard/summary");
}

// ---------------------------------------------------------------------------
// Eventos
// ---------------------------------------------------------------------------

export type EventVisibility = "PUBLICO" | "SOLO_PADRES" | "CURSOS_ESPECIFICOS";
export type EventStatus = "PROGRAMADO" | "CANCELADO" | "FINALIZADO";

export type EventPublic = {
  id: number;
  title: string;
  description: string | null;
  event_date: string;
  start_time: string | null;
  end_time: string | null;
  location: string | null;
  visibility: EventVisibility;
  status: EventStatus;
  course_ids: number[];
};

export function listEvents(
  params: { status?: EventStatus; page?: number; page_size?: number } = {},
) {
  return request<{ items: EventPublic[]; meta: PageMeta }>(`/api/v1/events${qs(params)}`);
}

export function getEvent(id: number) {
  return request<EventPublic>(`/api/v1/events/${id}`);
}

export function createEvent(payload: {
  title: string;
  description?: string | null;
  event_date: string;
  start_time?: string | null;
  end_time?: string | null;
  location?: string | null;
  visibility: EventVisibility;
  course_ids?: number[];
}) {
  return request<EventPublic>("/api/v1/events", { method: "POST", body: JSON.stringify(payload) });
}

export function updateEvent(
  id: number,
  payload: Partial<{
    title: string;
    description: string | null;
    event_date: string;
    start_time: string | null;
    end_time: string | null;
    location: string | null;
  }>,
) {
  return request<EventPublic>(`/api/v1/events/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function changeEventStatus(id: number, status: EventStatus) {
  return request<EventPublic>(`/api/v1/events/${id}/status`, {
    method: "POST",
    body: JSON.stringify({ status }),
  });
}

// ---------------------------------------------------------------------------
// Mensajería
// ---------------------------------------------------------------------------

export type ConversationKind = "DIRECTOR_PADRE" | "DIRECTOR_DOCENTE" | "DOCENTE_PADRE" | "DOCENTE_ESTUDIANTE";

export type ConversationPublic = {
  id: number;
  kind: ConversationKind;
  participant_user_ids: number[];
  unread_count: number;
  counterpart_label: string;
};

export type MessagePublic = {
  id: number;
  sender_id: number;
  body: string | null;
  attachment_filename: string | null;
  sent_at: string;
};

export type MessagingContact = {
  user_id: number;
  email: string;
  student_name: string;
  subject_name: string;
};

export type MessagingContacts = {
  teachers: MessagingContact[];
  guardians: MessagingContact[];
  students: MessagingContact[];
};

export function listConversations(params: { page?: number; page_size?: number } = {}) {
  return request<{ items: ConversationPublic[]; meta: PageMeta }>(
    `/api/v1/conversations${qs(params)}`,
  );
}

/**
 * Con Dirección — cualquier Acudiente o Docente (Fase 41, antes solo el
 * Acudiente). El backend decide el `kind` según el rol de quien llama.
 */
export function startConversation() {
  return request<ConversationPublic>("/api/v1/conversations", { method: "POST" });
}

export function startConversationWithTeacher(teacherUserId: number) {
  return request<ConversationPublic>("/api/v1/conversations/with-teacher", {
    method: "POST",
    body: JSON.stringify({ teacher_user_id: teacherUserId }),
  });
}

export function startConversationWithGuardian(guardianUserId: number) {
  return request<ConversationPublic>("/api/v1/conversations/with-guardian", {
    method: "POST",
    body: JSON.stringify({ guardian_user_id: guardianUserId }),
  });
}

export function startConversationWithStudent(studentUserId: number) {
  return request<ConversationPublic>("/api/v1/conversations/with-student", {
    method: "POST",
    body: JSON.stringify({ student_user_id: studentUserId }),
  });
}

export function listMessagingContacts() {
  return request<MessagingContacts>("/api/v1/conversations/contacts");
}

export function getConversation(id: number) {
  return request<ConversationPublic>(`/api/v1/conversations/${id}`);
}

export function listMessages(conversationId: number, params: { page?: number; page_size?: number } = {}) {
  return request<{ items: MessagePublic[]; page: number; page_size: number; total: number; pages: number }>(
    `/api/v1/conversations/${conversationId}/messages${qs(params)}`,
  );
}

export function sendMessage(conversationId: number, payload: { body?: string; file?: File }) {
  const formData = new FormData();
  if (payload.body) formData.set("body", payload.body);
  if (payload.file) formData.set("file", payload.file);
  return request<MessagePublic>(`/api/v1/conversations/${conversationId}/messages`, {
    method: "POST",
    body: formData,
  });
}

export function getMessageAttachmentDownloadUrl(conversationId: number, messageId: number) {
  return request<{ url: string; expires_in: number }>(
    `/api/v1/conversations/${conversationId}/messages/${messageId}/attachment/download-url`,
  );
}

export function markConversationRead(conversationId: number) {
  return request<void>(`/api/v1/conversations/${conversationId}/read`, { method: "POST" });
}

// ---------------------------------------------------------------------------
// Galería
// ---------------------------------------------------------------------------

export type AlbumPrivacy = "PUBLICO" | "SOLO_PADRES" | "CURSOS_ESPECIFICOS";
export type MediaType = "FOTO" | "VIDEO";

export type AlbumPublic = { id: number; name: string; privacy: AlbumPrivacy; course_ids: number[] };
export type MediaPublic = { id: number; album_id: number; media_type: MediaType; uploaded_at: string };

export function listAlbums(params: { page?: number; page_size?: number } = {}) {
  return request<{ items: AlbumPublic[]; meta: PageMeta }>(`/api/v1/albums${qs(params)}`);
}

export function getAlbum(id: number) {
  return request<AlbumPublic>(`/api/v1/albums/${id}`);
}

export function createAlbum(payload: { name: string; privacy: AlbumPrivacy; course_ids?: number[] }) {
  return request<AlbumPublic>("/api/v1/albums", { method: "POST", body: JSON.stringify(payload) });
}

export function listAlbumMedia(albumId: number, params: { page?: number; page_size?: number } = {}) {
  return request<{ items: MediaPublic[]; meta: PageMeta }>(
    `/api/v1/albums/${albumId}/media${qs(params)}`,
  );
}

export function uploadAlbumMedia(albumId: number, file: File) {
  const formData = new FormData();
  formData.set("file", file);
  return request<MediaPublic>(`/api/v1/albums/${albumId}/media`, { method: "POST", body: formData });
}

export function getMediaDownloadUrl(albumId: number, mediaId: number) {
  return request<{ url: string; expires_in: number }>(
    `/api/v1/albums/${albumId}/media/${mediaId}/download-url`,
  );
}

// ---------------------------------------------------------------------------
// Usuarios / Roles (Fase 19)
// ---------------------------------------------------------------------------

export type UserStatus = "ACTIVO" | "INACTIVO" | "BLOQUEADO";

export type StaffUserPublic = {
  id: number;
  email: string;
  role: string;
  status: UserStatus;
  must_change_password: boolean;
};

export type PermissionPublic = { code: string; description: string | null };
export type RolePublic = { id: number; name: string; description: string | null; permissions: PermissionPublic[] };

export function inviteStaffUser(payload: { email: string; role_name: "DIRECTOR" | "DOCENTE" }) {
  return request<{ message: string }>("/api/v1/users/invite", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listUsers(params: { page?: number; page_size?: number; role?: string } = {}) {
  return request<{ items: StaffUserPublic[]; meta: PageMeta }>(`/api/v1/users${qs(params)}`);
}

export function changeUserStatus(id: number, status: UserStatus) {
  return request<StaffUserPublic>(`/api/v1/users/${id}/status`, {
    method: "POST",
    body: JSON.stringify({ status }),
  });
}

export function forceUserPasswordChange(id: number) {
  return request<StaffUserPublic>(`/api/v1/users/${id}/force-password-change`, {
    method: "POST",
  });
}

export function listRoles() {
  return request<RolePublic[]>("/api/v1/roles");
}

export function updateRolePermissions(id: number, permissionCodes: string[]) {
  return request<RolePublic>(`/api/v1/roles/${id}/permissions`, {
    method: "PUT",
    body: JSON.stringify({ permission_codes: permissionCodes }),
  });
}

// ---------------------------------------------------------------------------
// Auditoría (Fase 19)
// ---------------------------------------------------------------------------

export type AuditResult = "EXITO" | "FALLO";

export type AuditLogPublic = {
  id: number;
  user_id: number | null;
  user_email: string | null;
  action: string;
  resource_type: string;
  resource_id: number | null;
  ip_address: string | null;
  result: AuditResult;
  extra: Record<string, unknown> | null;
  created_at: string;
};

export function listAuditLogs(params: { action?: string; resource_type?: string; page?: number; page_size?: number } = {}) {
  return request<{ items: AuditLogPublic[]; meta: PageMeta }>(`/api/v1/audit-logs${qs(params)}`);
}

// ---------------------------------------------------------------------------
// Materias, asignación de profesores y notas (Fase 34)
// ---------------------------------------------------------------------------

export type SubjectPublic = { id: number; name: string; active: boolean };

export type TeacherAssignmentPublic = {
  id: number;
  course_id: number;
  subject_id: number;
  subject_name: string;
  teacher_user_id: number;
  teacher_email: string;
};

export type ScorePublic = {
  id: number;
  student_id: number;
  course_id: number;
  subject_id: number;
  academic_period_id: number;
  value: string;
  comments: string | null;
};

export type SubjectScorePublic = {
  subject_id: number;
  subject_name: string;
  academic_period_id: number;
  value: string;
  comments: string | null;
};

export type RosterEntryPublic = {
  student_id: number;
  first_name: string;
  last_name: string;
  score: ScorePublic | null;
};

export function listSubjects() {
  return request<SubjectPublic[]>("/api/v1/subjects");
}

export function createSubject(payload: { name: string }) {
  return request<SubjectPublic>("/api/v1/subjects", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createTeacherAssignment(payload: {
  course_id: number;
  subject_id: number;
  teacher_user_id: number;
}) {
  return request<TeacherAssignmentPublic>("/api/v1/teacher-assignments", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Vista administrativa: todas las asignaciones de la institución, opcionalmente por curso. */
export function listTeacherAssignments(params: { course_id?: number } = {}) {
  return request<TeacherAssignmentPublic[]>(`/api/v1/teacher-assignments${qs(params)}`);
}

/** Un Docente ve sus propias asignaciones (uno o varios cursos/materias a cargo). */
export function listMyTeacherAssignments() {
  return request<TeacherAssignmentPublic[]>("/api/v1/teacher-assignments/me");
}

export function getRoster(courseId: number, subjectId: number, academicPeriodId: number) {
  return request<RosterEntryPublic[]>(
    `/api/v1/courses/${courseId}/subjects/${subjectId}/roster${qs({ academic_period_id: academicPeriodId })}`,
  );
}

export function setScore(payload: {
  student_id: number;
  subject_id: number;
  academic_period_id: number;
  value: string;
  comments?: string | null;
}) {
  return request<ScorePublic>("/api/v1/scores", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listStudentScores(studentId: number) {
  return request<SubjectScorePublic[]>(`/api/v1/students/${studentId}/scores`);
}

// ---------------------------------------------------------------------------
// Configuración institucional (Fase 37)
// ---------------------------------------------------------------------------

export type MoraPolicy = {
  grace_days: number;
  // Fijos, no editables desde acá — la mora hoy solo genera aviso +
  // cartera, sin bloqueo automático (decisión de negocio aprobada).
  auto_block: boolean;
  blocked_actions: string[];
};

export function getMoraPolicy() {
  return request<MoraPolicy>("/api/v1/settings/mora-policy");
}

export function updateMoraPolicy(graceDays: number) {
  return request<MoraPolicy>("/api/v1/settings/mora-policy", {
    method: "PATCH",
    body: JSON.stringify({ grace_days: graceDays }),
  });
}

// ---------------------------------------------------------------------------
// Notificaciones (Fase 39)
// ---------------------------------------------------------------------------

export type NotificationPublic = {
  id: number;
  type: string;
  payload: Record<string, unknown>;
  read_at: string | null;
  created_at: string;
};

export function listNotifications(params: { unread_only?: boolean; page?: number; page_size?: number } = {}) {
  return request<{ items: NotificationPublic[]; meta: PageMeta }>(
    `/api/v1/notifications${qs(params)}`,
  );
}

export function getUnreadNotificationCount() {
  return request<{ unread: number }>("/api/v1/notifications/unread-count");
}

export function markNotificationRead(id: number) {
  return request<NotificationPublic>(`/api/v1/notifications/${id}/read`, { method: "POST" });
}

export function markAllNotificationsRead() {
  return request<void>("/api/v1/notifications/read-all", { method: "POST" });
}
