"use client";

import { useEffect, useState } from "react";
import { PlataformaShell } from "@/components/PlataformaShell";
import { Alert, Badge, Button, Input, PageHeader, Select, Spinner, Table, Td, Th, formatDate } from "@/components/ui";
import {
  ApiError,
  listPlatformInstitutions,
  updateInstitutionStatus,
  updatePlatformInstitution,
  type PlatformInstitution,
} from "@/lib/api";

export default function PlataformaPage() {
  const [institutions, setInstitutions] = useState<PlatformInstitution[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [updatingId, setUpdatingId] = useState<number | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState("");
  const [editType, setEditType] = useState<"GUARDERIA" | "COLEGIO">("COLEGIO");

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

  function startEditing(institution: PlatformInstitution) {
    setError(null);
    setEditingId(institution.id);
    setEditName(institution.name);
    setEditType(institution.type);
  }

  async function handleSaveEdit(id: number) {
    setError(null);
    setUpdatingId(id);
    try {
      await updatePlatformInstitution(id, { name: editName, type: editType });
      setEditingId(null);
      reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo guardar la edición.");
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
              {institutions.map((inst) => {
                const isEditing = editingId === inst.id;
                return (
                  <tr key={inst.id}>
                    <Td>
                      {isEditing ? (
                        <Input
                          value={editName}
                          onChange={(e) => setEditName(e.target.value)}
                          className="min-w-[10rem]"
                        />
                      ) : (
                        <p className="font-medium text-gray-900">{inst.name}</p>
                      )}
                      {/* El slug (URL de login) nunca se edita acá: ya está
                          repartido a los Directores/Acudientes de esa
                          institución, cambiarlo rompería enlaces guardados. */}
                      <p className="text-xs text-gray-500">/g/{inst.slug}</p>
                    </Td>
                    <Td>
                      {isEditing ? (
                        <Select
                          value={editType}
                          onChange={(e) => setEditType(e.target.value as "GUARDERIA" | "COLEGIO")}
                        >
                          <option value="COLEGIO">COLEGIO</option>
                          <option value="GUARDERIA">GUARDERIA</option>
                        </Select>
                      ) : (
                        inst.type
                      )}
                    </Td>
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
                      <div className="flex flex-col items-start gap-2">
                        {isEditing ? (
                          <div className="flex gap-2">
                            <Button disabled={updatingId === inst.id} onClick={() => handleSaveEdit(inst.id)}>
                              {updatingId === inst.id ? "Guardando..." : "Guardar"}
                            </Button>
                            <Button variant="secondary" onClick={() => setEditingId(null)}>
                              Cancelar
                            </Button>
                          </div>
                        ) : (
                          <Button variant="secondary" onClick={() => startEditing(inst)}>
                            Editar
                          </Button>
                        )}
                        <Button
                          variant={inst.status === "ACTIVA" ? "danger" : "secondary"}
                          disabled={updatingId === inst.id || isEditing}
                          onClick={() => handleToggleStatus(inst)}
                        >
                          {updatingId === inst.id
                            ? "Guardando..."
                            : inst.status === "ACTIVA"
                              ? "Suspender"
                              : "Reactivar"}
                        </Button>
                      </div>
                    </Td>
                  </tr>
                );
              })}
            </tbody>
          </Table>
        )}
      </div>
    </PlataformaShell>
  );
}
