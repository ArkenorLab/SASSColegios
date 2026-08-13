"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Button, Card, Field, Input, PageHeader, Select } from "@/components/ui";
import { ApiError, createStudent } from "@/lib/api";

export default function NewStudentPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    const form = new FormData(event.currentTarget);
    try {
      const student = await createStudent({
        first_name: String(form.get("first_name")),
        last_name: String(form.get("last_name")),
        birth_date: String(form.get("birth_date")),
        sex: String(form.get("sex")),
        doc_type: (form.get("doc_type") as string) || null,
        doc_number: (form.get("doc_number") as string) || null,
        city: (form.get("city") as string) || null,
        eps: (form.get("eps") as string) || null,
      });
      router.push(`/admin/estudiantes/${student.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el estudiante.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AdminShell>
      <PageHeader title="Nuevo estudiante" />
      <Card className="mt-4 max-w-xl">
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div className="grid grid-cols-2 gap-4">
            <Field label="Nombres">
              <Input name="first_name" required />
            </Field>
            <Field label="Apellidos">
              <Input name="last_name" required />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Fecha de nacimiento">
              <Input name="birth_date" type="date" required />
            </Field>
            <Field label="Sexo">
              <Select name="sex" required defaultValue="">
                <option value="" disabled>
                  Seleccionar...
                </option>
                <option value="M">Masculino</option>
                <option value="F">Femenino</option>
              </Select>
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Tipo de documento" hint="Opcional para menores sin documento propio">
              <Select name="doc_type" defaultValue="">
                <option value="">Sin documento</option>
                <option value="RC">Registro civil</option>
                <option value="TI">Tarjeta de identidad</option>
                <option value="CC">Cédula de ciudadanía</option>
              </Select>
            </Field>
            <Field label="Número de documento">
              <Input name="doc_number" />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Ciudad">
              <Input name="city" />
            </Field>
            <Field label="EPS">
              <Input name="eps" />
            </Field>
          </div>

          {error && <Alert>{error}</Alert>}

          <div className="flex gap-3">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creando..." : "Crear estudiante"}
            </Button>
          </div>
        </form>
      </Card>
    </AdminShell>
  );
}
