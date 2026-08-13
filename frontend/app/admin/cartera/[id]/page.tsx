"use client";

import { useEffect, useState, use, type FormEvent } from "react";
import { AdminShell } from "@/components/AdminShell";
import {
  Alert,
  Badge,
  Button,
  Card,
  Field,
  Input,
  PageHeader,
  Select,
  Spinner,
  Table,
  Td,
  Th,
  formatCurrency,
  formatDate,
  formatDateTime,
} from "@/components/ui";
import {
  ApiError,
  addAdjustment,
  cancelCharge,
  getCharge,
  registerPayment,
  voidPayment,
  type TuitionChargePublic,
} from "@/lib/api";

export default function ChargeDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const chargeId = Number(id);

  const [charge, setCharge] = useState<TuitionChargePublic | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  function reload() {
    getCharge(chargeId)
      .then(setCharge)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la mensualidad."));
  }

  useEffect(reload, [chargeId]);

  async function handlePayment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setActionError(null);
    const form = new FormData(event.currentTarget);
    try {
      await registerPayment(chargeId, { amount: String(form.get("amount")), method: String(form.get("method")) });
      (event.target as HTMLFormElement).reset();
      reload();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "No se pudo registrar el pago.");
    }
  }

  async function handleVoid(paymentId: number) {
    const reason = window.prompt("Motivo de la anulación:");
    if (!reason) return;
    try {
      await voidPayment(chargeId, paymentId, reason);
      reload();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "No se pudo anular el pago.");
    }
  }

  async function handleAdjustment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setActionError(null);
    const form = new FormData(event.currentTarget);
    const kind = String(form.get("kind"));
    const value = String(form.get("value"));
    try {
      await addAdjustment(chargeId, {
        adjustment_type: form.get("adjustment_type") as "DESCUENTO" | "RECARGO",
        amount: kind === "amount" ? value : null,
        percentage: kind === "percentage" ? value : null,
        reason: String(form.get("reason")),
      });
      (event.target as HTMLFormElement).reset();
      reload();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "No se pudo agregar el ajuste.");
    }
  }

  async function handleCancel() {
    const reason = window.prompt("Motivo de la anulación de la mensualidad:");
    if (!reason) return;
    try {
      await cancelCharge(chargeId, reason);
      reload();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "No se pudo anular la mensualidad.");
    }
  }

  if (error) {
    return (
      <AdminShell>
        <Alert>{error}</Alert>
      </AdminShell>
    );
  }

  if (!charge) {
    return (
      <AdminShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </AdminShell>
    );
  }

  const canPay = charge.status !== "PAGADA" && charge.status !== "ANULADA";

  return (
    <AdminShell>
      <PageHeader
        title={charge.period_label}
        description={`Estudiante #${charge.student_id} · Vence ${formatDate(charge.due_date)}`}
        action={<Badge>{charge.status}</Badge>}
      />

      {actionError && <Alert className="mt-4">{actionError}</Alert>}

      <div className="mt-6 grid grid-cols-3 gap-4">
        <Card>
          <p className="text-xs text-gray-500">Monto</p>
          <p className="text-lg font-semibold text-gray-900">{formatCurrency(charge.amount)}</p>
        </Card>
        <Card>
          <p className="text-xs text-gray-500">Pagado</p>
          <p className="text-lg font-semibold text-brand-turquoise-700">{formatCurrency(charge.paid)}</p>
        </Card>
        <Card>
          <p className="text-xs text-gray-500">Saldo</p>
          <p className="text-lg font-semibold text-brand-red-600">{formatCurrency(charge.balance)}</p>
        </Card>
      </div>

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Pagos</h2>
        {charge.payments.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin pagos registrados.</p>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Recibo</Th>
                <Th>Monto</Th>
                <Th>Método</Th>
                <Th>Fecha</Th>
                <Th>Estado</Th>
                <Th></Th>
              </tr>
            </thead>
            <tbody>
              {charge.payments.map((p) => (
                <tr key={p.id}>
                  <Td>{p.receipt_number}</Td>
                  <Td>{formatCurrency(p.amount)}</Td>
                  <Td>{p.method}</Td>
                  <Td>{formatDateTime(p.paid_at)}</Td>
                  <Td>
                    <Badge>{p.status}</Badge>
                  </Td>
                  <Td>
                    {p.status === "ACTIVO" && (
                      <button className="text-xs text-brand-red-600 hover:underline" onClick={() => handleVoid(p.id)}>
                        Anular
                      </button>
                    )}
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}

        {canPay && (
          <form onSubmit={handlePayment} className="mt-4 grid grid-cols-3 gap-2">
            <Input name="amount" type="number" step="0.01" placeholder="Monto" required />
            <Select name="method" defaultValue="EFECTIVO">
              <option value="EFECTIVO">Efectivo</option>
              <option value="TRANSFERENCIA">Transferencia</option>
              <option value="TARJETA">Tarjeta</option>
            </Select>
            <Button type="submit" variant="secondary">
              Registrar pago
            </Button>
          </form>
        )}
      </Card>

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Descuentos / recargos</h2>
        {charge.adjustments.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin ajustes.</p>
        ) : (
          <ul className="mt-2 divide-y divide-gray-100 text-sm">
            {charge.adjustments.map((a) => (
              <li key={a.id} className="flex items-center justify-between py-2">
                <span>
                  <Badge>{a.adjustment_type}</Badge> {a.reason}
                </span>
                <span>{a.amount ? formatCurrency(a.amount) : `${a.percentage}%`}</span>
              </li>
            ))}
          </ul>
        )}

        {canPay && (
          <form onSubmit={handleAdjustment} className="mt-4 grid grid-cols-2 gap-2">
            <Select name="adjustment_type" defaultValue="DESCUENTO">
              <option value="DESCUENTO">Descuento</option>
              <option value="RECARGO">Recargo</option>
            </Select>
            <Select name="kind" defaultValue="amount">
              <option value="amount">Monto fijo</option>
              <option value="percentage">Porcentaje</option>
            </Select>
            <Input name="value" type="number" step="0.01" placeholder="Valor" required />
            <Field label="">
              <Input name="reason" placeholder="Motivo" required />
            </Field>
            <Button type="submit" variant="secondary" className="col-span-2">
              + Agregar ajuste
            </Button>
          </form>
        )}
      </Card>

      {canPay && (
        <div className="mt-6">
          <Button variant="danger" onClick={handleCancel}>
            Anular mensualidad completa
          </Button>
        </div>
      )}
    </AdminShell>
  );
}
