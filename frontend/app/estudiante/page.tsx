"use client";

import { useEffect, useState } from "react";
import { EstudianteShell } from "@/components/EstudianteShell";
import { Alert, Badge, Card, PageHeader, Spinner, Table, Td, Th } from "@/components/ui";
import {
  ApiError,
  listStudentEnrollments,
  listStudents,
  listStudentScores,
  type EnrollmentPublic,
  type StudentListItem,
  type SubjectScorePublic,
} from "@/lib/api";

export default function EstudiantePage() {
  const [student, setStudent] = useState<StudentListItem | null>(null);
  const [enrollments, setEnrollments] = useState<EnrollmentPublic[]>([]);
  const [scores, setScores] = useState<SubjectScorePublic[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listStudents({})
      .then((page) => {
        const me = page.items[0];
        if (!me) {
          setError("No encontramos tu registro de estudiante vinculado a esta cuenta.");
          return;
        }
        setStudent(me);
        listStudentEnrollments(me.id).then(setEnrollments);
        listStudentScores(me.id).then(setScores);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar tu información."));
  }, []);

  if (error) {
    return (
      <EstudianteShell>
        <Alert>{error}</Alert>
      </EstudianteShell>
    );
  }

  if (!student) {
    return (
      <EstudianteShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </EstudianteShell>
    );
  }

  const currentEnrollment = enrollments[0] ?? null;

  return (
    <EstudianteShell>
      <PageHeader
        title={`${student.first_name} ${student.last_name}`}
        description={`${student.age} años`}
        action={<Badge>{student.status}</Badge>}
      />

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Mi matrícula</h2>
        {!currentEnrollment ? (
          <p className="mt-2 text-sm text-gray-500">Sin matrícula registrada.</p>
        ) : (
          <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
            <dt className="text-gray-500">Curso</dt>
            <dd>#{currentEnrollment.course_id}</dd>
            <dt className="text-gray-500">Estado</dt>
            <dd>
              <Badge>{currentEnrollment.status}</Badge>
            </dd>
          </dl>
        )}
      </Card>

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Mis notas</h2>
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
    </EstudianteShell>
  );
}
