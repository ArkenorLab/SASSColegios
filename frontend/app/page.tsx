import Link from "next/link";
import { Logo } from "@/components/Logo";

const MODULES = [
  {
    title: "Matrícula digital",
    accent: "bg-brand-turquoise-600",
    description:
      "Registra estudiantes y acudientes, gestiona el checklist de documentos requeridos y sigue el estado de cada matrícula año a año.",
  },
  {
    title: "Pagos y cartera",
    accent: "bg-brand-yellow-500",
    description:
      "Mensualidades, pagos, descuentos y estado de cuenta siempre al día — sin hojas de cálculo sueltas ni recibos perdidos.",
  },
  {
    title: "Boletines en línea",
    accent: "bg-brand-red-500",
    description:
      "Cada boletín queda disponible para el acudiente correspondiente, con historial de versiones y descarga segura.",
  },
  {
    title: "Portal para acudientes",
    accent: "bg-brand-turquoise-600",
    description:
      "Cada familia ve únicamente la información de sus propios hijos: matrícula, estado de cuenta y boletines, todo en un solo lugar.",
  },
];

export default function HomePage() {
  return (
    <main className="flex min-h-screen flex-col">
      <header className="flex items-center justify-between border-b border-gray-100 px-6 py-4 sm:px-10">
        <Logo />
        <Link
          href="/login"
          className="rounded-md bg-brand-turquoise-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-turquoise-700"
        >
          Iniciar sesión
        </Link>
      </header>

      <section className="flex flex-1 flex-col items-center justify-center gap-6 bg-gradient-to-b from-brand-turquoise-50 to-white px-6 py-20 text-center sm:px-10">
        <span className="rounded-full bg-brand-yellow-100 px-4 py-1 text-sm font-medium text-brand-turquoise-700">
          Hecho para guarderías y colegios pequeños
        </span>
        <h1 className="max-w-2xl text-4xl font-semibold text-gray-900 sm:text-5xl">
          Gestión escolar simple para{" "}
          <span className="text-brand-turquoise-700">guarderías y colegios</span>
        </h1>
        <p className="max-w-xl text-lg text-gray-600">
          Matrícula, pagos, boletines y comunicación con las familias, todo en
          un mismo lugar — pensado para instituciones pequeñas que hoy operan
          con hojas de cálculo y mensajes sueltos.
        </p>
        <Link
          href="/login"
          className="rounded-md bg-brand-turquoise-600 px-6 py-3 text-base font-medium text-white shadow-md transition hover:bg-brand-turquoise-700"
        >
          Ingresar a la plataforma
        </Link>
      </section>

      <section className="grid gap-6 border-t border-gray-100 px-6 py-16 sm:grid-cols-2 sm:px-10 lg:grid-cols-4">
        {MODULES.map((module) => (
          <article
            key={module.title}
            className="flex flex-col gap-3 rounded-lg border border-gray-100 p-5 shadow-sm transition hover:shadow-md"
          >
            <span className={`h-1.5 w-10 rounded-full ${module.accent}`} />
            <h2 className="text-lg font-semibold text-gray-900">{module.title}</h2>
            <p className="text-sm text-gray-600">{module.description}</p>
          </article>
        ))}
      </section>

      <footer className="flex flex-col items-center gap-3 bg-brand-turquoise-900 px-6 py-10 text-sm text-white/80 sm:px-10">
        <Logo dark size="sm" />
        <p>Happy Face — Plataforma de gestión escolar</p>
        <Link href="/privacidad" className="text-brand-yellow-300 underline hover:text-brand-yellow-100">
          Política de tratamiento de datos personales
        </Link>
      </footer>
    </main>
  );
}
