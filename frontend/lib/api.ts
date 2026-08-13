export type CurrentUser = {
  id: number;
  email: string;
  role: string;
  must_change_password: boolean;
};

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

/**
 * Todas las llamadas usan rutas relativas ("/api/v1/...") a propósito: en
 * producción y en Docker Compose, NGINX enruta / (frontend) y /api/ (backend)
 * bajo el mismo origen (ver infra/nginx/nginx.conf), así la cookie de sesión
 * httpOnly siempre viaja same-origin — nunca hay que configurar CORS.
 */
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    // FastAPI serializa HTTPException como {"detail": "..."} por defecto —
    // no hay un exception handler propio que lo estandarice a otra forma
    // (ver API.md), así que este es el campo real, no "message".
    const message =
      (body && typeof body === "object" && "detail" in body && String(body.detail)) ||
      "Ocurrió un error inesperado.";
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export function login(email: string, password: string, rememberMe: boolean) {
  return request<CurrentUser>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password, remember_me: rememberMe }),
  });
}

export function logout() {
  return request<{ message: string }>("/api/v1/auth/logout", { method: "POST" });
}

export function fetchCurrentUser() {
  return request<CurrentUser>("/api/v1/auth/me");
}

/**
 * A dónde redirigir tras un login exitoso, según el rol — ver sección 4 del
 * requerimiento (RBAC): Director administra, Padre solo consulta a sus hijos.
 */
export function landingPathForRole(role: string): string {
  return role === "DIRECTOR" ? "/admin" : "/portal";
}
