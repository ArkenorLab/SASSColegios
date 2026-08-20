"use client";

import { DocenteShell } from "@/components/DocenteShell";
import { MessagingInbox } from "@/components/MessagingInbox";
import { PageHeader } from "@/components/ui";

export default function DocenteMessagesPage() {
  return (
    <DocenteShell>
      <PageHeader
        title="Mensajes"
        description="Conversaciones con dirección, acudientes y estudiantes de tus cursos."
      />
      <div className="mt-4">
        <MessagingInbox />
      </div>
    </DocenteShell>
  );
}
