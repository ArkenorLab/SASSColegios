"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { logout } from "@/lib/api";
import { useCurrentUser } from "@/lib/useCurrentUser";
import { Spinner } from "@/components/ui";

const NAV_ITEMS = [
  { href: "/portal", label: "Mis hijos" },
  { href: "/portal/mensajes", label: "Mensajes" },
  { href: "/portal/eventos", label: "Eventos" },
  { href: "/portal/galeria", label: "Galería" },
];

export function PortalShell({ children }: { children: ReactNode }) {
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

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <Link href="/portal" className="text-lg font-bold text-brand-turquoise-700">
            Happy Face
          </Link>
          <nav className="flex items-center gap-4">
            {NAV_ITEMS.map((item) => {
              const active = item.href === "/portal" ? pathname === "/portal" : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                    active
                      ? "bg-brand-turquoise-600 text-white"
                      : "text-gray-700 hover:bg-brand-turquoise-50"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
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
