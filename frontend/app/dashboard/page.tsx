"use strict";

import { useState } from "react";
import { api, clearSessionCookie } from "@/lib/api";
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

export default function DashboardPage() {
  const [user, setUser] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  const fetchUser = async () => {
    try {
      const res = await api.get("/auth/me");
      setUser(res.data);
    } catch {
      clearSessionCookie();
      router.push("/login");
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    clearSessionCookie();
    router.push("/login");
  };

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      {/* Header */}
      <header className="bg-[#FF6B6B] shadow-lg">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-[#FFD93D] rounded-2xl flex items-center justify-center shadow-lg">
              <span className="text-white font-bold text-xl">😊</span>
            </div>
            <h1 className="text-2xl font-bold text-white">Jardín Happy Face</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-white font-medium">{user?.first_name} {user?.last_name}</span>
            <span className="text-[#FFD93D] text-xs bg-white/20 px-2 py-1 rounded">
              Directora
            </span>
            <button
              onClick={handleLogout}
              className="bg-white/20 hover:bg-white/30 text-white px-4 py-2 rounded-lg transition-colors"
            >
              Salir
            </button>
          </div>
        </div>
      </header>

      {loading ? (
        <div className="flex min-h-[60vh] items-center justify-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#4ECDC4]"></div>
        </div>
      ) : (
        <div className="max-w-7xl mx-auto px-6 py-8">
          {/* Welcome */}
          <div className="mb-8">
            <h2 className="text-3xl font-bold text-[#2C3E50] mb-2">
              Bienvenida, {user?.first_name}
            </h2>
            <p className="text-[#6B7280]">
              Gestión de matrículas y boletines - Jardín Happy Face
            </p>
          </div>

          {/* Stats cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <StatCard title="Estudiantes Activos" value="24" icon="👶" color="#4ECDC4" />
            <StatCard title="Matrículas Pendientes" value="3" icon="📋" color="#FFD93D" />
            <StatCard title="Boletines del Periodo" value="12" icon="📄" color="#FF6B6B" />
          </div>

          {/* Actions grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            <ActionCard
              title="Nueva Matrícula"
              desc="Registrar un nuevo estudiante"
              icon="📝"
              onClick={() => router.push("/enrollment")}
              color="#4ECDC4"
            />
            <ActionCard
              title="Ver Estudiantes"
              desc="Listado de estudiantes matriculados"
              icon="👥"
              onClick={() => router.push("/students")}
              color="#FFD93D"
            />
            <ActionCard
              title="Boletines"
              desc="Ver y cargar boletines con notas"
              icon="📄"
              onClick={() => router.push("/reports")}
              color="#FF6B6B"
            />
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({ title, value, icon, color }: any) {
  return (
    <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
      <div className="flex justify-between items-start">
        <div>
          <span className="text-3xl font-bold">{icon}</span>
          <h3 className="text-lg font-bold text-[#2C3E50] mt-1">{value}</h3>
          <p className="text-sm text-[#6B7280] mt-2">{title}</p>
        </div>
        <div className="w-12 h-12 rounded-xl bg-[color:var(--color)] flex items-center justify-center" style={{ "--color": color }}>
          {icon}
        </div>
      </div>
    </div>
  );
}

function ActionCard({ title, desc, icon, onClick, color }: any) {
  return (
    <div
      onClick={onClick}
      className="bg-white rounded-2xl p-6 shadow-sm border-2 border-gray-100 hover:border-[#4ECDC4] hover:shadow-md transition-all cursor-pointer group"
    >
      <div className="w-14 h-14 rounded-2xl bg-[color:var(--color)] flex items-center justify-center text-2xl mb-4 group-hover:scale-110 transition-transform" style={{ "--color": color }}>
        {icon}
      </div>
      <h3 className="text-xl font-bold text-[#2C3E50] mb-2">{title}</h3>
      <p className="text-[#6B7280] text-sm">{desc}</p>
    </div>
  );
}