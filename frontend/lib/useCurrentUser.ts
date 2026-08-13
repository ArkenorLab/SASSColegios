"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { fetchCurrentUser, type CurrentUser } from "./api";

type State =
  | { status: "loading"; user: null }
  | { status: "ready"; user: CurrentUser }
  | { status: "unauthenticated"; user: null };

/**
 * Protege una página de cliente: si no hay sesión válida, redirige a
 * /login. Revalida siempre contra el backend (nunca contra un valor
 * cacheado en localStorage) — la misma sesión opaca en Redis que ya usa el
 * resto del sistema (ver ARCHITECTURE.md).
 */
export function useCurrentUser(): State {
  const router = useRouter();
  const [state, setState] = useState<State>({ status: "loading", user: null });

  useEffect(() => {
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
  }, [router]);

  return state;
}
