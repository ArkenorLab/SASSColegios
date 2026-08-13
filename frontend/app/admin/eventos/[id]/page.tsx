"use client";

import { useEffect, useState, use } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Badge, Button, Card, PageHeader, Spinner, formatDate } from "@/components/ui";
import { ApiError, changeEventStatus, getEvent, type EventPublic, type EventStatus } from "@/lib/api";

const STATUS_TRANSITIONS: Record<EventStatus, EventStatus[]> = {
  PROGRAMADO: ["CANCELADO", "FINALIZADO"],
  CANCELADO: [],
  FINALIZADO: [],
};

export default function EventDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const eventId = Number(id);

  const [event, setEvent] = useState<EventPublic | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    getEvent(eventId)
      .then(setEvent)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar el evento."));
  }, [eventId]);

  async function handleStatusChange(target: EventStatus) {
    setMessage(null);
    try {
      const updated = await changeEventStatus(eventId, target);
      setEvent(updated);
    } catch (err) {
      setMessage(err instanceof ApiError ? err.message : "No se pudo cambiar el estado.");
    }
  }

  if (error) {
    return (
      <AdminShell>
        <Alert>{error}</Alert>
      </AdminShell>
    );
  }

  if (!event) {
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
      <PageHeader title={event.title} description={formatDate(event.event_date)} action={<Badge>{event.status}</Badge>} />

      <Card className="mt-6 max-w-lg">
        <dl className="grid grid-cols-2 gap-2 text-sm">
          <dt className="text-gray-500">Visibilidad</dt>
          <dd>{event.visibility}</dd>
          <dt className="text-gray-500">Lugar</dt>
          <dd>{event.location ?? "—"}</dd>
          <dt className="text-gray-500">Descripción</dt>
          <dd>{event.description ?? "—"}</dd>
        </dl>

        <h2 className="mt-4 text-sm font-semibold text-gray-700">Cambiar estado</h2>
        <div className="mt-2 flex flex-wrap gap-2">
          {STATUS_TRANSITIONS[event.status].length === 0 && (
            <span className="text-sm text-gray-500">Estado terminal, sin transiciones.</span>
          )}
          {STATUS_TRANSITIONS[event.status].map((target) => (
            <Button key={target} variant="secondary" onClick={() => handleStatusChange(target)}>
              → {target}
            </Button>
          ))}
        </div>
        {message && <p className="mt-2 text-sm text-brand-red-600">{message}</p>}
      </Card>
    </AdminShell>
  );
}
