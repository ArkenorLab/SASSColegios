"use client";

import { use, useEffect, useState } from "react";
import { AdminShell } from "@/components/AdminShell";
import { ConversationThread } from "@/components/ConversationThread";
import { PageHeader } from "@/components/ui";
import { getConversation, type ConversationPublic } from "@/lib/api";
import { useCurrentUser } from "@/lib/useCurrentUser";

export default function ConversationDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const state = useCurrentUser();
  const [conversation, setConversation] = useState<ConversationPublic | null>(null);

  useEffect(() => {
    getConversation(Number(id))
      .then(setConversation)
      .catch(() => setConversation(null));
  }, [id]);

  return (
    <AdminShell>
      <PageHeader title={conversation ? conversation.counterpart_label : `Conversación #${id}`} />
      <div className="mt-4">
        {state.status === "ready" && (
          <ConversationThread conversationId={Number(id)} currentUserId={state.user.id} />
        )}
      </div>
    </AdminShell>
  );
}
