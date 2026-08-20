"use client";

import { useEffect, useState, type ReactNode } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Card, PageHeader, Spinner, StatusBarList, formatCurrency } from "@/components/ui";
import { ApiError, getDashboardSummary, type DashboardSummary } from "@/lib/api";

const TONE_STYLES: Record<
  "turquoise" | "yellow" | "red",
  { border: string; iconBg: string; iconText: string }
> = {
  turquoise: { border: "border-t-brand-turquoise-600", iconBg: "bg-brand-turquoise-50", iconText: "text-brand-turquoise-700" },
  yellow: { border: "border-t-brand-yellow-500", iconBg: "bg-brand-yellow-50", iconText: "text-brand-yellow-700" },
  red: { border: "border-t-brand-red-600", iconBg: "bg-brand-red-50", iconText: "text-brand-red-700" },
};

function StatTile({
  label,
  value,
  tone = "turquoise",
  icon,
}: {
  label: string;
  value: string;
  tone?: "turquoise" | "yellow" | "red";
  icon: ReactNode;
}) {
  const styles = TONE_STYLES[tone];
  return (
    <Card className={`border-t-4 ${styles.border}`}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-gray-500">{label}</p>
          <p className="mt-1 text-2xl font-bold text-gray-900">{value}</p>
        </div>
        <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full ${styles.iconBg} ${styles.iconText}`}>
          {icon}
        </div>
      </div>
    </Card>
  );
}

function StudentsIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true">
      <path
        d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4 20a8 8 0 0 1 16 0"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function ClockIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true">
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="2" />
      <path d="M12 7v5l3 3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function AlertIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true">
      <path
        d="M12 3 2 20h20L12 3Z"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinejoin="round"
      />
      <path d="M12 10v4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
      <circle cx="12" cy="17" r="1" fill="currentColor" />
    </svg>
  );
}

function CoinIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true">
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="2" />
      <path
        d="M9.5 9.5c0-1 .9-1.8 2.5-1.8s2.5.8 2.5 1.8-1 1.5-2.5 1.8c-1.5.3-2.5.9-2.5 1.9s1 1.8 2.5 1.8 2.5-.7 2.5-1.7M12 6.5v11"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
    </svg>
  );
}

export default function AdminDashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getDashboardSummary()
      .then(setSummary)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar el dashboard."));
  }, []);

  return (
    <AdminShell>
      <PageHeader
        title="Dashboard"
        description={summary?.academic_year ? `Año académico actual: ${summary.academic_year}` : "Sin año académico marcado como actual"}
      />

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      {!summary && !error && (
        <div className="mt-8 flex justify-center">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      )}

      {summary && (
        <div className="mt-6 flex flex-col gap-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatTile label="Estudiantes activos" value={String(summary.total_active_students)} icon={<StudentsIcon />} />
            <StatTile
              label="Mensualidades abiertas"
              value={String(summary.cartera.open_charges_count)}
              tone="yellow"
              icon={<ClockIcon />}
            />
            <StatTile
              label="En mora"
              value={String(summary.cartera.overdue_count)}
              tone={summary.cartera.overdue_count > 0 ? "red" : "turquoise"}
              icon={<AlertIcon />}
            />
            <StatTile
              label="Ingresos del mes"
              value={formatCurrency(summary.payments_this_month.total)}
              icon={<CoinIcon />}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Card>
              <h2 className="font-semibold text-gray-900">Estudiantes por estado</h2>
              <StatusBarList
                data={Object.entries(summary.students_by_status).map(([label, value]) => ({ label, value }))}
              />
            </Card>

            <Card>
              <h2 className="font-semibold text-gray-900">Matrículas por estado (año actual)</h2>
              {Object.keys(summary.enrollments_by_status).length === 0 ? (
                <p className="mt-3 text-sm text-gray-500">
                  No hay matrículas para el año marcado como actual.
                </p>
              ) : (
                <StatusBarList
                  data={Object.entries(summary.enrollments_by_status).map(([label, value]) => ({ label, value }))}
                />
              )}
            </Card>
          </div>

          <Card>
            <h2 className="font-semibold text-gray-900">Cartera</h2>
            <div className="mt-3 grid grid-cols-2 gap-4 sm:grid-cols-4">
              <div>
                <p className="text-xs text-gray-500">Saldo total abierto</p>
                <p className="text-lg font-semibold text-gray-900">
                  {formatCurrency(summary.cartera.total_balance)}
                </p>
              </div>
              <div>
                <p className="text-xs text-gray-500">Saldo en mora</p>
                <p className="text-lg font-semibold text-brand-red-600">
                  {formatCurrency(summary.cartera.total_overdue)}
                </p>
              </div>
            </div>
          </Card>
        </div>
      )}
    </AdminShell>
  );
}
