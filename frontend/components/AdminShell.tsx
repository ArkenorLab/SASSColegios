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
  { href: "/admin", label: "Dashboard" },
  { href: "/admin/estudiantes", label: "Estudiantes" },
  { href: "/admin/acudientes", label: "Acudientes" },
  { href: "/admin/academico", label: "Académico" },
  { href: "/admin/materias", label: "Materias" },
  { href: "/admin/matriculas", label: "Matrículas" },
  { href: "/admin/cartera", label: "Cartera" },
  { href: "/admin/boletines", label: "Boletines" },
  { href: "/admin/certificados", label: "Certificados" },
  { href: "/admin/eventos", label: "Eventos" },
  { href: "/admin/mensajeria", label: "Mensajería" },
  { href: "/admin/galeria", label: "Galería" },
  { href: "/admin/usuarios", label: "Usuarios" },
  { href: "/admin/roles", label: "Roles" },
  { href: "/admin/auditoria", label: "Auditoría" },
  { href: "/admin/marca", label: "Marca" },
  { href: "/admin/configuracion", label: "Configuración" },
];

export function AdminShell({ children }: { children: ReactNode }) {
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
    // No debería pasar nunca: AdminShell es solo para cuentas de
    // institución (Director/Docente) — un Super Admin de plataforma
    // (Fase 33, sin institución) cae en /plataforma, nunca acá.
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner className="h-8 w-8 text-brand-turquoise-600" />
      </div>
    );
  }

  return (
    <div
      className="flex min-h-screen"
      style={
        {
          "--tenant-primary": institution.primary_color || undefined,
          "--tenant-accent": institution.accent_color || undefined,
          fontFamily: fontFamilyCss(institution.font_family),
        } as CSSProperties
      }
    >
      <aside
        className={`flex w-60 flex-col border-r border-gray-200 text-white ${
          institution.primary_color ? "" : "bg-brand-turquoise-700"
        }`}
        style={institution.primary_color ? { backgroundColor: institution.primary_color } : undefined}
      >
        <div className="flex items-center justify-between px-5 py-5">
          {/* Sin `primaryColor` a propósito: la insignia ya contrasta
              (amarillo) contra el fondo turquí por defecto — si el fondo
              del sidebar de abajo pasa a ser el color del tenant, pintar
              la insignia del mismo color la dejaría invisible. */}
          <Logo dark size="sm" name={institution.name} logoUrl={institution.logo_url} />
          <NotificationBell dark />
        </div>
        <nav className="flex-1 space-y-1 px-3">
          {NAV_ITEMS.map((item) => {
            const active = item.href === "/admin" ? pathname === "/admin" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`block rounded-md px-3 py-2 text-sm font-medium transition ${
                  active
                    ? institution.accent_color
                      ? "text-white"
                      : "bg-brand-yellow-500 text-brand-turquoise-900"
                    : "text-white/90 hover:bg-brand-turquoise-600"
                }`}
                style={active && institution.accent_color ? { backgroundColor: institution.accent_color } : undefined}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="border-t border-white/20 px-5 py-4 text-sm">
          <p className="truncate text-white/80">{state.user.email}</p>
          <Link href="/cambiar-contrasena" className="mt-2 block text-white/90 underline hover:text-white">
            Cambiar contraseña
          </Link>
          <button onClick={handleLogout} className="mt-2 text-white/90 underline hover:text-white">
            Cerrar sesión
          </button>
        </div>
      </aside>
      <main className="flex-1 bg-gray-50 p-6">
        <div className="mx-auto max-w-6xl">{children}</div>
      </main>
    </div>
  );
}
