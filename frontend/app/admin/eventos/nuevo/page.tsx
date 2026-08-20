"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Button, Card, Field, Input, PageHeader, Select, Textarea } from "@/components/ui";
import { ApiError, createEvent, listCourses, type CoursePublic, type EventVisibility } from "@/lib/api";

export default function NewEventPage() {
  const router = useRouter();
  const [visibility, setVisibility] = useState<EventVisibility>("SOLO_PADRES");
  const [courses, setCourses] = useState<CoursePublic[]>([]);
  const [courseIds, setCourseIds] = useState<number[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    listCourses().then(setCourses);
  }, []);

  function toggleCourse(id: number) {
    setCourseIds((prev) => (prev.includes(id) ? prev.filter((c) => c !== id) : [...prev, id]));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    const form = new FormData(event.currentTarget);
    try {
      const created = await createEvent({
        title: String(form.get("title")),
        description: (form.get("description") as string) || null,
        event_date: String(form.get("event_date")),
        location: (form.get("location") as string) || null,
        visibility,
        course_ids: visibility === "CURSOS_ESPECIFICOS" ? courseIds : [],
      });
      // Al detalle, no al listado paginado (mismo criterio que estudiantes/
      // acudientes desde la Fase 23): un evento recién creado puede no
      // estar en la primera página si ya hay muchos eventos con fecha más
      // reciente, así que redirigir al listado y esperar verlo ahí no es
      // confiable.
      router.push(`/admin/eventos/${created.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el evento.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AdminShell>
      <PageHeader title="Nuevo evento" />
      <Card className="mt-4 max-w-xl">
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <Field label="Título">
            <Input name="title" required />
          </Field>
          <Field label="Descripción">
            <Textarea name="description" rows={3} />
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Fecha">
              <Input name="event_date" type="date" required />
            </Field>
            <Field label="Lugar">
              <Input name="location" />
            </Field>
          </div>
          <Field label="Visibilidad">
            <Select value={visibility} onChange={(e) => setVisibility(e.target.value as EventVisibility)}>
              <option value="PUBLICO">Público (cualquiera)</option>
              <option value="SOLO_PADRES">Solo padres (todos los acudientes vinculados)</option>
              <option value="CURSOS_ESPECIFICOS">Cursos específicos</option>
            </Select>
          </Field>

          {visibility === "CURSOS_ESPECIFICOS" && (
            <Field label="Cursos">
              <div className="flex flex-col gap-1 rounded-md border border-gray-200 p-2">
                {courses.map((c) => (
                  <label key={c.id} className="flex items-center gap-2 text-sm">
                    <input type="checkbox" checked={courseIds.includes(c.id)} onChange={() => toggleCourse(c.id)} />
                    {c.name}
                  </label>
                ))}
              </div>
            </Field>
          )}

          {error && <Alert>{error}</Alert>}

          <div>
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creando..." : "Crear evento"}
            </Button>
          </div>
        </form>
      </Card>
    </AdminShell>
  );
}
