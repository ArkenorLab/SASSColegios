"use client";

import { useEffect, useState } from "react";
import { PortalShell } from "@/components/PortalShell";
import { ConversationThread } from "@/components/ConversationThread";
import { Alert, PageHeader, Spinner } from "@/components/ui";
import { ApiError, startConversation } from "@/lib/api";
import { useCurrentUser } from "@/lib/useCurrentUser";

export default function MessagesPage() {
  const state = useCurrentUser();
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    startConversation()
      .then((c) => setConversationId(c.id))
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo abrir la conversación."));
  }, []);

  return (
    <PortalShell>
      <PageHeader title="Mensajes" description="Conversación directa con dirección." />

      <div className="mt-4">
        {error && <Alert>{error}</Alert>}
        {!conversationId && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {conversationId && state.status === "ready" && (
          <ConversationThread conversationId={conversationId} currentUserId={state.user.id} />
        )}
      </div>
    </PortalShell>
  );
}
