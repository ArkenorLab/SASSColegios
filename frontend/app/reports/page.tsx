"use strict";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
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

const DEFAULT_SUBJECTS = [
  "Matemáticas",
  "Español",
  "Ciencias",
  "Estudios Sociales",
  "Inglés",
  "Arte",
  "Educación Física",
  "Música",
];

export default function ReportsPage() {
  const [students, setStudents] = useState<any[]>([]);
  const [reports, setReports] = useState<any[]>([]);
  const [selectedStudent, setSelectedStudent] = useState<number | null>(null);
  const [grades, setGrades] = useState<{ subject: string; grade: string; observation: string }[]>(
    DEFAULT_SUBJECTS.map((s) => ({ subject: s, grade: "", observation: "" }))
  );
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [viewMode, setViewMode] = useState<"input" | "view">("input");
  const [currentReport, setCurrentReport] = useState<any>(null);
  const router = useRouter();

  useEffect(() => {
    fetchStudents();
    fetchReports();
  }, []);

  const fetchStudents = async () => {
    try {
      const res = await api.get("/students");
      setStudents(res.data);
    } catch (err: any) {
      console.error("Error fetching students", err);
    }
  };

  const fetchReports = async () => {
    try {
      const res = await api.get("/reports");
      setReports(res.data.items);
    } catch (err: any) {
      console.error("Error fetching reports", err);
    }
  };

  const handleSaveReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      if (!selectedStudent) {
        setError("Selecciona un estudiante");
        return;
      }

      const gradesData = grades
        .filter((g) => g.grade.trim() !== "")
        .map((g) => ({
          subject_name: g.subject,
          grade: parseFloat(g.grade),
          observation: g.observation,
        }));

      const today = new Date().toISOString().split("T")[0];

      await api.post("/reports", {
        student_id: selectedStudent,
        academic_period_id: 1, // Periodo 1
        file_name: `Boletín_${today}.pdf`,
        grades: gradesData,
      });

      setSuccess("¡Boletín guardado exitosamente!");
      setGrades(
        DEFAULT_SUBJECTS.map((s) => ({ subject: s, grade: "", observation: "" }))
      );
      await fetchReports();
    } catch (err: any) {
      setError(err.response?.data?.detail || "Error al guardar el boletín");
    } finally {
      setSaving(false);
    }
  };

  const viewReport = (report: any) => {
    setCurrentReport(report);
    setViewMode("view");
  };

  const backToInput = () => {
    setViewMode("input");
    setCurrentReport(null);
  };

  if (viewMode === "view" && currentReport) {
    return (
      <div className="min-h-screen bg-[#F7F9FC]">
        <header className="bg-white border-b-4 border-[#FF6B6B]">
          <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
            <button
              onClick={backToInput}
              className="text-[#FF6B6B] font-medium hover:text-[#E54B4B] flex items-center gap-2"
            >
              ← Volver
            </button>
            <h1 className="text-xl font-bold text-[#2C3E50]">Jardín Happy Face</h1>
          </div>
        </header>

        <div className="max-w-3xl mx-auto px-6 py-8">
          <div className="bg-white rounded-3xl p-8 shadow-lg border-2 border-[#4ECDC4]">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-10 h-10 bg-[#FFD93D] rounded-xl flex items-center justify-center">
                <span className="text-white font-bold text-xl">📄</span>
              </div>
              <h2 className="text-2xl font-bold text-[#2C3E50]">Boletín Académico</h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
              <div>
                <p className="text-sm text-[#6B7280]">Estudiante:</p>
                <p className="text-lg font-bold text-[#2C3E50]">
                  {currentReport.student_name || "N/A"}
                </p>
              </div>
              <div>
                <p className="text-sm text-[#6B7280]">Promedio Final:</p>
                <p className="text-2xl font-bold text-[#4ECDC4]">
                  {currentReport.final_average ?? "N/A"} / 10
                </p>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full border-collapse border border-gray-200 rounded-xl">
                <thead>
                  <tr className="bg-[#FFD93D]">
                    <th className="px-4 py-3 text-left text-[#2C3E50] font-bold">
                      Asignatura
                    </th>
                    <th className="px-4 py-3 text-left text-[#2C3E50] font-bold">
                      Nota
                    </th>
                    <th className="px-4 py-3 text-left text-[#2C3E50] font-bold">
                      Observación
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {currentReport.grades?.map((g: any) => (
                    <tr key={g.id} className="border-b border-gray-100">
                      <td className="px-4 py-3">{g.subject_name}</td>
                      <td className="px-4 py-3 font-bold text-[#FF6B6B]">
                        {g.grade}
                      </td>
                      <td className="px-4 py-3 text-[#6B7280] text-sm">
                        {g.observation || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mt-6 flex justify-between">
              <button
                onClick={backToInput}
                className="bg-gray-200 hover:bg-gray-300 text-[#2C3E50] font-bold py-3 px-6 rounded-xl transition-colors"
              >
                Volver a lista
              </button>
              <a
                href="/dashboard"
                className="bg-[#4ECDC4] hover:bg-[#45B7AA] text-white font-bold py-3 px-6 rounded-xl transition-colors"
              >
                Volver al panel
              </a>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <header className="bg-white border-b-4 border-[#FF6B6B]">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <button
            onClick={() => router.push("/dashboard")}
            className="text-[#FF6B6B] font-medium hover:text-[#E54B4B] flex items-center gap-2"
          >
            ← Volver al panel
          </button>
          <h1 className="text-xl font-bold text-[#2C3E50]">Jardín Happy Face</h1>
        </div>
      </header>

      <div className="max-w-4xl mx-auto px-6 py-8">
        <div className="bg-white rounded-3xl p-8 shadow-lg border-2 border-[#FF6B6B]">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 bg-[#FFD93D] rounded-xl flex items-center justify-center">
              <span className="text-white font-bold text-xl">📄</span>
            </div>
            <h2 className="text-2xl font-bold text-[#2C3E50]">Boletines con Notas</h2>
          </div>

          {error && (
            <div className="mb-6 p-3 bg-[#FFE5E5] border border-[#FF6B6B] rounded-xl text-[#E54B4B] text-sm">
              {error}
            </div>
          )}
          {success && (
            <div className="mb-6 p-3 bg-[#E5F7F5] border border-[#4ECDC4] rounded-xl text-[#45B7AA] text-sm">
              {success}
            </div>
          )}

          <div className="space-y-5">
            {/* Select student */}
            <div>
              <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                Seleccionar Estudiante
              </label>
                <select
                  required
                  value={selectedStudent ?? ""}
                  onChange={(e) =>
                    setSelectedStudent(e.target.value ? Number(e.target.value) : null)
                  }
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none bg-white"
                >
                  <option value="">-- Seleccionar estudiante --</option>
                  {students.map((s: any) => (
                    <option key={s.id} value={s.id}>
                      {s.first_name} {s.last_name} ({s.document_number})
                    </option>
                  ))}
                </select>
            </div>

            {/* Grades form */}
            <div className="bg-[#FFFDF0] rounded-2xl p-6 border border-[#FFD93D]/30">
              <h3 className="text-lg font-bold text-[#2C3E50] mb-4">
                Ingresar Notas
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {grades.map((g, idx) => (
                  <div key={idx} className="space-y-2">
                    <label className="text-xs font-medium text-[#6B7280] uppercase tracking-wider">
                      {g.subject}
                    </label>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      max="10"
                      value={g.grade}
                      onChange={(e) =>
                        setGrades(
                          grades.map((item, i) =>
                            i === idx ? { ...item, grade: e.target.value } : item
                          )
                        )
                      }
                      className="w-full px-3 py-2 rounded-lg border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none text-center"
                      placeholder="0.00"
                    />
                    <input
                      type="text"
                      value={g.observation}
                      onChange={(e) =>
                        setGrades(
                          grades.map((item, i) =>
                            i === idx ? { ...item, observation: e.target.value } : item
                          )
                        )
                      }
                      className="w-full px-3 py-2 rounded-lg border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none text-sm"
                      placeholder="Observación..."
                    />
                  </div>
                ))}
              </div>
            </div>

            <button
              onClick={handleSaveReport}
              disabled={saving || !selectedStudent}
              className="w-full bg-[#FF6B6B] hover:bg-[#E54B4B] text-white font-bold py-4 rounded-2xl transition-all shadow-lg active:scale-95 disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {saving ? "Guardando..." : "Guardar Boletín con Notas"}
            </button>
          </div>

          {/* Existing reports list */}
          <div className="mt-8">
            <h3 className="text-lg font-bold text-[#2C3E50] mb-4">
              Boletines Guardados
            </h3>
            {reports.length === 0 ? (
              <p className="text-[#6B7280] text-center py-4">
                No hay boletines registrados aún.
              </p>
            ) : (
              <div className="space-y-3">
                {reports.map((r: any) => (
                  <div
                    key={r.id}
                    onClick={() => viewReport(r)}
                    className="bg-white p-4 rounded-xl border border-gray-100 hover:shadow-md hover:border-[#4ECDC4] cursor-pointer transition-all group"
                  >
                    <div className="flex justify-between items-start">
                      <div>
                        <p className="font-bold text-[#2C3E50]">
                          Estudiante #{r.student_id}
                        </p>
                        <p className="text-sm text-[#6B7280]">
                          Promedio: {r.final_average ?? "N/A"} / 10 | Versión: {r.version}
                        </p>
                      </div>
                      <span className="text-[#4ECDC4] font-bold">
                        Ver notas
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}