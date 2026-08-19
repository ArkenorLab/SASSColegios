"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { fetchCurrentUser, type CurrentUser } from "./api";

type State =
  | { status: "loading"; user: null }
  | { status: "ready"; user: CurrentUser }
  | { status: "unauthenticated"; user: null };

const CurrentUserContext = createContext<State | undefined>(undefined);

function useFetchCurrentUser(enabled: boolean): State {
  const router = useRouter();
  const [state, setState] = useState<State>({ status: "loading", user: null });

  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;
    fetchCurrentUser()
      .then((user) => {
        if (!cancelled) setState({ status: "ready", user });
      })
      .catch(() => {
        if (!cancelled) {
          setState({ status: "unauthenticated", user: null });
          router.replace("/login");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [enabled, router]);

  return state;
}

/**
 * Envuelve las rutas `/admin` y `/portal` (ver `app/admin/layout.tsx` y
 * `app/portal/layout.tsx`) con una sola llamada real a
 * `GET /api/v1/auth/me` por carga de página — antes, `AdminShell`/
 * `PortalShell` y cada página que también usa `useCurrentUser()` (ej.
 * `/admin/marca`, `/admin/mensajeria/{id}`, `/portal/mensajes`) hacían
 * cada una su propio fetch redundante (pendiente documentado desde la
 * Fase 18). Revalida siempre contra el backend, nunca contra un valor
 * cacheado en localStorage — la misma sesión opaca en Redis que ya usa
 * el resto del sistema (ver ARCHITECTURE.md).
 */
export function CurrentUserProvider({ children }: { children: ReactNode }) {
  const state = useFetchCurrentUser(true);
  return <CurrentUserContext.Provider value={state}>{children}</CurrentUserContext.Provider>;
}

/**
 * Protege una página de cliente: si no hay sesión válida, redirige a
 * /login. Si un `CurrentUserProvider` ancestro ya está resolviendo la
 * sesión (rutas `/admin`/`/portal`), reusa ese resultado sin fetch
 * propio. Fuera de esos dos árboles (ej. `/cambiar-contrasena`,
 * alcanzable tanto por Director como por Acudiente) sigue funcionando
 * igual que siempre: sin un provider ancestro, hace su propio fetch.
 */
export function useCurrentUser(): State {
  const context = useContext(CurrentUserContext);
  const standalone = useFetchCurrentUser(context === undefined);
  return context ?? standalone;
}
