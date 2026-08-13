"use client";

import { useEffect, useState, use } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Badge, Button, Card, PageHeader, Spinner, Table, Td, Th } from "@/components/ui";
import {
  ApiError,
  changeEnrollmentStatus,
  getEnrollment,
  listEnrollmentDocuments,
  updateEnrollmentDocumentStatus,
  type EnrollmentDocumentPublic,
  type EnrollmentDocumentStatus,
  type EnrollmentPublic,
  type EnrollmentStatus,
} from "@/lib/api";

const STATUS_TRANSITIONS: Record<EnrollmentStatus, EnrollmentStatus[]> = {
  PRE_MATRICULA: ["PENDIENTE", "MATRICULADO", "CANCELADO"],
  PENDIENTE: ["MATRICULADO", "CANCELADO"],
  MATRICULADO: ["RETIRADO"],
  CANCELADO: [],
  RETIRADO: [],
};

const DOC_STATUSES: EnrollmentDocumentStatus[] = ["PENDIENTE", "SUBIDO", "APROBADO", "RECHAZADO"];

export default function EnrollmentDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const enrollmentId = Number(id);

  const [enrollment, setEnrollment] = useState<EnrollmentPublic | null>(null);
  const [documents, setDocuments] = useState<EnrollmentDocumentPublic[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  function reload() {
    getEnrollment(enrollmentId)
      .then(setEnrollment)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la matrícula."));
    listEnrollmentDocuments(enrollmentId).then(setDocuments);
  }

  useEffect(reload, [enrollmentId]);

  async function handleStatusChange(target: EnrollmentStatus) {
    setMessage(null);
    try {
      const updated = await changeEnrollmentStatus(enrollmentId, target);
      setEnrollment(updated);
      setMessage(`Estado actualizado a ${target}.`);
    } catch (err) {
      setMessage(err instanceof ApiError ? err.message : "No se pudo cambiar el estado.");
    }
  }

  async function handleDocStatus(documentTypeId: number, status: EnrollmentDocumentStatus) {
    await updateEnrollmentDocumentStatus(enrollmentId, documentTypeId, status);
    listEnrollmentDocuments(enrollmentId).then(setDocuments);
  }

  if (error) {
    return (
      <AdminShell>
        <Alert>{error}</Alert>
      </AdminShell>
    );
  }

  if (!enrollment) {
    return (
      <AdminShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </AdminShell>
    );
  }

  return (
    <AdminShell>
      <PageHeader
        title={`Matrícula #${enrollment.id}`}
        description={`Estudiante #${enrollment.student_id} · Curso #${enrollment.course_id}`}
        action={<Badge>{enrollment.status}</Badge>}
      />

      <Card className="mt-6 max-w-lg">
        <h2 className="font-semibold text-gray-900">Cambiar estado</h2>
        <div className="mt-2 flex flex-wrap gap-2">
          {STATUS_TRANSITIONS[enrollment.status].length === 0 && (
            <span className="text-sm text-gray-500">Estado terminal, sin transiciones.</span>
          )}
          {STATUS_TRANSITIONS[enrollment.status].map((target) => (
            <Button key={target} variant="secondary" onClick={() => handleStatusChange(target)}>
              → {target}
            </Button>
          ))}
        </div>
        {message && <p className="mt-2 text-sm text-gray-600">{message}</p>}
      </Card>

      <Card className="mt-6">
        <h2 className="font-semibold text-gray-900">Checklist de documentos</h2>
        {documents.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Sin documentos configurados.</p>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Documento</Th>
                <Th>Estado</Th>
                <Th>Cambiar a</Th>
              </tr>
            </thead>
            <tbody>
              {documents.map((doc) => (
                <tr key={doc.document_type.id}>
                  <Td>{doc.document_type.name}</Td>
                  <Td>
                    <Badge>{doc.status}</Badge>
                  </Td>
                  <Td>
                    <div className="flex gap-2">
                      {DOC_STATUSES.filter((s) => s !== doc.status).map((s) => (
                        <button
                          key={s}
                          className="text-xs text-brand-turquoise-700 hover:underline"
                          onClick={() => handleDocStatus(doc.document_type.id, s)}
                        >
                          {s}
                        </button>
                      ))}
                    </div>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>
    </AdminShell>
  );
}
