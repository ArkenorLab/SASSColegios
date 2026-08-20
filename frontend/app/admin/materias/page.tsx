"use client";

import { useEffect, useState, type FormEvent } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Button, Card, Input, PageHeader, Select, Table, Td, Th } from "@/components/ui";
import {
  ApiError,
  createSubject,
  createTeacherAssignment,
  listAcademicYears,
  listCourses,
  listSubjects,
  listTeacherAssignments,
  listUsers,
  type AcademicYearPublic,
  type CoursePublic,
  type StaffUserPublic,
  type SubjectPublic,
  type TeacherAssignmentPublic,
} from "@/lib/api";

function SubjectsSection({
  subjects,
  onCreated,
}: {
  subjects: SubjectPublic[];
  onCreated: () => void;
}) {
  const [error, setError] = useState<string | null>(null);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const form = new FormData(event.currentTarget);
    try {
      await createSubject({ name: String(form.get("name")) });
      (event.target as HTMLFormElement).reset();
      onCreated();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear la materia.");
    }
  }

  return (
    <Card>
      <h2 className="font-semibold text-gray-900">Materias</h2>
      {subjects.length === 0 ? (
        <p className="mt-2 text-sm text-gray-500">Sin materias registradas todavía.</p>
      ) : (
        <Table>
          <thead>
            <tr>
              <Th>Nombre</Th>
            </tr>
          </thead>
          <tbody>
            {subjects.map((s) => (
              <tr key={s.id}>
                <Td>{s.name}</Td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
      <form onSubmit={handleCreate} className="mt-4 grid grid-cols-2 gap-2">
        <Input name="name" placeholder="Nombre (ej. Matemáticas)" required className="col-span-2" />
        <Button type="submit" variant="secondary" className="col-span-2">
          + Crear materia
        </Button>
      </form>
      {error && <Alert className="mt-2">{error}</Alert>}
    </Card>
  );
}

function AssignmentsSection({ subjects }: { subjects: SubjectPublic[] }) {
  const [years, setYears] = useState<AcademicYearPublic[]>([]);
  const [yearId, setYearId] = useState<number | null>(null);
  const [courses, setCourses] = useState<CoursePublic[]>([]);
  const [courseId, setCourseId] = useState<number | null>(null);
  const [docentes, setDocentes] = useState<StaffUserPublic[]>([]);
  const [assignments, setAssignments] = useState<TeacherAssignmentPublic[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listAcademicYears().then((data) => {
      setYears(data);
      const current = data.find((y) => y.is_current) ?? data[0];
      if (current) setYearId(current.id);
    });
    listUsers({ page_size: 100, role: "DOCENTE" }).then((data) => setDocentes(data.items));
  }, []);

  useEffect(() => {
    if (yearId) {
      listCourses({ academic_year_id: yearId }).then((data) => {
        setCourses(data);
        setCourseId(data[0]?.id ?? null);
      });
    }
  }, [yearId]);

  function reloadAssignments(forCourseId: number) {
    listTeacherAssignments({ course_id: forCourseId }).then(setAssignments);
  }

  useEffect(() => {
    if (courseId) reloadAssignments(courseId);
  }, [courseId]);

  async function handleAssign(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!courseId) return;
    setError(null);
    const form = new FormData(event.currentTarget);
    try {
      await createTeacherAssignment({
        course_id: courseId,
        subject_id: Number(form.get("subject_id")),
        teacher_user_id: Number(form.get("teacher_user_id")),
      });
      (event.target as HTMLFormElement).reset();
      reloadAssignments(courseId);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo asignar el docente.");
    }
  }

  return (
    <Card className="mt-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-semibold text-gray-900">Docentes por curso y materia</h2>
        <div className="flex gap-2">
          <Select
            value={yearId ?? ""}
            onChange={(e) => setYearId(Number(e.target.value))}
            className="max-w-[8rem]"
          >
            {years.map((y) => (
              <option key={y.id} value={y.id}>
                {y.year}
              </option>
            ))}
          </Select>
          <Select
            value={courseId ?? ""}
            onChange={(e) => setCourseId(Number(e.target.value))}
            className="max-w-[10rem]"
          >
            {courses.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </Select>
        </div>
      </div>

      {!courseId ? (
        <p className="mt-2 text-sm text-gray-500">Elige un año con al menos un curso.</p>
      ) : assignments.length === 0 ? (
        <p className="mt-4 text-sm text-gray-500">Sin docentes asignados a este curso todavía.</p>
      ) : (
        <Table>
          <thead>
            <tr>
              <Th>Materia</Th>
              <Th>Docente</Th>
            </tr>
          </thead>
          <tbody>
            {assignments.map((a) => (
              <tr key={a.id}>
                <Td>{a.subject_name}</Td>
                <Td>{a.teacher_email}</Td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}

      {courseId && (
        <form onSubmit={handleAssign} className="mt-4 grid grid-cols-3 gap-2">
          <Select name="subject_id" required defaultValue="">
            <option value="" disabled>
              Materia...
            </option>
            {subjects.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </Select>
          <Select name="teacher_user_id" required defaultValue="">
            <option value="" disabled>
              Docente...
            </option>
            {docentes.map((d) => (
              <option key={d.id} value={d.id}>
                {d.email}
              </option>
            ))}
          </Select>
          <Button type="submit" variant="secondary">
            + Asignar
          </Button>
        </form>
      )}
      {docentes.length === 0 && (
        <p className="mt-2 text-xs text-gray-500">
          No hay ninguna cuenta con rol Docente todavía — invita una desde{" "}
          <span className="font-medium">Usuarios</span>.
        </p>
      )}
      {error && <Alert className="mt-2">{error}</Alert>}
    </Card>
  );
}

export default function MateriasPage() {
  const [subjects, setSubjects] = useState<SubjectPublic[]>([]);

  function reloadSubjects() {
    listSubjects().then(setSubjects);
  }

  useEffect(reloadSubjects, []);

  return (
    <AdminShell>
      <PageHeader
        title="Materias"
        description="Catálogo de materias de la institución y asignación de docentes a curso + materia."
      />
      <div className="mt-6 flex flex-col gap-6">
        <SubjectsSection subjects={subjects} onCreated={reloadSubjects} />
        <AssignmentsSection subjects={subjects} />
      </div>
    </AdminShell>
  );
}
