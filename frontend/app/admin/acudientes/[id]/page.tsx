"use client";

import { useEffect, useState, use } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Badge, Button, Card, PageHeader, Spinner } from "@/components/ui";
import { ApiError, createGuardianAccount, getGuardian, type GuardianPublic } from "@/lib/api";

export default function GuardianDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const guardianId = Number(id);

  const [guardian, setGuardian] = useState<GuardianPublic | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    getGuardian(guardianId)
      .then(setGuardian)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar el acudiente."));
  }, [guardianId]);

  async function handleCreateAccount() {
    setMessage(null);
    try {
      const response = await createGuardianAccount(guardianId);
      setMessage(response.message);
    } catch (err) {
      setMessage(err instanceof ApiError ? err.message : "No se pudo enviar la invitación.");
    }
  }

  if (error) {
    return (
      <AdminShell>
        <Alert>{error}</Alert>
      </AdminShell>
    );
  }

  if (!guardian) {
    return (
      <AdminShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </AdminShell>
    );
  }

  return (
    <AdminShell>
      <PageHeader
        title={`${guardian.first_name} ${guardian.last_name}`}
        description={`Documento: ${guardian.doc_type} ${guardian.doc_number}`}
        action={<Badge>{guardian.has_account ? "ACTIVO" : "PENDIENTE"}</Badge>}
      />

      <Card className="mt-6 max-w-lg">
        <h2 className="font-semibold text-gray-900">Contacto</h2>
        <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
          <dt className="text-gray-500">Teléfono</dt>
          <dd>{guardian.phone ?? "—"}</dd>
          <dt className="text-gray-500">Correo</dt>
          <dd>{guardian.email ?? "—"}</dd>
          <dt className="text-gray-500">Dirección</dt>
          <dd>{guardian.address ?? "—"}</dd>
        </dl>

        {!guardian.has_account && (
          <div className="mt-4 border-t border-gray-100 pt-4">
            <p className="text-sm text-gray-600">
              Todavía no tiene cuenta para el portal. Se le enviará un enlace de activación de un
              solo uso (48h) a su correo — nunca una contraseña temporal.
            </p>
            <Button className="mt-2" onClick={handleCreateAccount} disabled={!guardian.email}>
              Enviar invitación
            </Button>
            {!guardian.email && (
              <p className="mt-1 text-xs text-brand-red-600">Falta el correo para poder invitarlo.</p>
            )}
            {message && <p className="mt-2 text-sm text-gray-600">{message}</p>}
          </div>
        )}
      </Card>

      <p className="mt-4 text-sm text-gray-500">
        Para vincular este acudiente a un estudiante, entra al perfil del estudiante y usa
        &quot;Vincular acudiente&quot;.
      </p>
    </AdminShell>
  );
}
