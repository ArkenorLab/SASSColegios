import axios, { AxiosInstance } from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api: AxiosInstance = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: { "Content-Type": "application/json" },
});

// Helper para obtener el token de sesión desde cookies (lado cliente)
export function getSessionCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|; )session_token=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export function setSessionCookie(token: string) {
  if (typeof document === "undefined") return;
  document.cookie = `session_token=${token}; path=/; SameSite=Lax; max-age=604800`;
}

export function clearSessionCookie() {
  if (typeof document === "undefined") return;
  document.cookie = "session_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT";
}

api.interceptors.request.use((config) => {
  const token = getSessionCookie();
  if (token) {
    // El token se envía como cookie httpOnly, no como header
    config.withCredentials = true;
  }
  return config;
});