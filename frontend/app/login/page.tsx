"use strict";

import { useState } from "react";
import { api, setSessionCookie } from "@/lib/api";
import Link from "next/link";
import { useRouter } from "next/navigation";

const COLORS = {
  yellow: "#FFD93D",
  yellowDark: "#F5B800",
  red: "#FF6B6B",
  redDark: "#E54B4B",
  teal: "#4ECDC4",
  tealDark: "#45B7AA",
  dark: "#2C3E50",
  light: "#F7F9FC",
};

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.post("/auth/login", { email, password });
      const { session_token } = res.data;
      setSessionCookie(session_token);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Credenciales inválidas");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-[#FFD93D] to-[#F5B800] flex items-center justify-center p-4">
      {/* Decoración circular izquierda */}
      <div className="absolute top-20 left-10 w-32 h-32 bg-[#FF6B6B] rounded-full opacity-60 blur-3xl" />
      <div className="absolute bottom-20 right-20 w-48 h-48 bg-[#4ECDC4] rounded-full opacity-60 blur-3xl" />

      <div className="relative z-10 w-full max-w-md bg-white rounded-3xl p-8 shadow-2xl border-4 border-[#FF6B6B]">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="flex justify-center items-center gap-2 mb-2">
            <div className="w-12 h-12 bg-[#FF6B6B] rounded-2xl flex items-center justify-center shadow-lg">
              <span className="text-white font-bold text-2xl">😊</span>
            </div>
          </div>
          <h1 className="text-3xl font-bold text-[#2C3E50] tracking-tight">
            Jardín Happy Face
          </h1>
          <p className="text-[#E54B4B] font-semibold text-sm mt-1">
            Sistema de Gestión Escolar
          </p>
        </div>

        {error && (
          <div className="mb-6 p-3 bg-[#FFE5E5] border border-[#FF6B6B] rounded-xl text-[#E54B4B] text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-5">
          <div>
            <label className="block text-sm font-medium text-[#2C3E50] mb-1">
              Correo electrónico
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none transition-all"
              placeholder="directora@jardinhappyface.com"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#2C3E50] mb-1">
              Contraseña
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none transition-all"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-[#4ECDC4] hover:bg-[#45B7AA] text-white font-bold py-3.5 rounded-xl transition-all shadow-lg active:scale-95"
          >
            {loading ? "Ingresando..." : "Ingresar como Directora"}
          </button>
        </form>

        <div className="mt-8 pt-4 border-t border-gray-100 text-center">
          <p className="text-sm text-[#6B7280]">
            Usuario: directora@jardinhappyface.com<br />
            Contraseña: Director2024!
          </p>
        </div>
      </div>
    </div>
  );
}