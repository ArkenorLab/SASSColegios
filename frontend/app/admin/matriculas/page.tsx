"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AdminShell } from "@/components/AdminShell";
import { Badge, EmptyState, LinkButton, PageHeader, Pagination, Select, Spinner, Table, Td, Th } from "@/components/ui";
import {
  ApiError,
  listAcademicYears,
  listCourses,
  listEnrollments,
  listStudents,
  type AcademicYearPublic,
  type CoursePublic,
  type EnrollmentPublic,
  type EnrollmentStatus,
  type PageMeta,
  type StudentListItem,
} from "@/lib/api";

const STATUSES: EnrollmentStatus[] = ["PRE_MATRICULA", "PENDIENTE", "MATRICULADO", "CANCELADO", "RETIRADO"];

export default function EnrollmentsPage() {
  const [years, setYears] = useState<AcademicYearPublic[]>([]);
  const [yearId, setYearId] = useState<number | "">("");
  const [status, setStatus] = useState<EnrollmentStatus | "">("");
  const [items, setItems] = useState<EnrollmentPublic[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);
  const [courses, setCourses] = useState<Record<number, CoursePublic>>({});
  const [students, setStudents] = useState<Record<number, StudentListItem>>({});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listAcademicYears().then((data) => {
      setYears(data);
      const current = data.find((y) => y.is_current);
      if (current) setYearId(current.id);
    });
    listStudents({ page_size: 100 }).then((page) => {
      setStudents(Object.fromEntries(page.items.map((s) => [s.id, s])));
    });
  }, []);

  useEffect(() => {
    listEnrollments({
      academic_year_id: yearId || undefined,
      status: status || undefined,
      page,
      page_size: 100,
    })
      .then((res) => {
        setItems(res.items);
        setMeta(res.meta);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la lista."));
    if (yearId) {
      listCourses({ academic_year_id: yearId }).then((data) =>
        setCourses(Object.fromEntries(data.map((c) => [c.id, c]))),
      );
    }
  }, [yearId, status, page]);

  return (
    <AdminShell>
      <PageHeader
        title="Matrículas"
        action={<LinkButton href="/admin/matriculas/nuevo">+ Nueva matrícula</LinkButton>}
      />

      <div className="mt-4 flex flex-wrap gap-3">
        <Select
          value={yearId}
          onChange={(e) => {
            setYearId(e.target.value ? Number(e.target.value) : "");
            setPage(1);
          }}
          className="max-w-[10rem]"
        >
          <option value="">Todos los años</option>
          {years.map((y) => (
            <option key={y.id} value={y.id}>
              {y.year}
            </option>
          ))}
        </Select>
        <Select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as EnrollmentStatus | "");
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
        {items && items.length === 0 && <EmptyState title="Sin matrículas" description="No hay matrículas para este filtro." />}
        {items && items.length > 0 && (
          <Table>
            <thead>
              <tr>
                <Th>Estudiante</Th>
                <Th>Curso</Th>
                <Th>Estado</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((e) => (
                <tr key={e.id} className="hover:bg-gray-50">
                  <Td>
                    <Link href={`/admin/matriculas/${e.id}`} className="font-medium text-brand-turquoise-700 hover:underline">
                      {students[e.student_id]
                        ? `${students[e.student_id].first_name} ${students[e.student_id].last_name}`
                        : `Estudiante #${e.student_id}`}
                    </Link>
                  </Td>
                  <Td>{courses[e.course_id]?.name ?? `Curso #${e.course_id}`}</Td>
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
