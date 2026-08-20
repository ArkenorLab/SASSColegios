"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { CSSProperties, ReactNode } from "react";
import { Logo } from "@/components/Logo";
import { NotificationBell } from "@/components/NotificationBell";
import { logout } from "@/lib/api";
import { fontFamilyCss } from "@/lib/fonts";
import { useCurrentUser } from "@/lib/useCurrentUser";
import { Spinner } from "@/components/ui";

const NAV_ITEMS = [
  { href: "/docente", label: "Mis cursos" },
  { href: "/docente/mensajes", label: "Mensajes" },
];

/**
 * Shell del portal Docente (Fase 34) — mismo patrón visual que
 * `PortalShell` (header horizontal, no sidebar como `AdminShell`): un
 * Docente no administra la institución, solo consulta sus propias
 * asignaciones, carga notas, y (Fase 41) mensajea a Dirección/acudientes/
 * estudiantes de sus cursos.
 */
export function DocenteShell({ children }: { children: ReactNode }) {
  const state = useCurrentUser();
  const pathname = usePathname();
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
            {NAV_ITEMS.map((item) => {
              const active = item.href === "/docente" ? pathname === "/docente" : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                    active
                      ? institution.primary_color
                        ? "text-white"
                        : "bg-brand-turquoise-600 text-white"
                      : "text-gray-700 hover:bg-brand-turquoise-50"
                  }`}
                  style={active && institution.primary_color ? { backgroundColor: institution.primary_color } : undefined}
                >
                  {item.label}
                </Link>
              );
            })}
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
