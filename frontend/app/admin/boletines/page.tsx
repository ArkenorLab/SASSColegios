"use client";

import { useEffect, useState, type FormEvent } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Button, Card, Field, PageHeader, Select, Table, Td, Th, formatDate } from "@/components/ui";
import {
  ApiError,
  listAcademicPeriods,
  listAcademicYears,
  listStudentReports,
  listStudents,
  uploadReport,
  type AcademicPeriodPublic,
  type AcademicYearPublic,
  type ReportPublic,
  type StudentListItem,
} from "@/lib/api";

export default function ReportsPage() {
  const [students, setStudents] = useState<StudentListItem[]>([]);
  const [years, setYears] = useState<AcademicYearPublic[]>([]);
  const [periods, setPeriods] = useState<AcademicPeriodPublic[]>([]);
  const [studentId, setStudentId] = useState("");
  const [yearId, setYearId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [history, setHistory] = useState<ReportPublic[]>([]);

  useEffect(() => {
    listStudents({ page_size: 100 }).then((page) => setStudents(page.items));
    listAcademicYears().then(setYears);
  }, []);

  useEffect(() => {
    if (yearId) listAcademicPeriods(Number(yearId)).then(setPeriods);
  }, [yearId]);

  useEffect(() => {
    const reports = studentId ? listStudentReports(Number(studentId)) : Promise.resolve([]);
    reports.then(setHistory);
  }, [studentId]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setError("Selecciona un archivo PDF, JPG o PNG.");
      return;
    }
    setError(null);
    setSubmitting(true);
    const form = new FormData(event.currentTarget);
    try {
      await uploadReport({
        student_id: Number(studentId),
        academic_year_id: Number(yearId),
        academic_period_id: Number(form.get("academic_period_id")),
        file,
      });
      setFile(null);
      (event.target as HTMLFormElement).reset();
      listStudentReports(Number(studentId)).then(setHistory);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo subir el boletín.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AdminShell>
      <PageHeader title="Boletines" description="Cada boletín nuevo crea una versión — nunca sobreescribe el anterior." />

      <Card className="mt-4 max-w-xl">
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <Field label="Estudiante">
            <Select value={studentId} onChange={(e) => setStudentId(e.target.value)} required>
              <option value="" disabled>
                Seleccionar...
              </option>
              {students.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.first_name} {s.last_name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Año académico">
            <Select value={yearId} onChange={(e) => setYearId(e.target.value)} required>
              <option value="" disabled>
                Seleccionar...
              </option>
              {years.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.year}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Periodo">
            <Select name="academic_period_id" required defaultValue="" disabled={periods.length === 0}>
              <option value="" disabled>
                Seleccionar...
              </option>
              {periods.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Archivo" hint="PDF, JPG o PNG, máx. 10MB">
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              required
              className="text-sm"
            />
          </Field>

          {error && <Alert>{error}</Alert>}

          <div>
            <Button type="submit" disabled={submitting}>
              {submitting ? "Subiendo..." : "Subir boletín"}
            </Button>
          </div>
        </form>
      </Card>

      {studentId && (
        <Card className="mt-6 max-w-xl">
          <h2 className="font-semibold text-gray-900">Historial de este estudiante</h2>
          {history.length === 0 ? (
            <p className="mt-2 text-sm text-gray-500">Sin boletines subidos todavía.</p>
          ) : (
            <Table>
              <thead>
                <tr>
                  <Th>Versión</Th>
                  <Th>Subido</Th>
                </tr>
              </thead>
              <tbody>
                {history.map((r) => (
                  <tr key={r.id}>
                    <Td>{r.version}</Td>
                    <Td>{formatDate(r.uploaded_at)}</Td>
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
