"use client";

import { useEffect, useState } from "react";
import { ConversationThread } from "@/components/ConversationThread";
import { Badge, Button, Card, EmptyState, Spinner } from "@/components/ui";
import {
  ApiError,
  listConversations,
  listMessagingContacts,
  startConversation,
  startConversationWithGuardian,
  startConversationWithStudent,
  startConversationWithTeacher,
  type ConversationPublic,
  type MessagingContacts,
} from "@/lib/api";
import { useCurrentUser } from "@/lib/useCurrentUser";

const KIND_LABELS: Record<string, string> = {
  DIRECTOR_PADRE: "Dirección",
  DIRECTOR_DOCENTE: "Dirección",
  DOCENTE_PADRE: "Acudiente",
  DOCENTE_ESTUDIANTE: "Estudiante",
};

/**
 * Bandeja de mensajería genérica (Fase 41) — un mismo componente para
 * Portal/Docente/Estudiante: antes de esta fase cada rol tenía como
 * máximo UNA conversación (con Dirección), ahora puede tener varias (con
 * Dirección y/o con cada Docente/Acudiente/Estudiante contactado), así
 * que hace falta una bandeja real, no solo abrir el único hilo que había.
 */
export function MessagingInbox() {
  const state = useCurrentUser();
  const [conversations, setConversations] = useState<ConversationPublic[] | null>(null);
  const [contacts, setContacts] = useState<MessagingContacts | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);

  function reloadConversations() {
    listConversations({ page_size: 50 })
      .then((res) => setConversations(res.items))
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la mensajería."));
  }

  useEffect(() => {
    reloadConversations();
    listMessagingContacts()
      .then(setContacts)
      .catch(() => setContacts(null));
  }, []);

  async function handleStart(action: () => Promise<ConversationPublic>) {
    setError(null);
    setStarting(true);
    try {
      const conversation = await action();
      reloadConversations();
      setSelectedId(conversation.id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo iniciar la conversación.");
    } finally {
      setStarting(false);
    }
  }

  if (state.status !== "ready" || conversations === null) {
    return (
      <div className="flex justify-center py-8">
        <Spinner className="h-6 w-6 text-brand-turquoise-600" />
      </div>
    );
  }

  const role = state.user.role;
  const canMessageDirection = role === "PADRE" || role === "DOCENTE";

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      <div className="flex flex-col gap-4 lg:col-span-1">
        <Card>
          <p className="text-sm font-semibold text-gray-900">Nueva conversación</p>
          <div className="mt-3 flex flex-col gap-2">
            {canMessageDirection && (
              <Button
                variant="secondary"
                disabled={starting}
                onClick={() => handleStart(startConversation)}
              >
                Escribir a Dirección
              </Button>
            )}
            {contacts?.teachers.map((t) => (
              <Button
                key={`teacher-${t.user_id}`}
                variant="secondary"
                disabled={starting}
                onClick={() => handleStart(() => startConversationWithTeacher(t.user_id))}
              >
                {t.subject_name} ({t.student_name})
              </Button>
            ))}
            {contacts?.guardians.map((g) => (
              <Button
                key={`guardian-${g.user_id}`}
                variant="secondary"
                disabled={starting}
                onClick={() => handleStart(() => startConversationWithGuardian(g.user_id))}
              >
                Acudiente de {g.student_name} ({g.subject_name})
              </Button>
            ))}
            {contacts?.students.map((s) => (
              <Button
                key={`student-${s.user_id}`}
                variant="secondary"
                disabled={starting}
                onClick={() => handleStart(() => startConversationWithStudent(s.user_id))}
              >
                {s.student_name} ({s.subject_name})
              </Button>
            ))}
            {!canMessageDirection &&
              !contacts?.teachers.length &&
              !contacts?.guardians.length &&
              !contacts?.students.length && (
                <p className="text-xs text-gray-400">
                  Todavía no hay nadie con quien iniciar una conversación nueva.
                </p>
              )}
          </div>
        </Card>

        <Card>
          <p className="text-sm font-semibold text-gray-900">Conversaciones</p>
          <div className="mt-3 flex flex-col gap-1">
            {conversations.length === 0 && (
              <EmptyState title="Sin conversaciones" description="Todavía no tienes ninguna." />
            )}
            {conversations.map((c) => (
              <button
                key={c.id}
                onClick={() => setSelectedId(c.id)}
                className={`flex items-center justify-between rounded-md px-3 py-2 text-left text-sm transition ${
                  selectedId === c.id ? "bg-brand-turquoise-50" : "hover:bg-gray-50"
                }`}
              >
                <span>
                  <span className="font-medium text-gray-900">{c.counterpart_label}</span>
                  {/* Para DIRECTOR_PADRE/DIRECTOR_DOCENTE vistas desde el lado
                      no-Dirección, `counterpart_label` ya es "Dirección" —
                      mostrar también la etiqueta del kind sería redundante. */}
                  {KIND_LABELS[c.kind] && KIND_LABELS[c.kind] !== c.counterpart_label && (
                    <span className="ml-2 text-xs text-gray-400">{KIND_LABELS[c.kind]}</span>
                  )}
                </span>
                {c.unread_count > 0 && <Badge>{String(c.unread_count)}</Badge>}
              </button>
            ))}
          </div>
        </Card>

        {error && <p className="text-sm text-brand-red-600">{error}</p>}
      </div>

      <div className="lg:col-span-2">
        {selectedId === null ? (
          <EmptyState
            title="Ninguna conversación seleccionada"
            description="Elegí una conversación existente o iniciá una nueva."
          />
        ) : (
          <ConversationThread conversationId={selectedId} currentUserId={state.user.id} />
        )}
      </div>
    </div>
  );
}
