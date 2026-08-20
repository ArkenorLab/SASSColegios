"use client";

import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { Button, Card, Spinner, Textarea, formatDateTime } from "@/components/ui";
import {
  ApiError,
  getMessageAttachmentDownloadUrl,
  listMessages,
  markConversationRead,
  sendMessage,
  type MessagePublic,
} from "@/lib/api";

function AttachmentLink({
  conversationId,
  message,
  mine,
}: {
  conversationId: number;
  message: MessagePublic;
  mine: boolean;
}) {
  const [downloading, setDownloading] = useState(false);

  async function handleDownload() {
    setDownloading(true);
    try {
      const { url } = await getMessageAttachmentDownloadUrl(conversationId, message.id);
      window.open(url, "_blank", "noopener,noreferrer");
    } finally {
      setDownloading(false);
    }
  }

  return (
    <button
      onClick={handleDownload}
      disabled={downloading}
      className={`mt-1 flex items-center gap-1 text-xs underline ${mine ? "text-white/90" : "text-brand-turquoise-700"}`}
    >
      📎 {message.attachment_filename}
    </button>
  );
}

/**
 * Formulario de envío, aparte del hilo (Fase 42) — vive en su propio
 * componente, montado con `key={conversationId}` desde el padre, para que
 * cambiar de conversación reinicie el archivo elegido/el texto a medio
 * escribir de la forma más simple posible: un remount de React, no un
 * `setState` manual dentro de un efecto (evitaba cascading renders).
 */
function MessageComposer({
  conversationId,
  onSent,
}: {
  conversationId: number;
  onSent: () => void;
}) {
  const [sending, setSending] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setSelectedFile(event.target.files?.[0] ?? null);
  }

  async function handleSend(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = String(form.get("body") ?? "").trim();
    if (!body && !selectedFile) return;
    setSending(true);
    setError(null);
    try {
      await sendMessage(conversationId, { body: body || undefined, file: selectedFile ?? undefined });
      (event.target as HTMLFormElement).reset();
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      onSent();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo enviar el mensaje.");
    } finally {
      setSending(false);
    }
  }

  return (
    <form onSubmit={handleSend} className="flex flex-col gap-2">
      {selectedFile && (
        <div className="flex items-center justify-between rounded-md bg-gray-50 px-3 py-1.5 text-xs text-gray-600">
          <span>📎 {selectedFile.name}</span>
          <button
            type="button"
            onClick={() => {
              setSelectedFile(null);
              if (fileInputRef.current) fileInputRef.current.value = "";
            }}
            className="text-brand-red-600 hover:underline"
          >
            Quitar
          </button>
        </div>
      )}
      <div className="flex gap-2">
        <Textarea name="body" rows={2} placeholder="Escribe un mensaje..." className="flex-1" />
        <div className="flex flex-col gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept="application/pdf,image/jpeg,image/png"
            onChange={handleFileChange}
            className="hidden"
            id={`attachment-${conversationId}`}
          />
          <label
            htmlFor={`attachment-${conversationId}`}
            className="cursor-pointer rounded-md border border-gray-300 px-3 py-2 text-center text-sm text-gray-600 hover:bg-gray-50"
            title="Adjuntar archivo (PDF, JPG o PNG)"
          >
            📎
          </label>
          <Button type="submit" disabled={sending}>
            Enviar
          </Button>
        </div>
      </div>
      {error && <p className="text-sm text-brand-red-600">{error}</p>}
    </form>
  );
}

export function ConversationThread({ conversationId, currentUserId }: { conversationId: number; currentUserId: number }) {
  const [messages, setMessages] = useState<MessagePublic[] | null>(null);
  const [error, setError] = useState<string | null>(null);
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
                {m.body && <p>{m.body}</p>}
                {m.attachment_filename && (
                  <AttachmentLink conversationId={conversationId} message={m} mine={mine} />
                )}
                <p className={`mt-1 text-xs ${mine ? "text-white/70" : "text-gray-500"}`}>
                  {formatDateTime(m.sent_at)}
                </p>
              </div>
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>

      <MessageComposer key={conversationId} conversationId={conversationId} onSent={reload} />
      {error && <p className="text-sm text-brand-red-600">{error}</p>}
    </Card>
  );
}
