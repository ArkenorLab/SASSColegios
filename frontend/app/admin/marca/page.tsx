"use client";

import { useState, type ChangeEvent, type FormEvent } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Logo } from "@/components/Logo";
import { Alert, Button, Card, Field, Input, PageHeader, Select, Spinner } from "@/components/ui";
import {
  ApiError,
  updateInstitutionBranding,
  uploadInstitutionLogo,
  type InstitutionBranding,
  type InstitutionBrandingUpdate,
} from "@/lib/api";
import { FONT_OPTIONS, fontFamilyCss } from "@/lib/fonts";
import { useCurrentUser } from "@/lib/useCurrentUser";

const HEX_COLOR_PATTERN = /^#[0-9a-fA-F]{6}$/;

// `logo_url` puede ser una URL firmada interna (Fase 29, logo subido de
// verdad) en vez de una URL externa pegada a mano — mostrar ese token en
// el campo de texto sería confuso y, peor, guardarlo de vuelta tal cual
// (ej. al tocar solo un color) borraría el logo subido por accidente.
const UPLOADED_LOGO_URL_PREFIX = "/api/v1/institutions/logo/download/";

type FormState = {
  logoUrl: string;
  primaryColor: string;
  accentColor: string;
  fontFamily: string;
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

  if (state.status !== "ready" || !state.user.institution) {
    // `!state.user.institution` no debería pasar nunca acá (esta pantalla
    // es solo para Director, siempre con institución) — un Super Admin de
    // plataforma (Fase 33) cae en /plataforma, nunca en /admin/marca.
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
  const hasUploadedLogo = institution.logo_url?.startsWith(UPLOADED_LOGO_URL_PREFIX) ?? false;
  const [form, setForm] = useState<FormState>({
    logoUrl: hasUploadedLogo ? "" : (institution.logo_url ?? ""),
    primaryColor: institution.primary_color ?? "",
    accentColor: institution.accent_color ?? "",
    fontFamily: institution.font_family ?? "",
  });
  // Solo se manda `logo_url` en el PATCH si el Director tocó ese campo a
  // propósito — si no, guardar nada más que un color no debe pisar (y
  // borrar) un logo subido, ver `UPLOADED_LOGO_URL_PREFIX` arriba.
  const [logoUrlTouched, setLogoUrlTouched] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [uploading, setUploading] = useState(false);

  async function handleLogoFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setError(null);
    setSuccess(false);
    setUploading(true);
    try {
      await uploadInstitutionLogo(file);
      setSuccess(true);
      // Mismo motivo que en handleSubmit: recargar es la forma más simple
      // de que el sidebar ya montado vea el logo nuevo.
      window.location.reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo subir el logo.");
    } finally {
      setUploading(false);
    }
  }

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
      const payload: InstitutionBrandingUpdate = {
        primary_color: form.primaryColor || null,
        accent_color: form.accentColor || null,
        font_family: form.fontFamily || null,
      };
      if (logoUrlTouched) {
        payload.logo_url = form.logoUrl || null;
      }
      await updateInstitutionBranding(payload);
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
            <Field label="Logo" hint="Subí un archivo JPG/PNG (hasta 2MB) o pegá la URL de una imagen ya publicada en otro lado. Subir un archivo reemplaza la URL pegada, y viceversa.">
              <div className="flex flex-col gap-2">
                <input
                  type="file"
                  accept="image/png,image/jpeg"
                  onChange={handleLogoFileChange}
                  disabled={uploading}
                  className="text-sm text-gray-700 file:mr-3 file:rounded-md file:border-0 file:bg-brand-turquoise-50 file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-brand-turquoise-700 hover:file:bg-brand-turquoise-100"
                />
                {uploading && <p className="text-xs text-gray-500">Subiendo...</p>}
                <Input
                  type="url"
                  placeholder="o pegá una URL: https://..."
                  value={form.logoUrl}
                  onChange={(e) => {
                    setLogoUrlTouched(true);
                    setForm({ ...form, logoUrl: e.target.value });
                  }}
                />
              </div>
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

            <Field label="Tipografía" hint="Se aplica en el panel, el portal de acudientes y la pantalla de inicio de sesión.">
              <Select
                value={form.fontFamily}
                onChange={(e) => setForm({ ...form, fontFamily: e.target.value })}
              >
                <option value="">Predeterminada (Happy Face)</option>
                {FONT_OPTIONS.map((f) => (
                  <option key={f.key} value={f.key}>
                    {f.label}
                  </option>
                ))}
              </Select>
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
            <Logo
              name={institution.name}
              logoUrl={logoUrlTouched ? form.logoUrl || null : (institution.logo_url ?? null)}
              primaryColor={form.primaryColor || null}
            />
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
            <div
              className="rounded-md border border-gray-200 px-3 py-2 text-sm text-gray-800"
              style={{ fontFamily: fontFamilyCss(form.fontFamily || null) }}
            >
              Así se ve la tipografía elegida.
            </div>
          </div>
        </Card>
      </div>
    </AdminShell>
  );
}
