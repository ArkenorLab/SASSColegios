"use strict";

import { useState } from "react";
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

interface StudentFormData {
  first_name: string;
  last_name: string;
  document_type: string;
  document_number: string;
  birth_date: string;
  gender: string;
  address: string;
  city: string;
  medical_info: string;
  allergies: string;
  eps: string;
  emergency_contact: string;
  course_id: number;
}

export default function EnrollmentPage() {
  const [step, setStep] = useState<"form" | "success">("form");
  const [form, setForm] = useState<StudentFormData>({
    first_name: "",
    last_name: "",
    document_type: "CC",
    document_number: "",
    birth_date: "",
    gender: "F",
    address: "",
    city: "",
    medical_info: "",
    allergies: "",
    eps: "",
    emergency_contact: "",
    course_id: 1,
  });
  const [courses, setCourses] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const router = useRouter();

  const fetchCourses = async () => {
    try {
      const res = await api.get("/academic/courses");
      setCourses(res.data);
    } catch (err: any) {
      console.error("Error fetching courses", err);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      // 1. Crear estudiante
      const studentRes = await api.post("/students", {
        first_name: form.first_name,
        last_name: form.last_name,
        document_type: form.document_type,
        document_number: form.document_number,
        birth_date: form.birth_date,
        gender: form.gender,
        address: form.address,
        city: form.city,
        medical_info: form.medical_info,
        allergies: form.allergies,
        eps: form.eps,
        emergency_contact: form.emergency_contact,
        status: "matriculado",
      });
      const student = studentRes.data;

      // 2. Crear matrícula
      const today = new Date().toISOString().split("T")[0];
      await api.post("/enrollments", {
        student_id: student.id,
        course_id: form.course_id,
        academic_year_id: 1, // Año académico 2027 creado por seeds
        enrollment_date: today,
        status: "matriculado",
        financial_status: "al_dia",
      });

      setSuccess("¡Estudiante matriculado exitosamente!");
      setStep("success");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Error al matricular el estudiante");
    } finally {
      setLoading(false);
    }
  };

  if (step === "success") {
    return (
      <div className="min-h-screen bg-[#F7F9FC] flex items-center justify-center p-4">
        <div className="bg-white rounded-3xl p-8 text-center max-w-md shadow-xl border-4 border-[#4ECDC4]">
          <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <span className="text-4xl">✅</span>
          </div>
          <h2 className="text-2xl font-bold text-[#2C3E50] mb-2">¡Matrícula Exitosa!</h2>
          <p className="text-[#6B7280] mb-6">
            El estudiante ha sido matriculado en el Jardín Happy Face.
          </p>
          <button
            onClick={() => {
              setStep("form");
              setForm({
                first_name: "", last_name: "", document_type: "CC",
                document_number: "", birth_date: "", gender: "F",
                address: "", city: "", medical_info: "", allergies: "",
                eps: "", emergency_contact: "", course_id: 1,
              });
            }}
            className="bg-[#4ECDC4] hover:bg-[#45B7AA] text-white font-bold py-3 rounded-xl w-full"
          >
            Matricular otro estudiante
          </button>
          <button
            onClick={() => router.push("/dashboard")}
            className="mt-3 text-[#FF6B6B] font-medium hover:underline"
          >
            Volver al panel
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      {/* Header */}
      <header className="bg-white border-b-4 border-[#FF6B6B]">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <Link href="/dashboard" className="flex items-center gap-3">
            <div className="w-10 h-10 bg-[#FFD93D] rounded-2xl flex items-center justify-center">
              <span className="text-white font-bold text-xl">😊</span>
            </div>
            <h1 className="text-xl font-bold text-[#2C3E50]">Jardín Happy Face</h1>
          </Link>
          <a
            href="/dashboard"
            className="text-[#FF6B6B] font-medium hover:text-[#E54B4B]"
          >
            ← Volver al panel
          </a>
        </div>
      </header>

      <div className="max-w-2xl mx-auto px-6 py-8">
        <div className="bg-white rounded-3xl p-8 shadow-lg border-2 border-[#FF6B6B]">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 bg-[#4ECDC4] rounded-xl flex items-center justify-center">
              <span className="text-white font-bold">📝</span>
            </div>
            <h2 className="text-2xl font-bold text-[#2C3E50]">Nueva Matrícula</h2>
          </div>

          {error && (
            <div className="mb-6 p-3 bg-[#FFE5E5] border border-[#FF6B6B] rounded-xl text-[#E54B4B] text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div>
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Nombres
                </label>
                <input
                  type="text"
                  required
                  value={form.first_name}
                  onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none"
                  placeholder="Juan"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Apellidos
                </label>
                <input
                  type="text"
                  required
                  value={form.last_name}
                  onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none"
                  placeholder="Pérez García"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Tipo de documento
                </label>
                <select
                  required
                  value={form.document_type}
                  onChange={(e) => setForm({ ...form, document_type: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none bg-white"
                >
                  <option value="CC">Cédula de Ciudadanía</option>
                  <option value="TI">Tarjeta de Identidad</option>
                  <option value="RC">Registro Civil</option>
                  <option value="PA">Pasaporte</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Número de documento
                </label>
                <input
                  type="text"
                  required
                  value={form.document_number}
                  onChange={(e) => setForm({ ...form, document_number: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none"
                  placeholder="12345678"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Fecha de nacimiento
                </label>
                <input
                  type="date"
                  required
                  value={form.birth_date}
                  onChange={(e) => setForm({ ...form, birth_date: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Género
                </label>
                <select
                  required
                  value={form.gender}
                  onChange={(e) => setForm({ ...form, gender: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none bg-white"
                >
                  <option value="F">Femenino</option>
                  <option value="M">Masculino</option>
                  <option value="O">Otro</option>
                </select>
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Dirección
                </label>
                <input
                  type="text"
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none"
                  placeholder="Calle 123 #45-67"
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Ciudad
                </label>
                <input
                  type="text"
                  value={form.city}
                  onChange={(e) => setForm({ ...form, city: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none"
                  placeholder="Bogotá"
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Curso
                </label>
                <select
                  required
                  value={form.course_id}
                  onChange={(e) => setForm({ ...form, course_id: Number(e.target.value) })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none bg-white"
                >
                  {courses.map((c: any) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                  <option value={1}>Primero A</option>
                  <option value={2}>Primero B</option>
                  <option value={3}>Jardín A</option>
                  <option value={4}>Jardín B</option>
                </select>
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Información médica / alergias
                </label>
                <textarea
                  value={form.allergies}
                  onChange={(e) => setForm({ ...form, allergies: e.target.value })}
                  rows={3}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none"
                  placeholder="Ninguna alergia conocida"
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  EPS
                </label>
                <input
                  type="text"
                  value={form.eps}
                  onChange={(e) => setForm({ ...form, eps: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none"
                  placeholder="Nueva EPS"
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-[#2C3E50] mb-1">
                  Contacto de emergencia
                </label>
                <input
                  type="text"
                  value={form.emergency_contact}
                  onChange={(e) => setForm({ ...form, emergency_contact: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#4ECDC4] focus:border-transparent outline-none"
                  placeholder="Teléfono y nombre del acudiente"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-[#FF6B6B] hover:bg-[#E54B4B] text-white font-bold py-4 rounded-2xl transition-all shadow-lg active:scale-95 flex items-center justify-center gap-2"
            >
              {loading ? "Procesando..." : "Matricular Estudiante"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}