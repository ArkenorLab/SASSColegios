"use client";

import { useEffect, useState, type FormEvent } from "react";
import { AdminShell } from "@/components/AdminShell";
import {
  Alert,
  Badge,
  Button,
  Card,
  Field,
  Input,
  PageHeader,
  Pagination,
  Select,
  Spinner,
  Table,
  Td,
  Th,
} from "@/components/ui";
import {
  ApiError,
  changeUserStatus,
  forceUserPasswordChange,
  inviteStaffUser,
  listUsers,
  type PageMeta,
  type StaffUserPublic,
  type UserStatus,
} from "@/lib/api";
import { useCurrentUser } from "@/lib/useCurrentUser";

function InviteForm({ onInvited }: { onInvited: () => void }) {
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setSubmitting(true);
    const form = new FormData(event.currentTarget);
    try {
      await inviteStaffUser({
        email: String(form.get("email")),
        role_name: form.get("role_name") as "DIRECTOR" | "DOCENTE",
      });
      (event.target as HTMLFormElement).reset();
      setMessage("Invitación enviada — la persona recibirá un enlace de activación de un solo uso.");
      onInvited();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo enviar la invitación.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Card>
      <h2 className="font-semibold text-gray-900">Invitar a alguien del equipo</h2>
      <form onSubmit={handleSubmit} className="mt-3 grid grid-cols-3 gap-2">
        <Field label="Correo">
          <Input name="email" type="email" required className="col-span-2" />
        </Field>
        <Field label="Rol">
          <Select name="role_name" defaultValue="DOCENTE">
            <option value="DOCENTE">Docente</option>
            <option value="DIRECTOR">Director</option>
          </Select>
        </Field>
        <div className="col-span-3">
          {error && <Alert className="mb-2">{error}</Alert>}
          {message && <Alert variant="success" className="mb-2">{message}</Alert>}
          <Button type="submit" disabled={submitting}>
            {submitting ? "Enviando..." : "Enviar invitación"}
          </Button>
        </div>
      </form>
    </Card>
  );
}

export default function UsersPage() {
  const currentUser = useCurrentUser();
  const [items, setItems] = useState<StaffUserPublic[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState<string | null>(null);

  function reload() {
    listUsers({ page, page_size: 100 })
      .then((res) => {
        setItems(res.items);
        setMeta(res.meta);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la lista."));
  }

  useEffect(reload, [page]);

  async function handleStatusChange(id: number, status: UserStatus) {
    try {
      await changeUserStatus(id, status);
      reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo cambiar el estado.");
    }
  }

  async function handleForcePasswordChange(id: number) {
    try {
      await forceUserPasswordChange(id);
      reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo forzar el cambio de contraseña.");
    }
  }

  return (
    <AdminShell>
      <PageHeader title="Usuarios" description="Cuentas de personal (Director/Docente) — los acudientes se gestionan desde Acudientes." />

      <div className="mt-4">
        <InviteForm onInvited={reload} />
      </div>

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length > 0 && (
          <Table>
            <thead>
              <tr>
                <Th>Correo</Th>
                <Th>Rol</Th>
                <Th>Estado</Th>
                <Th></Th>
              </tr>
            </thead>
            <tbody>
              {items.map((u) => (
                <tr key={u.id}>
                  <Td>{u.email}</Td>
                  <Td>{u.role}</Td>
                  <Td>
                    <Badge>{u.status}</Badge>
                  </Td>
                  <Td>
                    <div className="flex flex-col items-start gap-1">
                      {u.status === "ACTIVO" ? (
                        <button
                          className="text-xs text-brand-red-600 hover:underline"
                          onClick={() => handleStatusChange(u.id, "INACTIVO")}
                        >
                          Desactivar
                        </button>
                      ) : (
                        <button
                          className="text-xs text-brand-turquoise-700 hover:underline"
                          onClick={() => handleStatusChange(u.id, "ACTIVO")}
                        >
                          Reactivar
                        </button>
                      )}
                      {currentUser.status === "ready" && currentUser.user.id !== u.id && (
                        u.must_change_password ? (
                          <span className="text-xs text-gray-400">Cambio de contraseña pendiente</span>
                        ) : (
                          <button
                            className="text-xs text-gray-600 hover:underline"
                            onClick={() => handleForcePasswordChange(u.id)}
                          >
                            Forzar cambio de contraseña
                          </button>
                        )
                      )}
                    </div>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
        {meta && <Pagination page={meta.page} pages={meta.pages} total={meta.total} onPageChange={setPage} />}
      </div>
    </AdminShell>
  );
}
