"use client";

import { useEffect, useState } from "react";
import { PlataformaShell } from "@/components/PlataformaShell";
import { Alert, Badge, Button, PageHeader, Spinner, Table, Td, Th, formatDate } from "@/components/ui";
import {
  ApiError,
  listPlatformInstitutions,
  updateInstitutionStatus,
  type PlatformInstitution,
} from "@/lib/api";

export default function PlataformaPage() {
  const [institutions, setInstitutions] = useState<PlatformInstitution[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [updatingId, setUpdatingId] = useState<number | null>(null);

  function reload() {
    listPlatformInstitutions()
      .then(setInstitutions)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la lista."));
  }

  useEffect(reload, []);

  async function handleToggleStatus(institution: PlatformInstitution) {
    setError(null);
    setUpdatingId(institution.id);
    const nextStatus = institution.status === "ACTIVA" ? "SUSPENDIDA" : "ACTIVA";
    try {
      await updateInstitutionStatus(institution.id, nextStatus);
      reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo actualizar el estado.");
    } finally {
      setUpdatingId(null);
    }
  }

  return (
    <PlataformaShell>
      <PageHeader
        title="Instituciones"
        description="Todas las instituciones de la plataforma. Suspender bloquea el login de esa institución sin borrar sus datos."
      />

      {error && (
        <Alert className="mt-4">{error}</Alert>
      )}

      <div className="mt-4">
        {!institutions && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {institutions && (
          <Table>
            <thead>
              <tr>
                <Th>Institución</Th>
                <Th>Tipo</Th>
                <Th>Director(es)</Th>
                <Th>Estado</Th>
                <Th>Creada</Th>
                <Th></Th>
              </tr>
            </thead>
            <tbody>
              {institutions.map((inst) => (
                <tr key={inst.id}>
                  <Td>
                    <p className="font-medium text-gray-900">{inst.name}</p>
                    <p className="text-xs text-gray-500">/g/{inst.slug}</p>
                  </Td>
                  <Td>{inst.type}</Td>
                  <Td>
                    {inst.director_emails.length > 0 ? (
                      <ul className="text-xs text-gray-600">
                        {inst.director_emails.map((email) => (
                          <li key={email}>{email}</li>
                        ))}
                      </ul>
                    ) : (
                      <span className="text-xs text-gray-400">Sin Director activado</span>
                    )}
                  </Td>
                  <Td>
                    <Badge>{inst.status === "ACTIVA" ? "ACTIVO" : "SUSPENDIDO"}</Badge>
                  </Td>
                  <Td>{formatDate(inst.created_at)}</Td>
                  <Td>
                    <Button
                      variant={inst.status === "ACTIVA" ? "danger" : "secondary"}
                      disabled={updatingId === inst.id}
                      onClick={() => handleToggleStatus(inst)}
                    >
                      {updatingId === inst.id
                        ? "Guardando..."
                        : inst.status === "ACTIVA"
                          ? "Suspender"
                          : "Reactivar"}
                    </Button>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </div>
    </PlataformaShell>
  );
}
