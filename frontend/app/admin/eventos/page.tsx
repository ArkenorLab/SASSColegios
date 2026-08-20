"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AdminShell } from "@/components/AdminShell";
import {
  Badge,
  EmptyState,
  LinkButton,
  PageHeader,
  Pagination,
  Spinner,
  Table,
  Td,
  Th,
  formatDate,
} from "@/components/ui";
import { ApiError, listEvents, type EventPublic, type PageMeta } from "@/lib/api";

export default function EventsPage() {
  const [items, setItems] = useState<EventPublic[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listEvents({ page, page_size: 20 })
      .then((res) => {
        setItems(res.items);
        setMeta(res.meta);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar los eventos."));
  }, [page]);

  return (
    <AdminShell>
      <PageHeader title="Eventos" action={<LinkButton href="/admin/eventos/nuevo">+ Nuevo evento</LinkButton>} />

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length === 0 && <EmptyState title="Sin eventos" description="Todavía no hay eventos creados." />}
        {items && items.length > 0 && (
          <Table>
            <thead>
              <tr>
                <Th>Título</Th>
                <Th>Fecha</Th>
                <Th>Visibilidad</Th>
                <Th>Estado</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((e) => (
                <tr key={e.id} className="hover:bg-gray-50">
                  <Td>
                    <Link href={`/admin/eventos/${e.id}`} className="font-medium text-brand-turquoise-700 hover:underline">
                      {e.title}
                    </Link>
                  </Td>
                  <Td>{formatDate(e.event_date)}</Td>
                  <Td>{e.visibility}</Td>
                  <Td>
                    <Badge>{e.status}</Badge>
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
