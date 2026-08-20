"use client";

import Link from "next/link";
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "danger" }) {
  const variants: Record<string, string> = {
    // Color de marca (Fase 35): `--tenant-primary` cae al turquí de Happy
    // Face por defecto (ver `globals.css`) — una institución con
    // `primary_color` propio lo hereda acá gratis, sin tocar este archivo,
    // porque `AdminShell`/`PortalShell`/`DocenteShell` sobreescriben la
    // variable en su contenedor. El hover se calcula con `color-mix` en vez
    // de un segundo color fijo: no hay forma de precomputar "más oscuro" de
    // un hex arbitrario elegido por el Director solo con CSS estático.
    primary:
      "bg-[var(--tenant-primary)] text-white hover:bg-[color-mix(in_srgb,var(--tenant-primary)_85%,black)] focus-visible:outline-[var(--tenant-primary)]",
    secondary:
      "bg-white text-gray-700 border border-gray-300 hover:bg-gray-50 focus-visible:outline-gray-400",
    danger: "bg-brand-red-600 text-white hover:bg-brand-red-700 focus-visible:outline-brand-red-600",
  };
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition disabled:opacity-50 disabled:cursor-not-allowed outline-offset-2 ${variants[variant]} ${className}`}
      {...props}
    />
  );
}

export function LinkButton({
  href,
  variant = "primary",
  className = "",
  children,
}: {
  href: string;
  variant?: "primary" | "secondary" | "danger";
  className?: string;
  children: ReactNode;
}) {
  const variants: Record<string, string> = {
    primary:
      "bg-[var(--tenant-primary)] text-white hover:bg-[color-mix(in_srgb,var(--tenant-primary)_85%,black)]",
    secondary: "bg-white text-gray-700 border border-gray-300 hover:bg-gray-50",
    danger: "bg-brand-red-600 text-white hover:bg-brand-red-700",
  };
  return (
    <Link
      href={href}
      className={`inline-flex items-center justify-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition ${variants[variant]} ${className}`}
    >
      {children}
    </Link>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`rounded-lg border border-gray-200 bg-white p-5 shadow-sm ${className}`}>
      {children}
    </div>
  );
}

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      {...props}
      className={`w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-[var(--tenant-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--tenant-primary)] ${props.className ?? ""}`}
    />
  );
}

export function Textarea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      {...props}
      className={`w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-[var(--tenant-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--tenant-primary)] ${props.className ?? ""}`}
    />
  );
}

export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      {...props}
      className={`w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-[var(--tenant-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--tenant-primary)] ${props.className ?? ""}`}
    />
  );
}

export function Field({
  label,
  children,
  hint,
}: {
  label: string;
  children: ReactNode;
  hint?: string;
}) {
  return (
    <label className="flex flex-col gap-1 text-sm text-gray-700">
      <span className="font-medium">{label}</span>
      {children}
      {hint && <span className="text-xs text-gray-500">{hint}</span>}
    </label>
  );
}

const BADGE_COLORS: Record<string, string> = {
  // Estados positivos/activos
  ACTIVO: "bg-brand-turquoise-100 text-brand-turquoise-700",
  MATRICULADO: "bg-brand-turquoise-100 text-brand-turquoise-700",
  PAGADA: "bg-brand-turquoise-100 text-brand-turquoise-700",
  PROGRAMADO: "bg-brand-turquoise-100 text-brand-turquoise-700",
  APROBADO: "bg-brand-turquoise-100 text-brand-turquoise-700",
  SUBIDO: "bg-brand-turquoise-100 text-brand-turquoise-700",
  // Estados de espera/atención
  PREINSCRITO: "bg-brand-yellow-100 text-brand-yellow-700",
  PENDIENTE: "bg-brand-yellow-100 text-brand-yellow-700",
  PRE_MATRICULA: "bg-brand-yellow-100 text-brand-yellow-700",
  PARCIAL: "bg-brand-yellow-100 text-brand-yellow-700",
  // Estados negativos/terminados
  RETIRADO: "bg-brand-red-100 text-brand-red-700",
  VENCIDA: "bg-brand-red-100 text-brand-red-700",
  CANCELADO: "bg-brand-red-100 text-brand-red-700",
  CANCELADA: "bg-brand-red-100 text-brand-red-700",
  ANULADA: "bg-brand-red-100 text-brand-red-700",
  ANULADO: "bg-brand-red-100 text-brand-red-700",
  RECHAZADO: "bg-brand-red-100 text-brand-red-700",
  SUSPENDIDO: "bg-brand-red-100 text-brand-red-700",
  FALLO: "bg-brand-red-100 text-brand-red-700",
  // Neutros
  GRADUADO: "bg-gray-100 text-gray-700",
  FINALIZADO: "bg-gray-100 text-gray-700",
  EXITO: "bg-brand-turquoise-100 text-brand-turquoise-700",
};

export function Badge({ children }: { children: string }) {
  const cls = BADGE_COLORS[children] ?? "bg-gray-100 text-gray-700";
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${cls}`}>
      {children}
    </span>
  );
}

// Mismo agrupamiento semántico que `BADGE_COLORS` (positivo/espera/negativo/
// neutro), pero en hex sólido para usar como relleno de barra — el 100/700
// de Tailwind pensado para un fondo de píldora se ve demasiado pálido como
// relleno de barra completo. El amarillo usa el escalón 700 (no 500/600,
// como el resto de la marca) porque es el único que pasa contraste 3:1
// contra un fondo claro como relleno sólido (validado con
// `dataviz/scripts/validate_palette.js`).
const STATUS_BAR_FILL: Record<string, string> = {
  ACTIVO: "#148B83",
  MATRICULADO: "#148B83",
  PAGADA: "#148B83",
  PROGRAMADO: "#148B83",
  APROBADO: "#148B83",
  SUBIDO: "#148B83",
  EXITO: "#148B83",
  PREINSCRITO: "#B8850C",
  PENDIENTE: "#B8850C",
  PRE_MATRICULA: "#B8850C",
  PARCIAL: "#B8850C",
  RETIRADO: "#C73830",
  VENCIDA: "#C73830",
  CANCELADO: "#C73830",
  CANCELADA: "#C73830",
  ANULADA: "#C73830",
  ANULADO: "#C73830",
  RECHAZADO: "#C73830",
  SUSPENDIDO: "#C73830",
  FALLO: "#C73830",
  GRADUADO: "#6B7280",
  FINALIZADO: "#6B7280",
};

/**
 * Barra horizontal por estado (dashboard) — cada estado ya es un color
 * "reservado" (mismo criterio que `Badge`, ver SECURITY.md/dataviz: colores
 * de estado nunca se reciclan como si fueran una serie más), así que no
 * hace falta una leyenda aparte: cada barra ya lleva su nombre de estado al
 * lado, la identidad nunca depende solo del color.
 */
export function StatusBarList({ data }: { data: { label: string; value: number }[] }) {
  const max = Math.max(1, ...data.map((d) => d.value));
  return (
    <div className="mt-3 flex flex-col gap-2.5">
      {data.map((d) => (
        <div key={d.label} className="flex items-center gap-3 text-sm">
          <span className="w-32 shrink-0 truncate text-gray-600">{d.label}</span>
          <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-gray-100">
            <div
              className="h-full rounded-r-full"
              style={{
                width: `${Math.round((d.value / max) * 100)}%`,
                backgroundColor: STATUS_BAR_FILL[d.label] ?? "#6B7280",
              }}
            />
          </div>
          <span className="w-8 shrink-0 text-right font-semibold text-gray-900">{d.value}</span>
        </div>
      ))}
    </div>
  );
}

export function EmptyState({ title, description }: { title: string; description?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-gray-300 py-12 text-center">
      <p className="font-medium text-gray-700">{title}</p>
      {description && <p className="text-sm text-gray-500">{description}</p>}
    </div>
  );
}

export function Spinner({ className = "" }: { className?: string }) {
  return (
    <svg
      className={`animate-spin ${className}`}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" opacity="0.25" />
      <path d="M22 12a10 10 0 0 0-10-10" stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
    </svg>
  );
}

export function Alert({
  variant = "error",
  className = "",
  children,
}: {
  variant?: "error" | "success";
  className?: string;
  children: ReactNode;
}) {
  const styles =
    variant === "error"
      ? "bg-brand-red-50 text-brand-red-700 border-brand-red-300"
      : "bg-brand-turquoise-50 text-brand-turquoise-700 border-brand-turquoise-300";
  return (
    <div role="alert" className={`rounded-md border px-3 py-2 text-sm ${styles} ${className}`}>
      {children}
    </div>
  );
}

export function PageHeader({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h1 className="text-2xl font-semibold text-gray-900">{title}</h1>
        {description && <p className="mt-1 text-sm text-gray-600">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function Table({ children }: { children: ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200">
      <table className="w-full text-left text-sm">{children}</table>
    </div>
  );
}

export function Th({ children }: { children?: ReactNode }) {
  return (
    <th className="border-b border-gray-200 bg-gray-50 px-4 py-2 font-medium text-gray-600">
      {children}
    </th>
  );
}

export function Td({ children, className = "" }: { children?: ReactNode; className?: string }) {
  return <td className={`border-b border-gray-100 px-4 py-2 text-gray-800 ${className}`}>{children}</td>;
}

export function Pagination({
  page,
  pages,
  total,
  onPageChange,
}: {
  page: number;
  pages: number;
  total: number;
  onPageChange: (page: number) => void;
}) {
  if (pages <= 1) return null;
  return (
    <div className="mt-4 flex items-center justify-between text-sm text-gray-600">
      <span>
        Página {page} de {pages} — {total} en total
      </span>
      <div className="flex gap-2">
        <Button variant="secondary" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
          Anterior
        </Button>
        <Button variant="secondary" disabled={page >= pages} onClick={() => onPageChange(page + 1)}>
          Siguiente
        </Button>
      </div>
    </div>
  );
}

export function formatCurrency(value: string | number): string {
  const num = typeof value === "string" ? Number(value) : value;
  return num.toLocaleString("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 });
}

export function formatDate(value: string): string {
  return new Date(value).toLocaleDateString("es-CO", { year: "numeric", month: "short", day: "numeric" });
}

export function formatDateTime(value: string): string {
  return new Date(value).toLocaleString("es-CO", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
