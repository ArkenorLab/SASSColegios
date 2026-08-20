"use client";

import { EstudianteShell } from "@/components/EstudianteShell";
import { MessagingInbox } from "@/components/MessagingInbox";
import { PageHeader } from "@/components/ui";

export default function EstudianteMessagesPage() {
  return (
    <EstudianteShell>
      <PageHeader title="Mensajes" description="Conversaciones con los docentes de tus cursos." />
      <div className="mt-4">
        <MessagingInbox />
      </div>
    </EstudianteShell>
  );
}
