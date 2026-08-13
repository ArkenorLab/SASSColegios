"use client";

import { useEffect, useState } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Badge, EmptyState, Input, PageHeader, Spinner, Table, Td, Th, formatDateTime } from "@/components/ui";
import { ApiError, listAuditLogs, type AuditLogPublic } from "@/lib/api";

export default function AuditLogPage() {
  const [items, setItems] = useState<AuditLogPublic[] | null>(null);
  const [action, setAction] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timeout = setTimeout(() => {
      listAuditLogs({ action: action || undefined, page_size: 100 })
        .then((page) => setItems(page.items))
        .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la auditoría."));
    }, 250);
    return () => clearTimeout(timeout);
  }, [action]);

  return (
    <AdminShell>
      <PageHeader title="Auditoría" description="Registro inmutable de acciones sensibles — nunca se edita ni se borra." />

      <div className="mt-4">
        <Input
          placeholder="Filtrar por acción (ej. student_created)..."
          value={action}
          onChange={(e) => setAction(e.target.value)}
          className="max-w-xs"
        />
      </div>

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length === 0 && <EmptyState title="Sin registros" description="No hay eventos de auditoría para este filtro." />}
        {items && items.length > 0 && (
          <Table>
            <thead>
              <tr>
                <Th>Fecha</Th>
                <Th>Usuario</Th>
                <Th>Acción</Th>
                <Th>Recurso</Th>
                <Th>Resultado</Th>
                <Th>IP</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((log) => (
                <tr key={log.id}>
                  <Td>{formatDateTime(log.created_at)}</Td>
                  <Td>{log.user_email ?? "—"}</Td>
                  <Td>{log.action}</Td>
                  <Td>
                    {log.resource_type}
                    {log.resource_id ? ` #${log.resource_id}` : ""}
                  </Td>
                  <Td>
                    <Badge>{log.result}</Badge>
                  </Td>
                  <Td>{log.ip_address ?? "—"}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </div>
    </AdminShell>
  );
}
