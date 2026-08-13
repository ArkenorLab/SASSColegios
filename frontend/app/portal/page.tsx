"use client";

import { useRouter } from "next/navigation";
import { logout } from "@/lib/api";
import { useCurrentUser } from "@/lib/useCurrentUser";

export default function PortalPage() {
  const router = useRouter();
  const state = useCurrentUser();

  if (state.status !== "ready") {
    return null;
  }

  async function handleLogout() {
    await logout();
    router.push("/login");
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-2xl font-semibold text-gray-900">
        Bienvenido, {state.user.email}
      </h1>
      <p className="text-gray-600">
        El portal de acudientes (hijos vinculados, matrícula, estado de
        cuenta y boletines) se construye por módulo en las siguientes fases
        de UI — hoy toda esa funcionalidad ya existe y está probada en la
        API, con la protección anti-IDOR que garantiza que solo verá a sus
        propios hijos.
      </p>
      <button
        onClick={handleLogout}
        className="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-100"
      >
        Cerrar sesión
      </button>
    </main>
  );
}
