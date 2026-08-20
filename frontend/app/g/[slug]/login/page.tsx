"use client";

import { use, useEffect, useState, type CSSProperties, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Logo } from "@/components/Logo";
import {
  ApiError,
  getInstitutionBranding,
  landingPathForRole,
  login,
  type InstitutionBranding,
} from "@/lib/api";
import { fontFamilyCss } from "@/lib/fonts";
import { Spinner } from "@/components/ui";

export default function TenantLoginPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  const router = useRouter();
  const [branding, setBranding] = useState<InstitutionBranding | null | "not-found">(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    getInstitutionBranding(slug)
      .then(setBranding)
      .catch(() => setBranding("not-found"));
  }, [slug]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user = await login(email, password, rememberMe);
      if (user.must_change_password) {
        router.push("/cambiar-contrasena?forced=1");
        return;
      }
      router.push(landingPathForRole(user.role));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo conectar con el servidor.");
    } finally {
      setSubmitting(false);
    }
  }

  if (branding === null) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner className="h-8 w-8 text-brand-turquoise-600" />
      </div>
    );
  }

  if (branding === "not-found") {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center gap-4 bg-gray-50 p-6 text-center">
        <Logo size="lg" />
        <p className="text-sm text-brand-red-600">No encontramos ninguna institución con ese enlace.</p>
        <Link href="/login" className="text-sm text-brand-turquoise-600 hover:underline">
          Ir al login general
        </Link>
      </main>
    );
  }

  const tenantStyle = {
    "--tenant-primary": branding.primary_color || undefined,
    fontFamily: fontFamilyCss(branding.font_family),
  } as CSSProperties;

  return (
    <main
      className="flex min-h-screen flex-col items-center justify-center gap-8 bg-gray-50 p-6"
      style={tenantStyle}
    >
      <Logo size="lg" name={branding.name} logoUrl={branding.logo_url} primaryColor={branding.primary_color} />

      <form
        onSubmit={handleSubmit}
        className="flex w-full max-w-sm flex-col gap-4 rounded-lg border border-t-4 border-gray-100 bg-white p-8 shadow-md"
        style={{ borderTopColor: "var(--tenant-primary)" }}
      >
        <h1 className="text-xl font-semibold text-gray-900">Iniciar sesión</h1>

        <label className="flex flex-col gap-1 text-sm text-gray-700">
          Correo electrónico
          <input
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-[var(--tenant-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--tenant-primary)]"
          />
        </label>

        <label className="flex flex-col gap-1 text-sm text-gray-700">
          Contraseña
          <input
            type="password"
            required
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-[var(--tenant-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--tenant-primary)]"
          />
        </label>

        <label className="flex items-center gap-2 text-sm text-gray-700">
          <input type="checkbox" checked={rememberMe} onChange={(event) => setRememberMe(event.target.checked)} />
          Recordarme en este dispositivo
        </label>

        {error && (
          <p role="alert" className="text-sm text-brand-red-600">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="rounded-md bg-[var(--tenant-primary)] px-4 py-2 text-sm font-medium text-white transition hover:bg-[color-mix(in_srgb,var(--tenant-primary)_85%,black)] disabled:opacity-50"
        >
          {submitting ? "Ingresando..." : "Ingresar"}
        </button>

        <Link href="/recuperar-contrasena" className="text-center text-sm text-gray-600 hover:underline">
          ¿Olvidaste tu contraseña?
        </Link>
      </form>
    </main>
  );
}
