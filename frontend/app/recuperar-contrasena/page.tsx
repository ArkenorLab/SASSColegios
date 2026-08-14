"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { Logo } from "@/components/Logo";
import { ApiError, forgotPassword } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [sent, setSent] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const response = await forgotPassword(email);
      // Siempre se muestra el mismo mensaje genérico que devuelve el
      // backend, exista o no el correo — nunca revelar aquí lo que el
      // backend ya se cuida de no revelar.
      setSent(response.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo procesar la solicitud.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-8 bg-gray-50 p-6">
      <Link href="/">
        <Logo size="lg" />
      </Link>

      <div className="flex w-full max-w-sm flex-col gap-4 rounded-lg border border-t-4 border-gray-100 border-t-brand-turquoise-500 bg-white p-8 shadow-md">
        <h1 className="text-xl font-semibold text-gray-900">Recuperar contraseña</h1>

        {sent ? (
          <>
            <p className="text-sm text-brand-turquoise-700">{sent}</p>
            <Link href="/login" className="text-sm font-medium text-brand-turquoise-600 hover:underline">
              Volver a iniciar sesión
            </Link>
          </>
        ) : (
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <p className="text-sm text-gray-600">
              Escribe tu correo y, si tiene una cuenta asociada, te enviaremos instrucciones para
              restablecer tu contraseña.
            </p>

            <label className="flex flex-col gap-1 text-sm text-gray-700">
              Correo electrónico
              <input
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-brand-turquoise-500 focus:outline-none focus:ring-1 focus:ring-brand-turquoise-500"
              />
            </label>

            {error && (
              <p role="alert" className="text-sm text-brand-red-600">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="rounded-md bg-brand-turquoise-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-turquoise-700 disabled:opacity-50"
            >
              {submitting ? "Enviando..." : "Enviar instrucciones"}
            </button>

            <Link href="/login" className="text-center text-sm text-gray-600 hover:underline">
              Volver a iniciar sesión
            </Link>
          </form>
        )}
      </div>
    </main>
  );
}
