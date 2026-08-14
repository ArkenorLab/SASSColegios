"use client";

import { Suspense, useState, type FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { ApiError, resetPassword } from "@/lib/api";

function ResetPasswordForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [token, setToken] = useState(searchParams.get("token") ?? "");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (password !== confirmPassword) {
      setError("Las contraseñas no coinciden.");
      return;
    }
    setSubmitting(true);
    try {
      const response = await resetPassword(token.trim(), password);
      router.push(`/login?notice=${encodeURIComponent(response.message)}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo restablecer la contraseña.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-8 p-6">
      <Link href="/" className="text-lg font-semibold text-gray-900">
        Happy Face
      </Link>

      <form
        onSubmit={handleSubmit}
        className="flex w-full max-w-sm flex-col gap-4 rounded-lg border border-gray-100 p-6 shadow-sm"
      >
        <h1 className="text-xl font-semibold text-gray-900">Restablecer contraseña</h1>
        <p className="text-sm text-gray-600">
          Pega el enlace de recuperación que te enviamos y define tu nueva contraseña.
        </p>

        <label className="flex flex-col gap-1 text-sm text-gray-700">
          Token de recuperación
          <input
            required
            value={token}
            onChange={(e) => setToken(e.target.value)}
            className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900"
          />
        </label>

        <label className="flex flex-col gap-1 text-sm text-gray-700">
          Nueva contraseña
          <input
            type="password"
            required
            minLength={10}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900"
          />
        </label>

        <label className="flex flex-col gap-1 text-sm text-gray-700">
          Confirmar contraseña
          <input
            type="password"
            required
            minLength={10}
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900"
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
          {submitting ? "Restableciendo..." : "Restablecer contraseña"}
        </button>
      </form>
    </main>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense>
      <ResetPasswordForm />
    </Suspense>
  );
}
