"use client";

import { use } from "react";
import { AdminShell } from "@/components/AdminShell";
import { ConversationThread } from "@/components/ConversationThread";
import { PageHeader } from "@/components/ui";
import { useCurrentUser } from "@/lib/useCurrentUser";

export default function ConversationDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const state = useCurrentUser();

  return (
    <AdminShell>
      <PageHeader title={`Conversación #${id}`} />
      <div className="mt-4">
        {state.status === "ready" && (
          <ConversationThread conversationId={Number(id)} currentUserId={state.user.id} />
        )}
      </div>
    </AdminShell>
  );
}
