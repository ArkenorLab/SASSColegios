"use client";

import { useEffect, useState } from "react";
import { EstudianteShell } from "@/components/EstudianteShell";
import { Badge, Card, EmptyState, PageHeader, Pagination, Spinner, formatDate } from "@/components/ui";
import { ApiError, listEvents, type EventPublic, type PageMeta } from "@/lib/api";

export default function EstudianteEventsPage() {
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
    <EstudianteShell>
      <PageHeader title="Eventos" />

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length === 0 && <EmptyState title="Sin eventos" description="No hay eventos programados por ahora." />}
        {items && items.length > 0 && (
          <div className="flex flex-col gap-3">
            {items.map((e) => (
              <Card key={e.id}>
                <div className="flex items-start justify-between">
                  <div>
                    <p className="font-medium text-gray-900">{e.title}</p>
                    <p className="text-sm text-gray-500">
                      {formatDate(e.event_date)} {e.location ? `· ${e.location}` : ""}
                    </p>
                    {e.description && <p className="mt-1 text-sm text-gray-600">{e.description}</p>}
                  </div>
                  <Badge>{e.status}</Badge>
                </div>
              </Card>
            ))}
          </div>
        )}
        {meta && <Pagination page={meta.page} pages={meta.pages} total={meta.total} onPageChange={setPage} />}
      </div>
    </EstudianteShell>
  );
}
