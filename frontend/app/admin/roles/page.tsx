"use client";

import { useEffect, useMemo, useState } from "react";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Button, Card, PageHeader, Spinner } from "@/components/ui";
import {
  ApiError,
  listRoles,
  updateRolePermissions,
  type PermissionPublic,
  type RolePublic,
} from "@/lib/api";

function RoleCard({
  role,
  allPermissions,
  onSaved,
}: {
  role: RolePublic;
  allPermissions: PermissionPublic[];
  onSaved: () => void;
}) {
  const [codes, setCodes] = useState<Set<string>>(new Set(role.permissions.map((p) => p.code)));
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  function toggle(code: string) {
    setError(null);
    setMessage(null);
    setCodes((prev) => {
      const next = new Set(prev);
      if (next.has(code)) {
        next.delete(code);
      } else {
        next.add(code);
      }
      return next;
    });
  }

  async function handleSave() {
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      const updated = await updateRolePermissions(role.id, Array.from(codes));
      setCodes(new Set(updated.permissions.map((p) => p.code)));
      setMessage("Permisos actualizados.");
      onSaved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudieron guardar los permisos.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card className="mb-4">
      <h2 className="font-semibold text-gray-900">{role.name}</h2>
      {role.description && <p className="text-sm text-gray-600">{role.description}</p>}
      <div className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 sm:grid-cols-3">
        {allPermissions.map((permission) => (
          <label key={permission.code} className="flex items-center gap-2 text-sm text-gray-700">
            <input
              type="checkbox"
              checked={codes.has(permission.code)}
              onChange={() => toggle(permission.code)}
              className="h-4 w-4 rounded border-gray-300 text-brand-turquoise-600 focus:ring-brand-turquoise-500"
            />
            {permission.code}
          </label>
        ))}
      </div>
      <div className="mt-3">
        {error && <Alert className="mb-2">{error}</Alert>}
        {message && (
          <Alert variant="success" className="mb-2">
            {message}
          </Alert>
        )}
        <Button onClick={handleSave} disabled={saving}>
          {saving ? "Guardando..." : "Guardar permisos"}
        </Button>
      </div>
    </Card>
  );
}

export default function RolesPage() {
  const [roles, setRoles] = useState<RolePublic[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  function reload() {
    listRoles()
      .then(setRoles)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la lista."));
  }

  useEffect(reload, []);

  const allPermissions = useMemo(() => {
    if (!roles) return [];
    const byCode = new Map<string, PermissionPublic>();
    for (const role of roles) {
      for (const permission of role.permissions) {
        byCode.set(permission.code, permission);
      }
    }
    return Array.from(byCode.values()).sort((a, b) => a.code.localeCompare(b.code));
  }, [roles]);

  return (
    <AdminShell>
      <PageHeader
        title="Roles y permisos"
        description="Qué puede hacer cada rol del sistema. Cambiar esto afecta a todas las cuentas con ese rol de inmediato."
      />

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!roles && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {roles &&
          roles.map((role) => (
            <RoleCard key={role.id} role={role} allPermissions={allPermissions} onSaved={reload} />
          ))}
      </div>
    </AdminShell>
  );
}
