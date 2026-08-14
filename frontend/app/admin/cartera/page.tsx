"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { AdminShell } from "@/components/AdminShell";
import { StudentPicker } from "@/components/StudentPicker";
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Field,
  Input,
  PageHeader,
  Pagination,
  Select,
  Spinner,
  Table,
  Td,
  Th,
  formatCurrency,
  formatDate,
} from "@/components/ui";
import {
  ApiError,
  createCharge,
  createPaymentConcept,
  listCharges,
  listPaymentConcepts,
  listStudentEnrollments,
  refreshOverdueCharges,
  type PageMeta,
  type PaymentConceptPublic,
  type StudentListItem,
  type TuitionChargePublic,
  type TuitionChargeStatus,
} from "@/lib/api";

const STATUSES: TuitionChargeStatus[] = ["PENDIENTE", "PARCIAL", "PAGADA", "VENCIDA", "ANULADA"];

function NewChargeForm({ onCreated }: { onCreated: () => void }) {
  const [concepts, setConcepts] = useState<PaymentConceptPublic[]>([]);
  const [student, setStudent] = useState<StudentListItem | null>(null);
  const [enrollments, setEnrollments] = useState<{ id: number; academic_year_id: number }[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listPaymentConcepts().then(setConcepts);
  }, []);

  useEffect(() => {
    const request = student ? listStudentEnrollments(student.id) : Promise.resolve([]);
    request.then(setEnrollments);
  }, [student]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!student) {
      setError("Selecciona un estudiante.");
      return;
    }
    const form = new FormData(event.currentTarget);
    try {
      await createCharge({
        student_id: student.id,
        enrollment_id: Number(form.get("enrollment_id")),
        concept_id: Number(form.get("concept_id")),
        period_label: String(form.get("period_label")),
        amount: String(form.get("amount")),
        generated_at: String(form.get("generated_at")),
        due_date: String(form.get("due_date")),
      });
      (event.target as HTMLFormElement).reset();
      setStudent(null);
      onCreated();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear la mensualidad.");
    }
  }

  return (
    <Card>
      <h2 className="font-semibold text-gray-900">Generar mensualidad</h2>
      <form onSubmit={handleSubmit} className="mt-3 grid grid-cols-2 gap-3">
        <Field label="Estudiante">
          <StudentPicker onSelect={setStudent} required />
        </Field>
        <Field label="Matrícula">
          <Select name="enrollment_id" required defaultValue="" disabled={enrollments.length === 0}>
            <option value="" disabled>
              {enrollments.length === 0 ? "Sin matrículas" : "Seleccionar..."}
            </option>
            {enrollments.map((e) => (
              <option key={e.id} value={e.id}>
                Matrícula #{e.id} (año #{e.academic_year_id})
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Concepto">
          <Select name="concept_id" required defaultValue="">
            <option value="" disabled>
              Seleccionar...
            </option>
            {concepts.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Etiqueta del periodo" hint="ej. Mensualidad Marzo 2027">
          <Input name="period_label" required />
        </Field>
        <Field label="Monto">
          <Input name="amount" type="number" step="0.01" required />
        </Field>
        <Field label="Fecha de generación">
          <Input name="generated_at" type="date" required />
        </Field>
        <Field label="Fecha de vencimiento">
          <Input name="due_date" type="date" required />
        </Field>
        <div className="col-span-2">
          {error && <Alert className="mb-2">{error}</Alert>}
          <Button type="submit">Generar</Button>
        </div>
      </form>
    </Card>
  );
}

function NewConceptForm({ onCreated }: { onCreated: () => void }) {
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const form = new FormData(event.currentTarget);
    try {
      await createPaymentConcept({
        name: String(form.get("name")),
        concept_type: form.get("concept_type") as "MATRICULA" | "MENSUALIDAD" | "OTRO",
      });
      (event.target as HTMLFormElement).reset();
      onCreated();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el concepto.");
    }
  }

  return (
    <Card>
      <h2 className="font-semibold text-gray-900">Conceptos de cobro</h2>
      <form onSubmit={handleSubmit} className="mt-3 grid grid-cols-3 gap-2">
        <Input name="name" placeholder="Nombre (ej. Mensualidad)" required className="col-span-2" />
        <Select name="concept_type" defaultValue="MENSUALIDAD">
          <option value="MENSUALIDAD">Mensualidad</option>
          <option value="MATRICULA">Matrícula</option>
          <option value="OTRO">Otro</option>
        </Select>
        <Button type="submit" variant="secondary" className="col-span-3">
          + Crear concepto
        </Button>
      </form>
      {error && <Alert className="mt-2">{error}</Alert>}
    </Card>
  );
}

export default function BillingPage() {
  const [items, setItems] = useState<TuitionChargePublic[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState<TuitionChargeStatus | "">("");
  const [error, setError] = useState<string | null>(null);
  const [refreshMessage, setRefreshMessage] = useState<string | null>(null);
  const [showForms, setShowForms] = useState(false);

  function reload() {
    listCharges({ status: status || undefined, page, page_size: 50 })
      .then((res) => {
        setItems(res.items);
        setMeta(res.meta);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la cartera."));
  }

  useEffect(reload, [status, page]);

  async function handleRefreshOverdue() {
    const result = await refreshOverdueCharges();
    setRefreshMessage(`${result.updated} mensualidad(es) actualizadas.`);
    reload();
  }

  return (
    <AdminShell>
      <PageHeader
        title="Cartera"
        action={
          <div className="flex gap-2">
            <Button variant="secondary" onClick={handleRefreshOverdue}>
              Recalcular mora
            </Button>
            <Button onClick={() => setShowForms((v) => !v)}>{showForms ? "Cerrar" : "+ Nueva mensualidad"}</Button>
          </div>
        }
      />

      {refreshMessage && <p className="mt-2 text-sm text-gray-600">{refreshMessage}</p>}

      {showForms && (
        <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
          <NewChargeForm
            onCreated={() => {
              reload();
              setShowForms(false);
            }}
          />
          <NewConceptForm onCreated={() => {}} />
        </div>
      )}

      <div className="mt-4">
        <Select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as TuitionChargeStatus | "");
            setPage(1);
          }}
          className="max-w-xs"
        >
          <option value="">Todos los estados</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </Select>
      </div>

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length === 0 && <EmptyState title="Sin mensualidades" description="No hay mensualidades para este filtro." />}
        {items && items.length > 0 && (
          <Table>
            <thead>
              <tr>
                <Th>Estudiante</Th>
                <Th>Periodo</Th>
                <Th>Vence</Th>
                <Th>Monto</Th>
                <Th>Saldo</Th>
                <Th>Estado</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id} className="hover:bg-gray-50">
                  <Td>
                    <Link href={`/admin/estudiantes/${c.student_id}`} className="text-brand-turquoise-700 hover:underline">
                      Estudiante #{c.student_id}
                    </Link>
                  </Td>
                  <Td>
                    <Link href={`/admin/cartera/${c.id}`} className="font-medium text-brand-turquoise-700 hover:underline">
                      {c.period_label}
                    </Link>
                  </Td>
                  <Td>{formatDate(c.due_date)}</Td>
                  <Td>{formatCurrency(c.amount)}</Td>
                  <Td>{formatCurrency(c.balance)}</Td>
                  <Td>
                    <Badge>{c.status}</Badge>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
        {meta && <Pagination page={meta.page} pages={meta.pages} total={meta.total} onPageChange={setPage} />}
      </div>
    </AdminShell>
  );
}
