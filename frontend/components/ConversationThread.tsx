"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { Button, Card, Spinner, Textarea, formatDateTime } from "@/components/ui";
import {
  ApiError,
  listMessages,
  markConversationRead,
  sendMessage,
  type MessagePublic,
} from "@/lib/api";

export function ConversationThread({ conversationId, currentUserId }: { conversationId: number; currentUserId: number }) {
  const [messages, setMessages] = useState<MessagePublic[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  function reload() {
    listMessages(conversationId, { page_size: 100 })
      .then((page) => setMessages([...page.items].reverse()))
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la conversación."));
  }

  useEffect(() => {
    reload();
    markConversationRead(conversationId).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [conversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleSend(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = String(form.get("body") ?? "").trim();
    if (!body) return;
    setSending(true);
    setError(null);
    try {
      await sendMessage(conversationId, body);
      (event.target as HTMLFormElement).reset();
      reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo enviar el mensaje.");
    } finally {
      setSending(false);
    }
  }

  if (!messages) {
    return (
      <div className="flex justify-center py-8">
        <Spinner className="h-6 w-6 text-brand-turquoise-600" />
      </div>
    );
  }

  return (
    <Card className="flex flex-col gap-3">
      <div className="flex max-h-96 flex-col gap-2 overflow-y-auto">
        {messages.length === 0 && <p className="text-sm text-gray-500">Todavía no hay mensajes.</p>}
        {messages.map((m) => {
          const mine = m.sender_id === currentUserId;
          return (
            <div key={m.id} className={`flex ${mine ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-xs rounded-lg px-3 py-2 text-sm ${
                  mine ? "bg-brand-turquoise-600 text-white" : "bg-gray-100 text-gray-800"
                }`}
              >
                <p>{m.body}</p>
                <p className={`mt-1 text-xs ${mine ? "text-white/70" : "text-gray-500"}`}>
                  {formatDateTime(m.sent_at)}
                </p>
              </div>
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={handleSend} className="flex gap-2">
        <Textarea name="body" rows={2} placeholder="Escribe un mensaje..." className="flex-1" />
        <Button type="submit" disabled={sending}>
          Enviar
        </Button>
      </form>
      {error && <p className="text-sm text-brand-red-600">{error}</p>}
    </Card>
  );
}
