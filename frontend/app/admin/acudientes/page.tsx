"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AdminShell } from "@/components/AdminShell";
import { Badge, EmptyState, Input, LinkButton, PageHeader, Spinner, Table, Td, Th } from "@/components/ui";
import { ApiError, listGuardians, type GuardianPublic } from "@/lib/api";

export default function GuardiansPage() {
  const [items, setItems] = useState<GuardianPublic[] | null>(null);
  const [q, setQ] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timeout = setTimeout(() => {
      listGuardians({ q: q || undefined, page_size: 50 })
        .then((page) => setItems(page.items))
        .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la lista."));
    }, 250);
    return () => clearTimeout(timeout);
  }, [q]);

  return (
    <AdminShell>
      <PageHeader
        title="Acudientes"
        action={<LinkButton href="/admin/acudientes/nuevo">+ Nuevo acudiente</LinkButton>}
      />

      <div className="mt-4">
        <Input
          placeholder="Buscar por nombre o documento..."
          value={q}
          onChange={(e) => setQ(e.target.value)}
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
          <EmptyState title="Sin acudientes" description="Todavía no hay acudientes registrados." />
        )}
        {items && items.length > 0 && (
          <Table>
            <thead>
              <tr>
                <Th>Nombre</Th>
                <Th>Documento</Th>
                <Th>Contacto</Th>
                <Th>Cuenta</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((g) => (
                <tr key={g.id} className="hover:bg-gray-50">
                  <Td>
                    <Link href={`/admin/acudientes/${g.id}`} className="font-medium text-brand-turquoise-700 hover:underline">
                      {g.first_name} {g.last_name}
                    </Link>
                  </Td>
                  <Td>{g.doc_number}</Td>
                  <Td>{g.email ?? g.phone ?? "—"}</Td>
                  <Td>
                    <Badge>{g.has_account ? "ACTIVO" : "PENDIENTE"}</Badge>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </div>
    </AdminShell>
  );
}
