"use client";

import { PortalShell } from "@/components/PortalShell";
import { MessagingInbox } from "@/components/MessagingInbox";
import { PageHeader } from "@/components/ui";

export default function MessagesPage() {
  return (
    <PortalShell>
      <PageHeader
        title="Mensajes"
        description="Conversaciones con dirección y con los docentes de tus hijos."
      />
      <div className="mt-4">
        <MessagingInbox />
      </div>
    </PortalShell>
  );
}
