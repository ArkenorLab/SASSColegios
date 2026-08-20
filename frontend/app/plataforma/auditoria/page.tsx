"use client";

import { useEffect, useState } from "react";
import { PlataformaShell } from "@/components/PlataformaShell";
import {
  Badge,
  EmptyState,
  Input,
  PageHeader,
  Pagination,
  Spinner,
  Table,
  Td,
  Th,
  formatDateTime,
} from "@/components/ui";
import { ApiError, listPlatformAuditLogs, type PageMeta, type PlatformAuditLogPublic } from "@/lib/api";

export default function PlatformAuditLogPage() {
  const [items, setItems] = useState<PlatformAuditLogPublic[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);
  const [action, setAction] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timeout = setTimeout(() => {
      listPlatformAuditLogs({ action: action || undefined, page, page_size: 100 })
        .then((res) => {
          setItems(res.items);
          setMeta(res.meta);
        })
        .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la auditoría."));
    }, 250);
    return () => clearTimeout(timeout);
  }, [action, page]);

  return (
    <PlataformaShell>
      <PageHeader
        title="Auditoría de plataforma"
        description="Acciones de todas las instituciones — a diferencia de la auditoría de un Director, que solo ve la suya."
      />

      <div className="mt-4">
        <Input
          placeholder="Filtrar por acción (ej. institution_status_changed)..."
          value={action}
          onChange={(e) => {
            setAction(e.target.value);
            setPage(1);
          }}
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
        {items && items.length === 0 && (
          <EmptyState title="Sin registros" description="No hay eventos de auditoría para este filtro." />
        )}
        {items && items.length > 0 && (
          <Table>
            <thead>
              <tr>
                <Th>Fecha</Th>
                <Th>Institución</Th>
                <Th>Usuario</Th>
                <Th>Acción</Th>
                <Th>Recurso</Th>
                <Th>Resultado</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((log) => (
                <tr key={log.id}>
                  <Td>{formatDateTime(log.created_at)}</Td>
                  <Td>{log.institution_name ?? "—"}</Td>
                  <Td>{log.user_email ?? "—"}</Td>
                  <Td>{log.action}</Td>
                  <Td>
                    {log.resource_type}
                    {log.resource_id ? ` #${log.resource_id}` : ""}
                  </Td>
                  <Td>
                    <Badge>{log.result}</Badge>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
        {meta && <Pagination page={meta.page} pages={meta.pages} total={meta.total} onPageChange={setPage} />}
      </div>
    </PlataformaShell>
  );
}
