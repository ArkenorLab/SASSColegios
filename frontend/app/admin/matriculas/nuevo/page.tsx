"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Button, Card, Field, PageHeader, Select } from "@/components/ui";
import {
  ApiError,
  createEnrollment,
  listAcademicYears,
  listCourses,
  listStudents,
  type AcademicYearPublic,
  type CoursePublic,
  type StudentListItem,
} from "@/lib/api";

export default function NewEnrollmentPage() {
  const router = useRouter();
  const [students, setStudents] = useState<StudentListItem[]>([]);
  const [years, setYears] = useState<AcademicYearPublic[]>([]);
  const [yearId, setYearId] = useState<number | "">("");
  const [courses, setCourses] = useState<CoursePublic[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    listStudents({ page_size: 100 }).then((page) => setStudents(page.items));
    listAcademicYears().then((data) => {
      setYears(data);
      const current = data.find((y) => y.is_current) ?? data[0];
      if (current) setYearId(current.id);
    });
  }, []);

  useEffect(() => {
    if (yearId) listCourses({ academic_year_id: yearId }).then(setCourses);
  }, [yearId]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!yearId) return;
    setError(null);
    setSubmitting(true);
    const form = new FormData(event.currentTarget);
    try {
      const enrollment = await createEnrollment({
        student_id: Number(form.get("student_id")),
        academic_year_id: yearId,
        course_id: Number(form.get("course_id")),
      });
      router.push(`/admin/matriculas/${enrollment.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear la matrícula.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AdminShell>
      <PageHeader title="Nueva matrícula" />
      <Card className="mt-4 max-w-xl">
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <Field label="Estudiante">
            <Select name="student_id" required defaultValue="">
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
            <Select value={yearId} onChange={(e) => setYearId(Number(e.target.value))} required>
              {years.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.year}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Curso">
            <Select name="course_id" required defaultValue="">
              <option value="" disabled>
                Seleccionar...
              </option>
              {courses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </Select>
          </Field>

          {error && <Alert>{error}</Alert>}

          <div className="flex gap-3">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creando..." : "Crear matrícula"}
            </Button>
          </div>
        </form>
      </Card>
    </AdminShell>
  );
}
