"use client";

import { useEffect, useMemo, useState } from "react";
import { DocenteShell } from "@/components/DocenteShell";
import { Alert, Button, Card, Input, PageHeader, Select, Spinner, Table, Td, Th } from "@/components/ui";
import {
  ApiError,
  getRoster,
  listAcademicPeriods,
  listAcademicYears,
  listCourses,
  listMyTeacherAssignments,
  setScore,
  type AcademicPeriodPublic,
  type AcademicYearPublic,
  type CoursePublic,
  type RosterEntryPublic,
  type TeacherAssignmentPublic,
} from "@/lib/api";

type Draft = { value: string; comments: string };

function RosterRow({
  entry,
  onSave,
}: {
  entry: RosterEntryPublic;
  onSave: (studentId: number, draft: Draft) => Promise<void>;
}) {
  const [draft, setDraft] = useState<Draft>({
    value: entry.score?.value ?? "",
    comments: entry.score?.comments ?? "",
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  async function handleSave() {
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      await onSave(entry.student_id, draft);
      setSaved(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo guardar la nota.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <tr>
      <Td>
        {entry.first_name} {entry.last_name}
      </Td>
      <Td>
        <Input
          type="number"
          min={0}
          max={100}
          step="0.01"
          value={draft.value}
          onChange={(e) => {
            setDraft((d) => ({ ...d, value: e.target.value }));
            setSaved(false);
          }}
          className="max-w-[7rem]"
        />
      </Td>
      <Td>
        <Input
          value={draft.comments}
          onChange={(e) => {
            setDraft((d) => ({ ...d, comments: e.target.value }));
            setSaved(false);
          }}
          placeholder="Comentario (opcional)"
        />
      </Td>
      <Td>
        <Button
          type="button"
          variant="secondary"
          onClick={handleSave}
          disabled={saving || draft.value === ""}
        >
          {saving ? <Spinner className="h-4 w-4" /> : "Guardar"}
        </Button>
        {saved && <span className="ml-2 text-xs text-brand-turquoise-700">Guardado</span>}
        {error && <div className="mt-1 text-xs text-brand-red-600">{error}</div>}
      </Td>
    </tr>
  );
}

export default function DocentePage() {
  const [assignments, setAssignments] = useState<TeacherAssignmentPublic[] | null>(null);
  const [courses, setCourses] = useState<CoursePublic[]>([]);
  const [assignmentKey, setAssignmentKey] = useState<string | null>(null);

  const [years, setYears] = useState<AcademicYearPublic[]>([]);
  const [yearId, setYearId] = useState<number | null>(null);
  const [periods, setPeriods] = useState<AcademicPeriodPublic[]>([]);
  const [periodId, setPeriodId] = useState<number | null>(null);

  const [roster, setRoster] = useState<RosterEntryPublic[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([listMyTeacherAssignments(), listCourses(), listAcademicYears()]).then(
      ([a, c, y]) => {
        setAssignments(a);
        setCourses(c);
        setYears(y);
        if (a.length > 0) setAssignmentKey(`${a[0].course_id}-${a[0].subject_id}`);
        const current = y.find((year) => year.is_current) ?? y[0];
        if (current) setYearId(current.id);
      },
    );
  }, []);

  useEffect(() => {
    if (yearId) {
      listAcademicPeriods(yearId).then((data) => {
        setPeriods(data);
        setPeriodId(data[0]?.id ?? null);
      });
    }
  }, [yearId]);

  const selectedAssignment = useMemo(
    () => assignments?.find((a) => `${a.course_id}-${a.subject_id}` === assignmentKey) ?? null,
    [assignments, assignmentKey],
  );

  function reloadRoster() {
    if (!selectedAssignment || !periodId) return;
    getRoster(selectedAssignment.course_id, selectedAssignment.subject_id, periodId)
      .then((data) => {
        setRoster(data);
        setLoadError(null);
      })
      .catch((err) =>
        setLoadError(err instanceof ApiError ? err.message : "No se pudo cargar el curso."),
      );
  }

  useEffect(() => {
    reloadRoster();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedAssignment, periodId]);

  async function handleSaveScore(studentId: number, draft: Draft) {
    if (!selectedAssignment || !periodId) return;
    await setScore({
      student_id: studentId,
      subject_id: selectedAssignment.subject_id,
      academic_period_id: periodId,
      value: draft.value,
      comments: draft.comments || null,
    });
    reloadRoster();
  }

  if (assignments === null) {
    return (
      <DocenteShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </DocenteShell>
    );
  }

  return (
    <DocenteShell>
      <PageHeader
        title="Mis cursos"
        description="Cursos y materias a tu cargo — carga las notas de tus estudiantes por periodo."
      />

      {assignments.length === 0 ? (
        <Card className="mt-6">
          <p className="text-sm text-gray-500">
            Todavía no tienes ningún curso ni materia asignada. Pídele al Director que te asigne
            desde Materias.
          </p>
        </Card>
      ) : (
        <>
          <Card className="mt-6">
            <div className="flex flex-wrap items-center gap-3">
              <Select
                value={assignmentKey ?? ""}
                onChange={(e) => setAssignmentKey(e.target.value)}
                className="max-w-xs"
              >
                {assignments.map((a) => {
                  const courseName =
                    courses.find((c) => c.id === a.course_id)?.name ?? `Curso #${a.course_id}`;
                  return (
                    <option key={`${a.course_id}-${a.subject_id}`} value={`${a.course_id}-${a.subject_id}`}>
                      {courseName} — {a.subject_name}
                    </option>
                  );
                })}
              </Select>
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
                value={periodId ?? ""}
                onChange={(e) => setPeriodId(Number(e.target.value))}
                className="max-w-[10rem]"
              >
                {periods.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </Select>
            </div>
          </Card>

          <Card className="mt-6">
            {loadError && <Alert>{loadError}</Alert>}
            {!loadError && roster === null && (
              <div className="flex justify-center py-8">
                <Spinner className="h-8 w-8 text-brand-turquoise-600" />
              </div>
            )}
            {roster !== null && roster.length === 0 && (
              <p className="text-sm text-gray-500">Sin estudiantes matriculados en este curso.</p>
            )}
            {roster !== null && roster.length > 0 && (
              <Table>
                <thead>
                  <tr>
                    <Th>Estudiante</Th>
                    <Th>Nota (0-100)</Th>
                    <Th>Comentario</Th>
                    <Th></Th>
                  </tr>
                </thead>
                <tbody>
                  {roster.map((entry) => (
                    <RosterRow key={entry.student_id} entry={entry} onSave={handleSaveScore} />
                  ))}
                </tbody>
              </Table>
            )}
          </Card>
        </>
      )}
    </DocenteShell>
  );
}
