"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AdminShell } from "@/components/AdminShell";
import { Badge, EmptyState, PageHeader, Pagination, Spinner, Table, Td, Th } from "@/components/ui";
import { ApiError, listConversations, type ConversationPublic, type PageMeta } from "@/lib/api";

export default function ConversationsPage() {
  const [items, setItems] = useState<ConversationPublic[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listConversations({ page, page_size: 20 })
      .then((res) => {
        setItems(res.items);
        setMeta(res.meta);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la mensajería."));
  }, [page]);

  return (
    <AdminShell>
      <PageHeader
        title="Mensajería"
        description="Conversaciones con acudientes y docentes de la institución."
      />

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length === 0 && (
          <EmptyState title="Sin conversaciones" description="Ningún acudiente ha iniciado una conversación todavía." />
        )}
        {items && items.length > 0 && (
          <Table>
            <thead>
              <tr>
                <Th>Con</Th>
                <Th>Tipo</Th>
                <Th>No leídos</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id} className="hover:bg-gray-50">
                  <Td>
                    <Link href={`/admin/mensajeria/${c.id}`} className="font-medium text-brand-turquoise-700 hover:underline">
                      {c.counterpart_label}
                    </Link>
                  </Td>
                  <Td>{c.kind === "DIRECTOR_PADRE" ? "Acudiente" : "Docente"}</Td>
                  <Td>{c.unread_count > 0 ? <Badge>{String(c.unread_count)}</Badge> : "—"}</Td>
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
