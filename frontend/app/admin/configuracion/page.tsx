"use client";

import { useEffect, useState, type FormEvent } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Button, Card, Field, Input, PageHeader, Spinner } from "@/components/ui";
import { ApiError, getMoraPolicy, updateMoraPolicy, type MoraPolicy } from "@/lib/api";

export default function ConfiguracionPage() {
  const [policy, setPolicy] = useState<MoraPolicy | null>(null);
  const [graceDays, setGraceDays] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    getMoraPolicy()
      .then((p) => {
        setPolicy(p);
        setGraceDays(String(p.grace_days));
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la configuración."));
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSuccess(false);
    setSubmitting(true);
    try {
      const updated = await updateMoraPolicy(Number(graceDays));
      setPolicy(updated);
      setSuccess(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo guardar la configuración.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AdminShell>
      <PageHeader
        title="Configuración"
        description="Política de mora de tu institución."
      />

      <Card className="mt-6 max-w-lg">
        {!policy && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {policy && (
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <Field
              label="Días de gracia antes de mora"
              hint="Días después del vencimiento de una mensualidad antes de marcarla como vencida. Hoy la mora solo genera aviso — no bloquea ninguna acción automáticamente."
            >
              <Input
                type="number"
                min={0}
                max={365}
                value={graceDays}
                onChange={(e) => setGraceDays(e.target.value)}
                required
                className="max-w-[8rem]"
              />
            </Field>

            {error && <Alert>{error}</Alert>}
            {success && <Alert variant="success">Configuración guardada.</Alert>}

            <Button type="submit" disabled={submitting} className="self-start">
              {submitting ? "Guardando..." : "Guardar"}
            </Button>
          </form>
        )}
      </Card>
    </AdminShell>
  );
}
