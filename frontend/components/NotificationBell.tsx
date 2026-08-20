"use client";

import { useEffect, useRef, useState } from "react";
import {
  ApiError,
  getUnreadNotificationCount,
  listNotifications,
  markAllNotificationsRead,
  markNotificationRead,
  type NotificationPublic,
} from "@/lib/api";
import { formatDateTime } from "@/components/ui";

const TYPE_LABELS: Record<string, string> = {
  NUEVO_MENSAJE: "Mensaje nuevo",
  NUEVO_BOLETIN: "Nuevo boletín",
  MENSUALIDAD_GENERADA: "Mensualidad generada",
  MENSUALIDAD_VENCIDA: "Mensualidad vencida",
  NUEVO_EVENTO: "Nuevo evento",
};

function notificationText(n: NotificationPublic): string {
  const summary = n.payload && typeof n.payload.summary === "string" ? n.payload.summary : null;
  return summary ?? TYPE_LABELS[n.type] ?? n.type;
}

/**
 * Campana de notificaciones (Fase 39) — el mismo componente se reutiliza en
 * los 4 shells (Admin/Portal/Docente/Estudiante): cada uno solo ve las
 * suyas, el backend ya filtra por `user_id` sin necesitar ningún permiso
 * de rol (`GET /notifications` acepta cualquier cuenta autenticada).
 */
export function NotificationBell({ dark = false }: { dark?: boolean }) {
  const [open, setOpen] = useState(false);
  const [unread, setUnread] = useState(0);
  const [items, setItems] = useState<NotificationPublic[] | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;
    async function refreshUnread() {
      try {
        const { unread } = await getUnreadNotificationCount();
        if (!cancelled) setUnread(unread);
      } catch {
        // Silencioso: el badge de no leídas no es crítico si una consulta
        // puntual falla, se vuelve a intentar en el próximo intervalo.
      }
    }
    refreshUnread();
    const interval = setInterval(refreshUnread, 30_000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  useEffect(() => {
    function onClickOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  async function toggleOpen() {
    const next = !open;
    setOpen(next);
    if (next) {
      try {
        const page = await listNotifications({ page_size: 10 });
        setItems(page.items);
      } catch (err) {
        setItems(err instanceof ApiError ? [] : []);
      }
    }
  }

  async function handleMarkRead(id: number) {
    try {
      await markNotificationRead(id);
      setItems((prev) => prev?.map((n) => (n.id === id ? { ...n, read_at: new Date().toISOString() } : n)) ?? null);
      setUnread((prev) => Math.max(0, prev - 1));
    } catch {
      // Best-effort: si falla, la campana simplemente no baja el contador.
    }
  }

  async function handleMarkAllRead() {
    try {
      await markAllNotificationsRead();
      setItems((prev) => prev?.map((n) => ({ ...n, read_at: n.read_at ?? new Date().toISOString() })) ?? null);
      setUnread(0);
    } catch {
      // Best-effort, igual que handleMarkRead.
    }
  }

  return (
    <div ref={containerRef} className="relative">
      <button
        onClick={toggleOpen}
        aria-label="Notificaciones"
        className={`relative rounded-full p-2 transition ${
          dark ? "text-white/90 hover:bg-white/10" : "text-gray-600 hover:bg-gray-100"
        }`}
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75} className="h-5 w-5">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M15 17h5l-1.4-1.4A2 2 0 0 1 18 14.2V11a6 6 0 1 0-12 0v3.2a2 2 0 0 1-.6 1.4L4 17h5m6 0v1a3 3 0 1 1-6 0v-1m6 0H9"
          />
        </svg>
        {unread > 0 && (
          <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-brand-red-600 px-1 text-[10px] font-semibold text-white">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>

      {open && (
        <div
          className={`absolute z-20 mt-2 w-80 max-w-[calc(100vw-2rem)] rounded-lg border border-gray-200 bg-white shadow-lg ${
            dark ? "left-0" : "right-0"
          }`}
        >
          <div className="flex items-center justify-between border-b border-gray-100 px-4 py-2">
            <p className="text-sm font-semibold text-gray-900">Notificaciones</p>
            {unread > 0 && (
              <button
                onClick={handleMarkAllRead}
                className="text-xs font-medium text-brand-turquoise-700 hover:underline"
              >
                Marcar todas como leídas
              </button>
            )}
          </div>
          <div className="max-h-96 overflow-y-auto">
            {items === null && <p className="px-4 py-6 text-center text-sm text-gray-400">Cargando…</p>}
            {items !== null && items.length === 0 && (
              <p className="px-4 py-6 text-center text-sm text-gray-400">No tienes notificaciones.</p>
            )}
            {items?.map((n) => (
              <button
                key={n.id}
                onClick={() => handleMarkRead(n.id)}
                className={`block w-full border-b border-gray-50 px-4 py-3 text-left text-sm transition last:border-0 hover:bg-gray-50 ${
                  n.read_at ? "text-gray-500" : "text-gray-900"
                }`}
              >
                <div className="flex items-start gap-2">
                  {!n.read_at && <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-turquoise-600" />}
                  <div className={n.read_at ? "" : "flex-1"}>
                    <p>{notificationText(n)}</p>
                    <p className="mt-0.5 text-xs text-gray-400">{formatDateTime(n.created_at)}</p>
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
