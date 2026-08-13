"use client";

import { useEffect, useState, type FormEvent } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Badge, Button, Card, Input, PageHeader, Select, Table, Td, Th } from "@/components/ui";
import {
  ApiError,
  createAcademicPeriod,
  createAcademicYear,
  createCourse,
  createDocumentType,
  createGrade,
  listAcademicPeriods,
  listAcademicYears,
  listCourses,
  listDocumentTypes,
  listGrades,
  setCurrentAcademicYear,
  updateCourse,
  updateDocumentType,
  updateGrade,
  type AcademicPeriodPublic,
  type AcademicYearPublic,
  type CoursePublic,
  type DocumentTypePublic,
  type GradePublic,
} from "@/lib/api";

function YearsSection() {
  const [years, setYears] = useState<AcademicYearPublic[]>([]);
  const [selectedYearId, setSelectedYearId] = useState<number | null>(null);
  const [periods, setPeriods] = useState<AcademicPeriodPublic[]>([]);
  const [error, setError] = useState<string | null>(null);

  function reloadYears() {
    listAcademicYears().then((data) => {
      setYears(data);
      if (data.length > 0 && selectedYearId === null) setSelectedYearId(data[0].id);
    });
  }

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(reloadYears, []);
  useEffect(() => {
    if (selectedYearId) listAcademicPeriods(selectedYearId).then(setPeriods);
  }, [selectedYearId]);

  async function handleCreateYear(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const form = new FormData(event.currentTarget);
    const year = Number(form.get("year"));
    try {
      await createAcademicYear({
        year,
        start_date: String(form.get("start_date")),
        end_date: String(form.get("end_date")),
      });
      (event.target as HTMLFormElement).reset();
      reloadYears();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el año académico.");
    }
  }

  async function handleCreatePeriod(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedYearId) return;
    setError(null);
    const form = new FormData(event.currentTarget);
    try {
      await createAcademicPeriod(selectedYearId, {
        name: String(form.get("name")),
        order: Number(form.get("order")),
        start_date: String(form.get("start_date")),
        end_date: String(form.get("end_date")),
      });
      (event.target as HTMLFormElement).reset();
      listAcademicPeriods(selectedYearId).then(setPeriods);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el periodo.");
    }
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <Card>
        <h2 className="font-semibold text-gray-900">Años académicos</h2>
        <Table>
          <thead>
            <tr>
              <Th>Año</Th>
              <Th>Actual</Th>
              <Th></Th>
            </tr>
          </thead>
          <tbody>
            {years.map((y) => (
              <tr key={y.id} className={y.id === selectedYearId ? "bg-brand-turquoise-50" : ""}>
                <Td>
                  <button className="hover:underline" onClick={() => setSelectedYearId(y.id)}>
                    {y.year}
                  </button>
                </Td>
                <Td>{y.is_current ? <Badge>ACTIVO</Badge> : "—"}</Td>
                <Td>
                  {!y.is_current && (
                    <button
                      className="text-brand-turquoise-700 hover:underline"
                      onClick={() => setCurrentAcademicYear(y.id).then(reloadYears)}
                    >
                      Marcar actual
                    </button>
                  )}
                </Td>
              </tr>
            ))}
          </tbody>
        </Table>

        <form onSubmit={handleCreateYear} className="mt-4 grid grid-cols-3 gap-2">
          <Input name="year" type="number" placeholder="Año (ej. 2027)" required />
          <Input name="start_date" type="date" required />
          <Input name="end_date" type="date" required />
          <Button type="submit" variant="secondary" className="col-span-3">
            + Crear año académico
          </Button>
        </form>
      </Card>

      <Card>
        <h2 className="font-semibold text-gray-900">
          Periodos {selectedYearId ? `— año ${years.find((y) => y.id === selectedYearId)?.year ?? ""}` : ""}
        </h2>
        {periods.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin periodos para este año.</p>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Nombre</Th>
                <Th>Orden</Th>
              </tr>
            </thead>
            <tbody>
              {periods.map((p) => (
                <tr key={p.id}>
                  <Td>{p.name}</Td>
                  <Td>{p.order}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}

        {selectedYearId && (
          <form onSubmit={handleCreatePeriod} className="mt-4 grid grid-cols-2 gap-2">
            <Input name="name" placeholder="Nombre (ej. Periodo 1)" required />
            <Input name="order" type="number" placeholder="Orden" required />
            <Input name="start_date" type="date" required />
            <Input name="end_date" type="date" required />
            <Button type="submit" variant="secondary" className="col-span-2">
              + Crear periodo
            </Button>
          </form>
        )}
      </Card>

      {error && (
        <div className="lg:col-span-2">
          <Alert>{error}</Alert>
        </div>
      )}
    </div>
  );
}

function GradesAndCoursesSection() {
  const [grades, setGrades] = useState<GradePublic[]>([]);
  const [years, setYears] = useState<AcademicYearPublic[]>([]);
  const [yearId, setYearId] = useState<number | null>(null);
  const [courses, setCourses] = useState<CoursePublic[]>([]);
  const [error, setError] = useState<string | null>(null);

  function reloadGrades() {
    listGrades().then(setGrades);
  }

  useEffect(() => {
    reloadGrades();
    listAcademicYears().then((data) => {
      setYears(data);
      const current = data.find((y) => y.is_current) ?? data[0];
      if (current) setYearId(current.id);
    });
  }, []);

  useEffect(() => {
    if (yearId) listCourses({ academic_year_id: yearId }).then(setCourses);
  }, [yearId]);

  async function handleCreateGrade(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const form = new FormData(event.currentTarget);
    try {
      await createGrade({ name: String(form.get("name")), order: Number(form.get("order")) });
      (event.target as HTMLFormElement).reset();
      reloadGrades();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el grado.");
    }
  }

  async function handleCreateCourse(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!yearId) return;
    setError(null);
    const form = new FormData(event.currentTarget);
    try {
      await createCourse({
        grade_id: Number(form.get("grade_id")),
        academic_year_id: yearId,
        name: String(form.get("name")),
        capacity: form.get("capacity") ? Number(form.get("capacity")) : null,
      });
      (event.target as HTMLFormElement).reset();
      listCourses({ academic_year_id: yearId }).then(setCourses);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el curso.");
    }
  }

  return (
    <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
      <Card>
        <h2 className="font-semibold text-gray-900">Grados</h2>
        <Table>
          <thead>
            <tr>
              <Th>Nombre</Th>
              <Th>Orden</Th>
              <Th>Activo</Th>
            </tr>
          </thead>
          <tbody>
            {grades.map((g) => (
              <tr key={g.id}>
                <Td>{g.name}</Td>
                <Td>{g.order}</Td>
                <Td>
                  <button
                    className={g.active ? "text-brand-turquoise-700" : "text-gray-400"}
                    onClick={() => updateGrade(g.id, { active: !g.active }).then(reloadGrades)}
                  >
                    {g.active ? "Sí" : "No"}
                  </button>
                </Td>
              </tr>
            ))}
          </tbody>
        </Table>
        <form onSubmit={handleCreateGrade} className="mt-4 grid grid-cols-2 gap-2">
          <Input name="name" placeholder="Nombre (ej. Jardín)" required />
          <Input name="order" type="number" placeholder="Orden" required />
          <Button type="submit" variant="secondary" className="col-span-2">
            + Crear grado
          </Button>
        </form>
      </Card>

      <Card>
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-gray-900">Cursos</h2>
          <Select
            value={yearId ?? ""}
            onChange={(e) => setYearId(Number(e.target.value))}
            className="max-w-[10rem]"
          >
            {years.map((y) => (
              <option key={y.id} value={y.id}>
                {y.year}
              </option>
            ))}
          </Select>
        </div>
        {courses.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin cursos para este año.</p>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Nombre</Th>
                <Th>Cupo</Th>
                <Th>Activo</Th>
              </tr>
            </thead>
            <tbody>
              {courses.map((c) => (
                <tr key={c.id}>
                  <Td>{c.name}</Td>
                  <Td>{c.capacity ?? "—"}</Td>
                  <Td>
                    <button
                      className={c.active ? "text-brand-turquoise-700" : "text-gray-400"}
                      onClick={() =>
                        updateCourse(c.id, { active: !c.active }).then(() =>
                          yearId ? listCourses({ academic_year_id: yearId }).then(setCourses) : undefined,
                        )
                      }
                    >
                      {c.active ? "Sí" : "No"}
                    </button>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
        {yearId && (
          <form onSubmit={handleCreateCourse} className="mt-4 grid grid-cols-3 gap-2">
            <Select name="grade_id" required defaultValue="">
              <option value="" disabled>
                Grado...
              </option>
              {grades.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name}
                </option>
              ))}
            </Select>
            <Input name="name" placeholder="Nombre (ej. A)" required />
            <Input name="capacity" type="number" placeholder="Cupo" />
            <Button type="submit" variant="secondary" className="col-span-3">
              + Crear curso
            </Button>
          </form>
        )}
      </Card>

      {error && (
        <div className="lg:col-span-2">
          <Alert>{error}</Alert>
        </div>
      )}
    </div>
  );
}

function DocumentTypesSection() {
  const [docTypes, setDocTypes] = useState<DocumentTypePublic[]>([]);
  const [error, setError] = useState<string | null>(null);

  function reload() {
    listDocumentTypes().then(setDocTypes);
  }

  useEffect(reload, []);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const form = new FormData(event.currentTarget);
    try {
      await createDocumentType({
        name: String(form.get("name")),
        requirement: form.get("requirement") as "OBLIGATORIO" | "OPCIONAL",
      });
      (event.target as HTMLFormElement).reset();
      reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el tipo de documento.");
    }
  }

  return (
    <Card className="mt-6">
      <h2 className="font-semibold text-gray-900">Documentos requeridos para matrícula</h2>
      <Table>
        <thead>
          <tr>
            <Th>Nombre</Th>
            <Th>Requerimiento</Th>
            <Th>Activo</Th>
          </tr>
        </thead>
        <tbody>
          {docTypes.map((d) => (
            <tr key={d.id}>
              <Td>{d.name}</Td>
              <Td>
                <Badge>{d.requirement}</Badge>
              </Td>
              <Td>
                <button
                  className={d.active ? "text-brand-turquoise-700" : "text-gray-400"}
                  onClick={() => updateDocumentType(d.id, { active: !d.active }).then(reload)}
                >
                  {d.active ? "Sí" : "No"}
                </button>
              </Td>
            </tr>
          ))}
        </tbody>
      </Table>
      <form onSubmit={handleCreate} className="mt-4 grid grid-cols-3 gap-2">
        <Input name="name" placeholder="Nombre (ej. Registro civil)" required className="col-span-2" />
        <Select name="requirement" defaultValue="OBLIGATORIO">
          <option value="OBLIGATORIO">Obligatorio</option>
          <option value="OPCIONAL">Opcional</option>
        </Select>
        <Button type="submit" variant="secondary" className="col-span-3">
          + Crear tipo de documento
        </Button>
      </form>
      {error && <Alert className="mt-2">{error}</Alert>}
    </Card>
  );
}

export default function AcademicPage() {
  return (
    <AdminShell>
      <PageHeader title="Académico" description="Años académicos, periodos, grados, cursos y documentos requeridos." />
      <div className="mt-6 flex flex-col gap-6">
        <YearsSection />
        <GradesAndCoursesSection />
        <DocumentTypesSection />
      </div>
    </AdminShell>
  );
}
