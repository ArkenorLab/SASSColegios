"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Button, Card, Field, Input, PageHeader, Select } from "@/components/ui";
import { ApiError, createGuardian } from "@/lib/api";

export default function NewGuardianPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    const form = new FormData(event.currentTarget);
    try {
      const guardian = await createGuardian({
        first_name: String(form.get("first_name")),
        last_name: String(form.get("last_name")),
        doc_type: String(form.get("doc_type")),
        doc_number: String(form.get("doc_number")),
        phone: (form.get("phone") as string) || null,
        email: (form.get("email") as string) || null,
      });
      router.push(`/admin/acudientes/${guardian.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el acudiente.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AdminShell>
      <PageHeader title="Nuevo acudiente" />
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
            <Field label="Tipo de documento">
              <Select name="doc_type" defaultValue="CC" required>
                <option value="CC">Cédula de ciudadanía</option>
                <option value="CE">Cédula de extranjería</option>
                <option value="PA">Pasaporte</option>
              </Select>
            </Field>
            <Field label="Número de documento">
              <Input name="doc_number" required />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Teléfono">
              <Input name="phone" />
            </Field>
            <Field label="Correo electrónico" hint="Necesario para activar su cuenta del portal">
              <Input name="email" type="email" />
            </Field>
          </div>

          {error && <Alert>{error}</Alert>}

          <div className="flex gap-3">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creando..." : "Crear acudiente"}
            </Button>
          </div>
        </form>
      </Card>
    </AdminShell>
  );
}
