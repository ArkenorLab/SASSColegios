"use client";

import { useEffect, useState, use } from "react";
import { AdminShell } from "@/components/AdminShell";
import {
  Alert,
  Badge,
  Button,
  Card,
  Field,
  Input,
  PageHeader,
  Select,
  Spinner,
  Table,
  Td,
  Th,
  formatCurrency,
  formatDate,
} from "@/components/ui";
import {
  ApiError,
  changeStudentStatus,
  createStudentAccount,
  getStudent,
  linkGuardianToStudent,
  listGuardians,
  listStudentCharges,
  listStudentEnrollments,
  listStudentGuardians,
  listStudentReports,
  unlinkGuardianFromStudent,
  updateStudent,
  type EnrollmentPublic,
  type GuardianPublic,
  type GuardianRelationshipType,
  type ReportPublic,
  type StudentGuardianPublic,
  type StudentPublic,
  type StudentStatus,
  type TuitionChargePublic,
} from "@/lib/api";

const STATUS_TRANSITIONS: Record<StudentStatus, StudentStatus[]> = {
  PREINSCRITO: ["MATRICULADO", "RETIRADO"],
  MATRICULADO: ["ACTIVO", "RETIRADO"],
  ACTIVO: ["SUSPENDIDO", "RETIRADO", "GRADUADO"],
  SUSPENDIDO: ["ACTIVO", "RETIRADO"],
  RETIRADO: [],
  GRADUADO: [],
};

function LinkGuardianForm({ studentId, onLinked }: { studentId: number; onLinked: () => void }) {
  const [guardians, setGuardians] = useState<GuardianPublic[]>([]);
  const [guardianId, setGuardianId] = useState("");
  const [relationship, setRelationship] = useState<GuardianRelationshipType>("MADRE");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    listGuardians({ page_size: 100 }).then((page) => setGuardians(page.items));
  }, []);

  async function handleLink() {
    if (!guardianId) return;
    setError(null);
    setSubmitting(true);
    try {
      await linkGuardianToStudent(studentId, {
        guardian_id: Number(guardianId),
        relationship_type: relationship,
      });
      setGuardianId("");
      onLinked();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo vincular.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mt-3 flex flex-wrap items-end gap-2">
      <Select value={guardianId} onChange={(e) => setGuardianId(e.target.value)} className="max-w-xs">
        <option value="">Seleccionar acudiente...</option>
        {guardians.map((g) => (
          <option key={g.id} value={g.id}>
            {g.first_name} {g.last_name} ({g.doc_number})
          </option>
        ))}
      </Select>
      <Select
        value={relationship}
        onChange={(e) => setRelationship(e.target.value as GuardianRelationshipType)}
        className="max-w-[10rem]"
      >
        <option value="MADRE">Madre</option>
        <option value="PADRE">Padre</option>
        <option value="ACUDIENTE">Acudiente</option>
        <option value="OTRO">Otro</option>
      </Select>
      <Button type="button" variant="secondary" onClick={handleLink} disabled={!guardianId || submitting}>
        Vincular
      </Button>
      {error && <span className="text-sm text-brand-red-600">{error}</span>}
    </div>
  );
}

function StudentAccountCard({
  student,
  onUpdated,
}: {
  student: StudentPublic;
  onUpdated: (updated: StudentPublic) => void;
}) {
  const [email, setEmail] = useState(student.email ?? "");
  const [message, setMessage] = useState<string | null>(null);
  const [savingEmail, setSavingEmail] = useState(false);
  const [inviting, setInviting] = useState(false);

  async function handleSaveEmail() {
    setMessage(null);
    setSavingEmail(true);
    try {
      const updated = await updateStudent(student.id, { email: email || null });
      onUpdated(updated);
      setMessage("Correo guardado.");
    } catch (err) {
      setMessage(err instanceof ApiError ? err.message : "No se pudo guardar el correo.");
    } finally {
      setSavingEmail(false);
    }
  }

  async function handleInvite() {
    setMessage(null);
    setInviting(true);
    try {
      const response = await createStudentAccount(student.id);
      setMessage(response.message);
    } catch (err) {
      setMessage(err instanceof ApiError ? err.message : "No se pudo enviar la invitación.");
    } finally {
      setInviting(false);
    }
  }

  return (
    <Card className="mt-6">
      <h2 className="font-semibold text-gray-900">Cuenta del estudiante</h2>
      <p className="mt-1 text-sm text-gray-500">
        Permite que el propio estudiante inicie sesión en su portal (matrícula, notas, eventos y
        galería de su curso).
      </p>

      {student.has_account ? (
        <Badge>ACTIVO</Badge>
      ) : (
        <div className="mt-3 flex flex-wrap items-end gap-2">
          <Field label="Correo del estudiante">
            <Input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="max-w-xs"
            />
          </Field>
          <Button type="button" variant="secondary" onClick={handleSaveEmail} disabled={savingEmail}>
            Guardar correo
          </Button>
          <Button type="button" onClick={handleInvite} disabled={inviting || !student.email}>
            Enviar invitación
          </Button>
        </div>
      )}
      {message && <p className="mt-2 text-sm text-gray-600">{message}</p>}
    </Card>
  );
}

export default function StudentDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const studentId = Number(id);

  const [student, setStudent] = useState<StudentPublic | null>(null);
  const [guardians, setGuardians] = useState<StudentGuardianPublic[]>([]);
  const [enrollments, setEnrollments] = useState<EnrollmentPublic[]>([]);
  const [charges, setCharges] = useState<TuitionChargePublic[]>([]);
  const [reports, setReports] = useState<ReportPublic[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  function reloadGuardians() {
    listStudentGuardians(studentId).then(setGuardians);
  }

  useEffect(() => {
    getStudent(studentId)
      .then(setStudent)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar el estudiante."));
    reloadGuardians();
    listStudentEnrollments(studentId).then(setEnrollments);
    listStudentCharges(studentId).then(setCharges);
    listStudentReports(studentId).then(setReports);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [studentId]);

  async function handleStatusChange(target: StudentStatus) {
    setStatusMessage(null);
    try {
      const updated = await changeStudentStatus(studentId, target);
      setStudent(updated);
      setStatusMessage(`Estado actualizado a ${target}.`);
    } catch (err) {
      setStatusMessage(err instanceof ApiError ? err.message : "No se pudo cambiar el estado.");
    }
  }

  if (error) {
    return (
      <AdminShell>
        <Alert>{error}</Alert>
      </AdminShell>
    );
  }

  if (!student) {
    return (
      <AdminShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </AdminShell>
    );
  }

  return (
    <AdminShell>
      <PageHeader
        title={`${student.first_name} ${student.last_name}`}
        description={`${student.age} años · Documento: ${student.doc_number ?? "sin documento"}`}
        action={<Badge>{student.status}</Badge>}
      />

      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="font-semibold text-gray-900">Datos del estudiante</h2>
          <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
            <dt className="text-gray-500">Ciudad</dt>
            <dd>{student.city ?? "—"}</dd>
            <dt className="text-gray-500">EPS</dt>
            <dd>{student.eps ?? "—"}</dd>
            <dt className="text-gray-500">Alergias</dt>
            <dd>{student.allergies ?? "—"}</dd>
            <dt className="text-gray-500">Contacto de emergencia</dt>
            <dd>{student.emergency_contact_name ?? "—"}</dd>
          </dl>

          <h3 className="mt-4 text-sm font-semibold text-gray-700">Cambiar estado</h3>
          <div className="mt-2 flex flex-wrap gap-2">
            {STATUS_TRANSITIONS[student.status].length === 0 && (
              <span className="text-sm text-gray-500">Estado terminal, sin transiciones.</span>
            )}
            {STATUS_TRANSITIONS[student.status].map((target) => (
              <Button key={target} variant="secondary" onClick={() => handleStatusChange(target)}>
                → {target}
              </Button>
            ))}
          </div>
          {statusMessage && <p className="mt-2 text-sm text-gray-600">{statusMessage}</p>}
        </Card>

        <Card>
          <h2 className="font-semibold text-gray-900">Acudientes vinculados</h2>
          {guardians.length === 0 ? (
            <p className="mt-2 text-sm text-gray-500">Sin acudientes vinculados todavía.</p>
          ) : (
            <ul className="mt-2 divide-y divide-gray-100">
              {guardians.map((link) => (
                <li key={link.guardian.id} className="flex items-center justify-between py-2 text-sm">
                  <div>
                    <p className="font-medium text-gray-900">
                      {link.guardian.first_name} {link.guardian.last_name}
                    </p>
                    <p className="text-gray-500">{link.relationship_type}</p>
                  </div>
                  <button
                    onClick={() => unlinkGuardianFromStudent(studentId, link.guardian.id).then(reloadGuardians)}
                    className="text-sm text-brand-red-600 hover:underline"
                  >
                    Desvincular
                  </button>
                </li>
              ))}
            </ul>
          )}
          <LinkGuardianForm studentId={studentId} onLinked={reloadGuardians} />
        </Card>
      </div>

      <StudentAccountCard student={student} onUpdated={setStudent} />

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Historial de matrículas</h2>
        {enrollments.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin matrículas todavía.</p>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Año académico</Th>
                <Th>Estado</Th>
                <Th>Matriculado el</Th>
              </tr>
            </thead>
            <tbody>
              {enrollments.map((e) => (
                <tr key={e.id}>
                  <Td>#{e.academic_year_id}</Td>
                  <Td>
                    <Badge>{e.status}</Badge>
                  </Td>
                  <Td>{e.enrolled_at ? formatDate(e.enrolled_at) : "—"}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Estado de cuenta</h2>
        {charges.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin mensualidades generadas.</p>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Periodo</Th>
                <Th>Monto</Th>
                <Th>Saldo</Th>
                <Th>Estado</Th>
              </tr>
            </thead>
            <tbody>
              {charges.map((c) => (
                <tr key={c.id} className="hover:bg-gray-50">
                  <Td>
                    <a href={`/admin/cartera/${c.id}`} className="text-brand-turquoise-700 hover:underline">
                      {c.period_label}
                    </a>
                  </Td>
                  <Td>{formatCurrency(c.amount)}</Td>
                  <Td>{formatCurrency(c.balance)}</Td>
                  <Td>
                    <Badge>{c.status}</Badge>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Boletines</h2>
        {reports.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin boletines subidos.</p>
        ) : (
          <ul className="mt-2 divide-y divide-gray-100 text-sm">
            {reports.map((r) => (
              <li key={r.id} className="flex items-center justify-between py-2">
                <span>Versión {r.version} — subido {formatDate(r.uploaded_at)}</span>
              </li>
            ))}
          </ul>
        )}
        <a href="/admin/boletines" className="mt-3 inline-block text-sm text-brand-turquoise-700 hover:underline">
          Ir a subir un boletín →
        </a>
      </Card>
    </AdminShell>
  );
}
