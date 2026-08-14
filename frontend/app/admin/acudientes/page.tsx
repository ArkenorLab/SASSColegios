"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AdminShell } from "@/components/AdminShell";
import { Badge, EmptyState, Input, LinkButton, PageHeader, Pagination, Spinner, Table, Td, Th } from "@/components/ui";
import { ApiError, listGuardians, type GuardianPublic, type PageMeta } from "@/lib/api";

export default function GuardiansPage() {
  const [items, setItems] = useState<GuardianPublic[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timeout = setTimeout(() => {
      listGuardians({ q: q || undefined, page, page_size: 50 })
        .then((res) => {
          setItems(res.items);
          setMeta(res.meta);
        })
        .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la lista."));
    }, 250);
    return () => clearTimeout(timeout);
  }, [q, page]);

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
          onChange={(e) => {
            setQ(e.target.value);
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
        {meta && <Pagination page={meta.page} pages={meta.pages} total={meta.total} onPageChange={setPage} />}
      </div>
    </AdminShell>
  );
}
