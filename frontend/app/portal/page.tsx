"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { PortalShell } from "@/components/PortalShell";
import { Badge, Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { ApiError, listStudents, type StudentListItem } from "@/lib/api";

export default function MyChildrenPage() {
  const [items, setItems] = useState<StudentListItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listStudents({ page_size: 50 })
      .then((page) => setItems(page.items))
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la lista."));
  }, []);

  return (
    <PortalShell>
      <PageHeader title="Mis hijos" description="Solo ves la información de los estudiantes vinculados a tu cuenta." />

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length === 0 && (
          <EmptyState
            title="Sin hijos vinculados"
            description="Si esto no es correcto, contacta a la institución para que verifiquen el vínculo."
          />
        )}
        {items && items.length > 0 && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {items.map((s) => (
              <Link key={s.id} href={`/portal/hijos/${s.id}`}>
                <Card className="transition hover:border-brand-turquoise-400">
                  <p className="font-medium text-gray-900">
                    {s.first_name} {s.last_name}
                  </p>
                  <p className="text-sm text-gray-500">{s.age} años</p>
                  <div className="mt-2">
                    <Badge>{s.status}</Badge>
                  </div>
                </Card>
              </Link>
            ))}
          </div>
        )}
      </div>
    </PortalShell>
  );
}
