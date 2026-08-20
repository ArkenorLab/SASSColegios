"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type { CSSProperties, ReactNode } from "react";
import { Logo } from "@/components/Logo";
import { NotificationBell } from "@/components/NotificationBell";
import { logout } from "@/lib/api";
import { fontFamilyCss } from "@/lib/fonts";
import { useCurrentUser } from "@/lib/useCurrentUser";
import { Spinner } from "@/components/ui";

/**
 * Shell del portal Docente (Fase 34) — una sola pantalla por ahora ("Mis
 * cursos"), mismo patrón visual que `PortalShell` (header horizontal, no
 * sidebar como `AdminShell`): un Docente no administra la institución,
 * solo consulta sus propias asignaciones y carga notas.
 */
export function DocenteShell({ children }: { children: ReactNode }) {
  const state = useCurrentUser();
  const router = useRouter();

  if (state.status !== "ready") {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner className="h-8 w-8 text-brand-turquoise-600" />
      </div>
    );
  }

  async function handleLogout() {
    await logout();
    router.push("/login");
  }

  const { institution } = state.user;

  if (!institution) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner className="h-8 w-8 text-brand-turquoise-600" />
      </div>
    );
  }

  return (
    <div
      className="min-h-screen bg-gray-50"
      style={
        {
          "--tenant-primary": institution.primary_color || undefined,
          "--tenant-accent": institution.accent_color || undefined,
          fontFamily: fontFamilyCss(institution.font_family),
        } as CSSProperties
      }
    >
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <Link href="/docente">
            <Logo name={institution.name} logoUrl={institution.logo_url} primaryColor={institution.primary_color} />
          </Link>
          <nav className="flex items-center gap-4">
            <NotificationBell />
            <span className="hidden text-sm text-gray-500 sm:inline">{state.user.email}</span>
            <Link
              href="/cambiar-contrasena"
              className="text-sm font-medium text-gray-700 hover:text-brand-turquoise-700"
            >
              Cambiar contraseña
            </Link>
            <button
              onClick={handleLogout}
              className="text-sm font-medium text-brand-red-600 hover:text-brand-red-700"
            >
              Cerrar sesión
            </button>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-6">{children}</main>
    </div>
  );
}
