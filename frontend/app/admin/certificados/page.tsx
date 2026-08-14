"use client";

import { useEffect, useState } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Badge, Button, Card, EmptyState, Field, PageHeader, Select, Table, Td, Th, formatDate } from "@/components/ui";
import {
  ApiError,
  getCertificateDownloadUrl,
  listStudentCertificates,
  listStudents,
  type CertificatePeriod,
  type StudentListItem,
} from "@/lib/api";

export default function CertificatesPage() {
  const [students, setStudents] = useState<StudentListItem[]>([]);
  const [studentId, setStudentId] = useState("");
  const [periods, setPeriods] = useState<CertificatePeriod[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [downloadingYearId, setDownloadingYearId] = useState<number | null>(null);

  useEffect(() => {
    listStudents({ page_size: 100 }).then((page) => setStudents(page.items));
  }, []);

  useEffect(() => {
    const request = studentId ? listStudentCertificates(Number(studentId)) : Promise.resolve(null);
    request
      .then((data) => {
        setPeriods(data);
        setError(null);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar el historial."));
  }, [studentId]);

  async function handleDownload(academicYearId: number) {
    setError(null);
    setDownloadingYearId(academicYearId);
    try {
      const res = await getCertificateDownloadUrl(Number(studentId), academicYearId);
      window.open(res.url, "_blank");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo generar el certificado.");
    } finally {
      setDownloadingYearId(null);
    }
  }

  return (
    <AdminShell>
      <PageHeader
        title="Certificados"
        description="Un certificado en PDF por cada año académico que el estudiante cursó o en el que estuvo matriculado."
      />

      <Card className="mt-4 max-w-xl">
        <Field label="Estudiante">
          <Select value={studentId} onChange={(e) => setStudentId(e.target.value)}>
            <option value="">Seleccionar...</option>
            {students.map((s) => (
              <option key={s.id} value={s.id}>
                {s.first_name} {s.last_name}
              </option>
            ))}
          </Select>
        </Field>
      </Card>

      {error && <Alert className="mt-4 max-w-xl">{error}</Alert>}

      {studentId && periods && (
        <Card className="mt-6 max-w-2xl">
          <h2 className="font-semibold text-gray-900">Años elegibles para certificado</h2>
          {periods.length === 0 ? (
            <div className="mt-3">
              <EmptyState
                title="Sin años elegibles todavía"
                description="Solo se puede generar certificado de años en que el estudiante quedó matriculado."
              />
            </div>
          ) : (
            <Table>
              <thead>
                <tr>
                  <Th>Año</Th>
                  <Th>Grado</Th>
                  <Th>Periodo</Th>
                  <Th>Estado</Th>
                  <Th></Th>
                </tr>
              </thead>
              <tbody>
                {periods.map((p) => (
                  <tr key={p.academic_year_id}>
                    <Td>{p.year}</Td>
                    <Td>{p.grade_name}</Td>
                    <Td>
                      {formatDate(p.start_date)} — {formatDate(p.end_date)}
                    </Td>
                    <Td>
                      <Badge>{p.status}</Badge>
                    </Td>
                    <Td>
                      <Button
                        variant="secondary"
                        onClick={() => handleDownload(p.academic_year_id)}
                        disabled={downloadingYearId === p.academic_year_id}
                      >
                        {downloadingYearId === p.academic_year_id ? "Generando..." : "Descargar certificado"}
                      </Button>
                    </Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Card>
      )}
    </AdminShell>
  );
}
