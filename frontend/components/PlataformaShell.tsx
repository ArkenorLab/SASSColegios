"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { Logo } from "@/components/Logo";
import { logout } from "@/lib/api";
import { useCurrentUser } from "@/lib/useCurrentUser";
import { Spinner } from "@/components/ui";

const NAV_ITEMS = [
  { href: "/plataforma", label: "Instituciones" },
  { href: "/plataforma/auditoria", label: "Auditoría" },
];

/**
 * Shell del Super Admin de plataforma (Fase 33) — mismo patrón que
 * `AdminShell`/`PortalShell`, pero sin marca de ninguna institución: un
 * Super Admin no pertenece a ninguna (`state.user.institution` siempre
 * `null` acá), así que el sidebar usa el turquí de siempre, sin
 * personalización posible.
 */
export function PlataformaShell({ children }: { children: ReactNode }) {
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
    <div className="flex min-h-screen">
      <aside className="flex w-60 flex-col border-r border-gray-200 bg-brand-turquoise-900 text-white">
        <div className="px-5 py-5">
          <Logo dark size="sm" name="Plataforma" />
        </div>
        <nav className="flex-1 space-y-1 px-3">
          {NAV_ITEMS.map((item) => {
            const active =
              item.href === "/plataforma" ? pathname === "/plataforma" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`block rounded-md px-3 py-2 text-sm font-medium transition ${
                  active ? "bg-brand-yellow-500 text-brand-turquoise-900" : "text-white/90 hover:bg-brand-turquoise-700"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="border-t border-white/20 px-5 py-4 text-sm">
          <p className="truncate text-white/80">{state.user.email}</p>
          <button onClick={handleLogout} className="mt-2 text-white/90 underline hover:text-white">
            Cerrar sesión
          </button>
        </div>
      </aside>
      <main className="flex-1 bg-gray-50 p-6">
        <div className="mx-auto max-w-5xl">{children}</div>
      </main>
    </div>
  );
}
