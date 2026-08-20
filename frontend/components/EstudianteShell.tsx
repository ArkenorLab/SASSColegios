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
  { href: "/estudiante", label: "Inicio" },
  { href: "/estudiante/mensajes", label: "Mensajes" },
  { href: "/estudiante/eventos", label: "Eventos" },
  { href: "/estudiante/galeria", label: "Galería" },
];

/**
 * Shell del portal Estudiante (Fase 38) — mismo patrón visual que
 * `PortalShell`, pero con su propio nav: un estudiante no tiene "hijos" ni
 * mensajería con Dirección (alcance acordado con el cliente en la Fase
 * 38), solo su propia matrícula/notas, eventos y galería de su curso —
 * la Fase 41 le agrega mensajería con los Docentes de sus cursos (nunca
 * con Dirección, `MessagingInbox` no le ofrece ese botón).
 */
export function EstudianteShell({ children }: { children: ReactNode }) {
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
    // No debería pasar nunca: EstudianteShell es solo para cuentas de
    // institución — un Super Admin de plataforma (Fase 33) cae en
    // /plataforma, nunca acá.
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
          <Link href="/estudiante">
            <Logo name={institution.name} logoUrl={institution.logo_url} primaryColor={institution.primary_color} />
          </Link>
          <nav className="flex items-center gap-4">
            {NAV_ITEMS.map((item) => {
              const active =
                item.href === "/estudiante" ? pathname === "/estudiante" : pathname.startsWith(item.href);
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
