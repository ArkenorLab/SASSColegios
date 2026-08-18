"use client";

import { useState, type FormEvent } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Logo } from "@/components/Logo";
import { Alert, Button, Card, Field, Input, PageHeader, Spinner } from "@/components/ui";
import { ApiError, updateInstitutionBranding, type InstitutionBranding } from "@/lib/api";
import { useCurrentUser } from "@/lib/useCurrentUser";

const HEX_COLOR_PATTERN = /^#[0-9a-fA-F]{6}$/;

type FormState = {
  logoUrl: string;
  primaryColor: string;
  accentColor: string;
};

function validate(form: FormState): string | null {
  if (form.logoUrl && !/^https?:\/\//.test(form.logoUrl)) {
    return "El logo debe ser una URL http:// o https://.";
  }
  if (form.primaryColor && !HEX_COLOR_PATTERN.test(form.primaryColor)) {
    return "El color primario debe ser un hex de 6 dígitos, ej. #148B83.";
  }
  if (form.accentColor && !HEX_COLOR_PATTERN.test(form.accentColor)) {
    return "El color de acento debe ser un hex de 6 dígitos, ej. #FFC93C.";
  }
  return null;
}

export default function MarcaPage() {
  const state = useCurrentUser();

  if (state.status !== "ready") {
    return (
      <AdminShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-6 w-6 text-brand-turquoise-600" />
        </div>
      </AdminShell>
    );
  }

  return <BrandingForm institution={state.user.institution} />;
}

function BrandingForm({ institution }: { institution: InstitutionBranding }) {
  const [form, setForm] = useState<FormState>({
    logoUrl: institution.logo_url ?? "",
    primaryColor: institution.primary_color ?? "",
    accentColor: institution.accent_color ?? "",
  });
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSuccess(false);
    const validationError = validate(form);
    if (validationError) {
      setError(validationError);
      return;
    }
    setSubmitting(true);
    try {
      await updateInstitutionBranding({
        logo_url: form.logoUrl || null,
        primary_color: form.primaryColor || null,
        accent_color: form.accentColor || null,
      });
      setSuccess(true);
      // AdminShell ya está montado con la marca vieja — recargar es la
      // forma más simple de que el sidebar y el resto de pantallas la
      // vean sin sumar un mecanismo de estado compartido para un cambio
      // tan poco frecuente.
      window.location.reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo actualizar la marca.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AdminShell>
      <PageHeader
        title="Marca de la institución"
        description="Logo y colores que ven tus usuarios en el panel, el portal de acudientes y la pantalla de inicio de sesión."
      />

      <div className="mt-4 grid gap-6 lg:grid-cols-[2fr_1fr]">
        <Card>
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <Field label="URL del logo" hint="Debe ser una imagen accesible públicamente (http:// o https://). Déjalo vacío para volver a la insignia por defecto.">
              <Input
                type="url"
                placeholder="https://..."
                value={form.logoUrl}
                onChange={(e) => setForm({ ...form, logoUrl: e.target.value })}
              />
            </Field>

            <Field label="Color primario" hint="Fondo del panel, botones principales. Hex de 6 dígitos, ej. #148B83.">
              <div className="flex items-center gap-2">
                <input
                  type="color"
                  value={form.primaryColor || "#148B83"}
                  onChange={(e) => setForm({ ...form, primaryColor: e.target.value })}
                  className="h-9 w-12 shrink-0 rounded border border-gray-300"
                  aria-label="Selector de color primario"
                />
                <Input
                  value={form.primaryColor}
                  placeholder="#148B83"
                  onChange={(e) => setForm({ ...form, primaryColor: e.target.value })}
                />
              </div>
            </Field>

            <Field label="Color de acento" hint="Resalta el ítem activo del menú cuando el color primario ya ocupa el fondo. Hex de 6 dígitos, ej. #FFC93C.">
              <div className="flex items-center gap-2">
                <input
                  type="color"
                  value={form.accentColor || "#FFC93C"}
                  onChange={(e) => setForm({ ...form, accentColor: e.target.value })}
                  className="h-9 w-12 shrink-0 rounded border border-gray-300"
                  aria-label="Selector de color de acento"
                />
                <Input
                  value={form.accentColor}
                  placeholder="#FFC93C"
                  onChange={(e) => setForm({ ...form, accentColor: e.target.value })}
                />
              </div>
            </Field>

            {error && <Alert>{error}</Alert>}
            {success && <Alert variant="success">Marca actualizada. Recargando...</Alert>}

            <Button type="submit" disabled={submitting} className="self-start">
              {submitting ? "Guardando..." : "Guardar marca"}
            </Button>
          </form>
        </Card>

        <Card>
          <h2 className="mb-3 text-sm font-medium text-gray-600">Vista previa</h2>
          <div className="flex flex-col gap-4">
            <Logo name={institution.name} logoUrl={form.logoUrl || null} primaryColor={form.primaryColor || null} />
            <div
              className="rounded-md px-3 py-2 text-sm font-medium text-white"
              style={{ backgroundColor: form.primaryColor || "#0f766e" }}
            >
              Fondo del panel (color primario)
            </div>
            <div
              className="rounded-md px-3 py-2 text-sm font-medium text-white"
              style={{ backgroundColor: form.accentColor || "#eab308" }}
            >
              Ítem activo del menú (color de acento)
            </div>
          </div>
        </Card>
      </div>
    </AdminShell>
  );
}
