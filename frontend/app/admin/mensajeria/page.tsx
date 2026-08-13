"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AdminShell } from "@/components/AdminShell";
import { Badge, EmptyState, PageHeader, Spinner, Table, Td, Th } from "@/components/ui";
import { ApiError, listConversations, type ConversationPublic } from "@/lib/api";

export default function ConversationsPage() {
  const [items, setItems] = useState<ConversationPublic[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listConversations()
      .then(setItems)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la mensajería."));
  }, []);

  return (
    <AdminShell>
      <PageHeader title="Mensajería" description="Conversaciones con los acudientes." />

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
                <Th>Conversación</Th>
                <Th>No leídos</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id} className="hover:bg-gray-50">
                  <Td>
                    <Link href={`/admin/mensajeria/${c.id}`} className="font-medium text-brand-turquoise-700 hover:underline">
                      Conversación #{c.id}
                    </Link>
                  </Td>
                  <Td>{c.unread_count > 0 ? <Badge>{String(c.unread_count)}</Badge> : "—"}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </div>
    </AdminShell>
  );
}
