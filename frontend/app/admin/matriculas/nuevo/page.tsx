"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AdminShell } from "@/components/AdminShell";
import { GuardianPicker } from "@/components/GuardianPicker";
import { StudentPicker } from "@/components/StudentPicker";
import { Alert, Button, Card, Field, Input, PageHeader, Select } from "@/components/ui";
import {
  ApiError,
  createEnrollment,
  createGuardian,
  createStudent,
  linkGuardianToStudent,
  listAcademicYears,
  listCourses,
  type AcademicYearPublic,
  type CoursePublic,
  type GuardianPublic,
  type GuardianRelationshipType,
  type StudentListItem,
} from "@/lib/api";

type StudentMode = "existente" | "nuevo";
type GuardianMode = "ninguno" | "existente" | "nuevo";

/**
 * Matricular en un solo paso: hasta ahora, matricular un estudiante nuevo
 * sin acudiente todavía registrado obligaba a tres viajes separados
 * (crear estudiante en /admin/estudiantes/nuevo, crear acudiente en
 * /admin/acudientes/nuevo, volver a la ficha del estudiante a vincularlos)
 * antes de poder llegar acá. Pedido explícito del cliente: la incomodidad
 * real de tener el estudiante y su acudiente "por separado" cuando en la
 * práctica siempre se dan de alta juntos. Estudiante y acudiente existentes
 * siguen soportados (los casos donde de verdad ya existen en el sistema).
 */
export default function NewEnrollmentPage() {
  const router = useRouter();

  const [studentMode, setStudentMode] = useState<StudentMode>("existente");
  const [existingStudent, setExistingStudent] = useState<StudentListItem | null>(null);
  const [newStudent, setNewStudent] = useState({
    first_name: "",
    last_name: "",
    birth_date: "",
    sex: "",
    doc_type: "",
    doc_number: "",
  });

  const [guardianMode, setGuardianMode] = useState<GuardianMode>("ninguno");
  const [existingGuardian, setExistingGuardian] = useState<GuardianPublic | null>(null);
  const [newGuardian, setNewGuardian] = useState({
    first_name: "",
    last_name: "",
    doc_type: "CC",
    doc_number: "",
    phone: "",
    email: "",
  });
  const [relationship, setRelationship] = useState<GuardianRelationshipType>("MADRE");

  const [years, setYears] = useState<AcademicYearPublic[]>([]);
  const [yearId, setYearId] = useState<number | "">("");
  const [courses, setCourses] = useState<CoursePublic[]>([]);
  const [courseId, setCourseId] = useState<number | "">("");

  const [error, setError] = useState<string | null>(null);
  const [recoveryLink, setRecoveryLink] = useState<{ href: string; label: string } | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    listAcademicYears().then((data) => {
      setYears(data);
      const current = data.find((y) => y.is_current) ?? data[0];
      if (current) setYearId(current.id);
    });
  }, []);

  useEffect(() => {
    if (yearId) listCourses({ academic_year_id: yearId }).then(setCourses);
  }, [yearId]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setRecoveryLink(null);

    if (!yearId || !courseId) {
      setError("Elegí año académico y curso.");
      return;
    }
    if (studentMode === "existente" && !existingStudent) {
      setError("Elegí un estudiante o cambiá a \"Estudiante nuevo\".");
      return;
    }
    if (guardianMode === "existente" && !existingGuardian) {
      setError("Elegí un acudiente o cambiá a \"Acudiente nuevo\".");
      return;
    }

    setSubmitting(true);
    let studentId: number | null = existingStudent?.id ?? null;
    try {
      if (studentMode === "nuevo") {
        const student = await createStudent({
          first_name: newStudent.first_name,
          last_name: newStudent.last_name,
          birth_date: newStudent.birth_date,
          sex: newStudent.sex,
          doc_type: newStudent.doc_type || null,
          doc_number: newStudent.doc_number || null,
        });
        studentId = student.id;
      }
      if (!studentId) throw new Error("unreachable");

      if (guardianMode !== "ninguno") {
        let guardianId = existingGuardian?.id ?? null;
        if (guardianMode === "nuevo") {
          const guardian = await createGuardian({
            first_name: newGuardian.first_name,
            last_name: newGuardian.last_name,
            doc_type: newGuardian.doc_type,
            doc_number: newGuardian.doc_number,
            phone: newGuardian.phone || null,
            email: newGuardian.email || null,
          });
          guardianId = guardian.id;
        }
        if (guardianId) {
          await linkGuardianToStudent(studentId, {
            guardian_id: guardianId,
            relationship_type: relationship,
          });
        }
      }

      const enrollment = await createEnrollment({
        student_id: studentId,
        academic_year_id: yearId,
        course_id: courseId,
      });
      router.push(`/admin/matriculas/${enrollment.id}`);
    } catch (err) {
      const message = err instanceof ApiError ? err.message : "No se pudo completar el proceso.";
      if (studentId) {
        setError(
          `${message} — el estudiante ya quedó creado, podés continuar el resto desde su ficha.`,
        );
        setRecoveryLink({ href: `/admin/estudiantes/${studentId}`, label: "Ir a la ficha del estudiante →" });
      } else {
        setError(message);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AdminShell>
      <PageHeader title="Nueva matrícula" description="Estudiante, acudiente y matrícula en un solo paso." />
      <Card className="mt-4 max-w-2xl">
        <form onSubmit={handleSubmit} className="flex flex-col gap-6">
          <div>
            <h2 className="mb-2 font-semibold text-gray-900">Estudiante</h2>
            <div className="mb-3 flex gap-4 text-sm">
              <label className="flex items-center gap-1.5">
                <input
                  type="radio"
                  checked={studentMode === "existente"}
                  onChange={() => setStudentMode("existente")}
                />
                Ya existe
              </label>
              <label className="flex items-center gap-1.5">
                <input
                  type="radio"
                  checked={studentMode === "nuevo"}
                  onChange={() => setStudentMode("nuevo")}
                />
                Nuevo
              </label>
            </div>

            {studentMode === "existente" ? (
              <Field label="Buscar estudiante">
                <StudentPicker onSelect={setExistingStudent} required />
              </Field>
            ) : (
              <div className="grid grid-cols-2 gap-3">
                <Field label="Nombres">
                  <Input
                    required
                    value={newStudent.first_name}
                    onChange={(e) => setNewStudent({ ...newStudent, first_name: e.target.value })}
                  />
                </Field>
                <Field label="Apellidos">
                  <Input
                    required
                    value={newStudent.last_name}
                    onChange={(e) => setNewStudent({ ...newStudent, last_name: e.target.value })}
                  />
                </Field>
                <Field label="Fecha de nacimiento">
                  <Input
                    type="date"
                    required
                    value={newStudent.birth_date}
                    onChange={(e) => setNewStudent({ ...newStudent, birth_date: e.target.value })}
                  />
                </Field>
                <Field label="Sexo">
                  <Select
                    required
                    value={newStudent.sex}
                    onChange={(e) => setNewStudent({ ...newStudent, sex: e.target.value })}
                  >
                    <option value="" disabled>
                      Seleccionar...
                    </option>
                    <option value="M">Masculino</option>
                    <option value="F">Femenino</option>
                  </Select>
                </Field>
                <Field label="Tipo de documento" hint="Opcional para menores sin documento propio">
                  <Select
                    value={newStudent.doc_type}
                    onChange={(e) => setNewStudent({ ...newStudent, doc_type: e.target.value })}
                  >
                    <option value="">Sin documento</option>
                    <option value="RC">Registro civil</option>
                    <option value="TI">Tarjeta de identidad</option>
                    <option value="CC">Cédula de ciudadanía</option>
                  </Select>
                </Field>
                <Field label="Número de documento">
                  <Input
                    value={newStudent.doc_number}
                    onChange={(e) => setNewStudent({ ...newStudent, doc_number: e.target.value })}
                  />
                </Field>
              </div>
            )}
          </div>

          <div className="border-t border-gray-100 pt-4">
            <h2 className="mb-2 font-semibold text-gray-900">Acudiente</h2>
            <div className="mb-3 flex gap-4 text-sm">
              <label className="flex items-center gap-1.5">
                <input
                  type="radio"
                  checked={guardianMode === "ninguno"}
                  onChange={() => setGuardianMode("ninguno")}
                />
                Vincular después
              </label>
              <label className="flex items-center gap-1.5">
                <input
                  type="radio"
                  checked={guardianMode === "existente"}
                  onChange={() => setGuardianMode("existente")}
                />
                Ya existe
              </label>
              <label className="flex items-center gap-1.5">
                <input
                  type="radio"
                  checked={guardianMode === "nuevo"}
                  onChange={() => setGuardianMode("nuevo")}
                />
                Nuevo
              </label>
            </div>

            {guardianMode === "existente" && (
              <Field label="Buscar acudiente">
                <GuardianPicker onSelect={setExistingGuardian} required />
              </Field>
            )}

            {guardianMode === "nuevo" && (
              <div className="grid grid-cols-2 gap-3">
                <Field label="Nombres">
                  <Input
                    required
                    value={newGuardian.first_name}
                    onChange={(e) => setNewGuardian({ ...newGuardian, first_name: e.target.value })}
                  />
                </Field>
                <Field label="Apellidos">
                  <Input
                    required
                    value={newGuardian.last_name}
                    onChange={(e) => setNewGuardian({ ...newGuardian, last_name: e.target.value })}
                  />
                </Field>
                <Field label="Tipo de documento">
                  <Select
                    value={newGuardian.doc_type}
                    onChange={(e) => setNewGuardian({ ...newGuardian, doc_type: e.target.value })}
                  >
                    <option value="CC">Cédula de ciudadanía</option>
                    <option value="CE">Cédula de extranjería</option>
                    <option value="PA">Pasaporte</option>
                  </Select>
                </Field>
                <Field label="Número de documento">
                  <Input
                    required
                    value={newGuardian.doc_number}
                    onChange={(e) => setNewGuardian({ ...newGuardian, doc_number: e.target.value })}
                  />
                </Field>
                <Field label="Teléfono">
                  <Input
                    value={newGuardian.phone}
                    onChange={(e) => setNewGuardian({ ...newGuardian, phone: e.target.value })}
                  />
                </Field>
                <Field label="Correo electrónico" hint="Necesario para activar su cuenta del portal">
                  <Input
                    type="email"
                    value={newGuardian.email}
                    onChange={(e) => setNewGuardian({ ...newGuardian, email: e.target.value })}
                  />
                </Field>
              </div>
            )}

            {guardianMode !== "ninguno" && (
              <div className="mt-3">
                <Field label="Parentesco">
                  <Select
                    value={relationship}
                    onChange={(e) => setRelationship(e.target.value as GuardianRelationshipType)}
                  >
                    <option value="MADRE">Madre</option>
                    <option value="PADRE">Padre</option>
                    <option value="ACUDIENTE">Acudiente</option>
                    <option value="OTRO">Otro</option>
                  </Select>
                </Field>
              </div>
            )}
          </div>

          <div className="border-t border-gray-100 pt-4">
            <h2 className="mb-2 font-semibold text-gray-900">Matrícula</h2>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Año académico">
                <Select
                  required
                  value={yearId}
                  onChange={(e) => {
                    setYearId(Number(e.target.value));
                    setCourseId("");
                  }}
                >
                  {years.map((y) => (
                    <option key={y.id} value={y.id}>
                      {y.year}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Curso">
                <Select
                  required
                  value={courseId}
                  onChange={(e) => setCourseId(Number(e.target.value))}
                >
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
            </div>
          </div>

          {error && (
            <Alert>
              {error}
              {recoveryLink && (
                <Link href={recoveryLink.href} className="mt-1 block font-medium underline">
                  {recoveryLink.label}
                </Link>
              )}
            </Alert>
          )}

          <div>
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creando..." : "Crear matrícula"}
            </Button>
          </div>
        </form>
      </Card>
    </AdminShell>
  );
}
