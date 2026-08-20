"use client";

import { useEffect, useState, use } from "react";
import { PortalShell } from "@/components/PortalShell";
import {
  Alert,
  Badge,
  Card,
  PageHeader,
  Spinner,
  Table,
  Td,
  Th,
  formatCurrency,
  formatDate,
} from "@/components/ui";
import {
  ApiError,
  getReportDownloadUrl,
  getStudent,
  listStudentCharges,
  listStudentEnrollments,
  listStudentReports,
  listStudentScores,
  type EnrollmentPublic,
  type ReportPublic,
  type StudentPublic,
  type SubjectScorePublic,
  type TuitionChargePublic,
} from "@/lib/api";

function ReportRow({ report }: { report: ReportPublic }) {
  const [url, setUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleDownload() {
    setError(null);
    try {
      const res = await getReportDownloadUrl(report.id);
      setUrl(res.url);
      window.open(res.url, "_blank");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo generar el enlace de descarga.");
    }
  }

  return (
    <tr>
      <Td>Versión {report.version}</Td>
      <Td>{formatDate(report.uploaded_at)}</Td>
      <Td>
        <button onClick={handleDownload} className="text-brand-turquoise-700 hover:underline">
          Descargar
        </button>
        {error && <span className="ml-2 text-xs text-brand-red-600">{error}</span>}
        {url && <span className="ml-2 text-xs text-gray-400">(enlace válido 10 min)</span>}
      </Td>
    </tr>
  );
}

export default function ChildDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const studentId = Number(id);

  const [student, setStudent] = useState<StudentPublic | null>(null);
  const [enrollments, setEnrollments] = useState<EnrollmentPublic[]>([]);
  const [charges, setCharges] = useState<TuitionChargePublic[]>([]);
  const [reports, setReports] = useState<ReportPublic[]>([]);
  const [scores, setScores] = useState<SubjectScorePublic[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getStudent(studentId)
      .then(setStudent)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la información."));
    listStudentEnrollments(studentId).then(setEnrollments);
    listStudentCharges(studentId).then(setCharges);
    listStudentReports(studentId).then(setReports);
    listStudentScores(studentId).then(setScores);
  }, [studentId]);

  if (error) {
    return (
      <PortalShell>
        <Alert>{error}</Alert>
      </PortalShell>
    );
  }

  if (!student) {
    return (
      <PortalShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </PortalShell>
    );
  }

  return (
    <PortalShell>
      <PageHeader
        title={`${student.first_name} ${student.last_name}`}
        description={`${student.age} años`}
        action={<Badge>{student.status}</Badge>}
      />

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Matrícula</h2>
        {enrollments.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin matrículas registradas.</p>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Año académico</Th>
                <Th>Estado</Th>
              </tr>
            </thead>
            <tbody>
              {enrollments.map((e) => (
                <tr key={e.id}>
                  <Td>#{e.academic_year_id}</Td>
                  <Td>
                    <Badge>{e.status}</Badge>
                  </Td>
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
                <tr key={c.id}>
                  <Td>{c.period_label}</Td>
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
        <h2 className="font-semibold text-gray-900">Notas</h2>
        {scores.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin notas registradas todavía.</p>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Materia</Th>
                <Th>Nota</Th>
                <Th>Comentario</Th>
              </tr>
            </thead>
            <tbody>
              {scores.map((s) => (
                <tr key={`${s.subject_id}-${s.academic_period_id}`}>
                  <Td>{s.subject_name}</Td>
                  <Td>{s.value}</Td>
                  <Td>{s.comments ?? "—"}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Boletines</h2>
        {reports.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin boletines publicados todavía.</p>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Boletín</Th>
                <Th>Fecha</Th>
                <Th></Th>
              </tr>
            </thead>
            <tbody>
              {reports.map((r) => (
                <ReportRow key={r.id} report={r} />
              ))}
            </tbody>
          </Table>
        )}
      </Card>
    </PortalShell>
  );
}
