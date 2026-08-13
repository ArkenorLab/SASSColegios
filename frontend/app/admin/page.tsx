"use client";

import { useEffect, useState } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Card, PageHeader, Spinner, formatCurrency } from "@/components/ui";
import { ApiError, getDashboardSummary, type DashboardSummary } from "@/lib/api";

function StatTile({ label, value, tone = "turquoise" }: { label: string; value: string; tone?: "turquoise" | "yellow" | "red" }) {
  const toneClasses: Record<string, string> = {
    turquoise: "text-brand-turquoise-700",
    yellow: "text-brand-yellow-600",
    red: "text-brand-red-600",
  };
  return (
    <Card>
      <p className="text-sm text-gray-500">{label}</p>
      <p className={`mt-1 text-2xl font-bold ${toneClasses[tone]}`}>{value}</p>
    </Card>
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
            <StatTile label="Estudiantes activos" value={String(summary.total_active_students)} />
            <StatTile
              label="Mensualidades abiertas"
              value={String(summary.cartera.open_charges_count)}
              tone="yellow"
            />
            <StatTile
              label="En mora"
              value={String(summary.cartera.overdue_count)}
              tone={summary.cartera.overdue_count > 0 ? "red" : "turquoise"}
            />
            <StatTile
              label="Ingresos del mes"
              value={formatCurrency(summary.payments_this_month.total)}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Card>
              <h2 className="font-semibold text-gray-900">Estudiantes por estado</h2>
              <ul className="mt-3 space-y-2">
                {Object.entries(summary.students_by_status).map(([status, count]) => (
                  <li key={status} className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">{status}</span>
                    <span className="font-semibold text-gray-900">{count}</span>
                  </li>
                ))}
              </ul>
            </Card>

            <Card>
              <h2 className="font-semibold text-gray-900">Matrículas por estado (año actual)</h2>
              {Object.keys(summary.enrollments_by_status).length === 0 ? (
                <p className="mt-3 text-sm text-gray-500">
                  No hay matrículas para el año marcado como actual.
                </p>
              ) : (
                <ul className="mt-3 space-y-2">
                  {Object.entries(summary.enrollments_by_status).map(([status, count]) => (
                    <li key={status} className="flex items-center justify-between text-sm">
                      <span className="text-gray-600">{status}</span>
                      <span className="font-semibold text-gray-900">{count}</span>
                    </li>
                  ))}
                </ul>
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
