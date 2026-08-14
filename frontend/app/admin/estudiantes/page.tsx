"use client";

import { useEffect, useState } from "react";
import { AdminShell } from "@/components/AdminShell";
import {
  Badge,
  EmptyState,
  Input,
  LinkButton,
  PageHeader,
  Pagination,
  Select,
  Spinner,
  Table,
  Td,
  Th,
} from "@/components/ui";
import { ApiError, listStudents, type PageMeta, type StudentListItem, type StudentStatus } from "@/lib/api";
import Link from "next/link";

const STATUSES: StudentStatus[] = ["PREINSCRITO", "MATRICULADO", "ACTIVO", "SUSPENDIDO", "RETIRADO", "GRADUADO"];

export default function StudentsPage() {
  const [items, setItems] = useState<StudentListItem[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState<StudentStatus | "">("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timeout = setTimeout(() => {
      listStudents({ q: q || undefined, status: status || undefined, page, page_size: 50 })
        .then((res) => {
          setItems(res.items);
          setMeta(res.meta);
        })
        .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la lista."));
    }, 250);
    return () => clearTimeout(timeout);
  }, [q, status, page]);

  return (
    <AdminShell>
      <PageHeader
        title="Estudiantes"
        action={<LinkButton href="/admin/estudiantes/nuevo">+ Nuevo estudiante</LinkButton>}
      />

      <div className="mt-4 flex flex-wrap gap-3">
        <Input
          placeholder="Buscar por nombre o documento..."
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
          className="max-w-xs"
        />
        <Select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as StudentStatus | "");
            setPage(1);
          }}
          className="max-w-xs"
        >
          <option value="">Todos los estados</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </Select>
      </div>

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length === 0 && (
          <EmptyState title="Sin estudiantes" description="Todavía no hay estudiantes que coincidan con el filtro." />
        )}
        {items && items.length > 0 && (
          <Table>
            <thead>
              <tr>
                <Th>Nombre</Th>
                <Th>Documento</Th>
                <Th>Edad</Th>
                <Th>Estado</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((s) => (
                <tr key={s.id} className="hover:bg-gray-50">
                  <Td>
                    <Link href={`/admin/estudiantes/${s.id}`} className="font-medium text-brand-turquoise-700 hover:underline">
                      {s.first_name} {s.last_name}
                    </Link>
                  </Td>
                  <Td>{s.doc_number ?? "—"}</Td>
                  <Td>{s.age}</Td>
                  <Td>
                    <Badge>{s.status}</Badge>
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
