"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Logo } from "@/components/Logo";
import { ApiError, signupInstitution, getInstitutionBranding } from "@/lib/api";

function slugify(value: string): string {
  return value
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 50);
}

export default function InstitutionSignupPage() {
  const [institutionName, setInstitutionName] = useState("");
  const [slug, setSlug] = useState("");
  const [slugEdited, setSlugEdited] = useState(false);
  const [slugStatus, setSlugStatus] = useState<"idle" | "checking" | "available" | "taken">("idle");
  const [institutionType, setInstitutionType] = useState<"GUARDERIA" | "COLEGIO">("GUARDERIA");
  const [directorEmail, setDirectorEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [sent, setSent] = useState<string | null>(null);

  function handleNameChange(value: string) {
    setInstitutionName(value);
    if (!slugEdited) setSlug(slugify(value));
  }

  useEffect(() => {
    const timeout = setTimeout(() => {
      if (!slug) {
        setSlugStatus("idle");
        return;
      }
      setSlugStatus("checking");
      getInstitutionBranding(slug)
        .then(() => setSlugStatus("taken"))
        .catch((err) => setSlugStatus(err instanceof ApiError && err.status === 404 ? "available" : "idle"));
    }, 350);
    return () => clearTimeout(timeout);
  }, [slug]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const response = await signupInstitution({
        institution_name: institutionName,
        slug,
        institution_type: institutionType,
        director_email: directorEmail,
      });
      setSent(response.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo registrar la institución.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-8 bg-gray-50 p-6">
      <Link href="/">
        <Logo size="lg" />
      </Link>

      <div className="flex w-full max-w-sm flex-col gap-4 rounded-lg border border-t-4 border-gray-100 border-t-brand-turquoise-500 bg-white p-8 shadow-md">
        <h1 className="text-xl font-semibold text-gray-900">Registra tu institución</h1>

        {sent ? (
          <>
            <p className="text-sm text-brand-turquoise-700">{sent}</p>
            <Link href="/activar-cuenta" className="text-sm font-medium text-brand-turquoise-600 hover:underline">
              Ir a activar la cuenta
            </Link>
          </>
        ) : (
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <label className="flex flex-col gap-1 text-sm text-gray-700">
              Nombre de la institución
              <input
                required
                value={institutionName}
                onChange={(e) => handleNameChange(e.target.value)}
                className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-brand-turquoise-500 focus:outline-none focus:ring-1 focus:ring-brand-turquoise-500"
              />
            </label>

            <label className="flex flex-col gap-1 text-sm text-gray-700">
              Identificador (aparece en tu enlace de acceso)
              <input
                required
                value={slug}
                onChange={(e) => {
                  setSlugEdited(true);
                  setSlug(slugify(e.target.value));
                }}
                className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-brand-turquoise-500 focus:outline-none focus:ring-1 focus:ring-brand-turquoise-500"
              />
              {slugStatus === "checking" && <span className="text-xs text-gray-500">Comprobando disponibilidad...</span>}
              {slugStatus === "available" && <span className="text-xs text-brand-turquoise-700">Disponible</span>}
              {slugStatus === "taken" && <span className="text-xs text-brand-red-600">Ese identificador ya está en uso.</span>}
            </label>

            <label className="flex flex-col gap-1 text-sm text-gray-700">
              Tipo de institución
              <select
                value={institutionType}
                onChange={(e) => setInstitutionType(e.target.value as "GUARDERIA" | "COLEGIO")}
                className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-brand-turquoise-500 focus:outline-none focus:ring-1 focus:ring-brand-turquoise-500"
              >
                <option value="GUARDERIA">Guardería</option>
                <option value="COLEGIO">Colegio</option>
              </select>
            </label>

            <label className="flex flex-col gap-1 text-sm text-gray-700">
              Correo del Director
              <input
                type="email"
                required
                value={directorEmail}
                onChange={(e) => setDirectorEmail(e.target.value)}
                className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-brand-turquoise-500 focus:outline-none focus:ring-1 focus:ring-brand-turquoise-500"
              />
            </label>

            {error && (
              <p role="alert" className="text-sm text-brand-red-600">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting || slugStatus === "taken"}
              className="rounded-md bg-brand-turquoise-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-turquoise-700 disabled:opacity-50"
            >
              {submitting ? "Registrando..." : "Registrar institución"}
            </button>

            <Link href="/login" className="text-center text-sm text-gray-600 hover:underline">
              Ya tengo una cuenta
            </Link>
          </form>
        )}
      </div>
    </main>
  );
}
