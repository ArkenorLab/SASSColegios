"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { PortalShell } from "@/components/PortalShell";
import { Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { ApiError, listAlbums, type AlbumPublic } from "@/lib/api";

export default function PortalAlbumsPage() {
  const [items, setItems] = useState<AlbumPublic[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listAlbums()
      .then(setItems)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la galería."));
  }, []);

  return (
    <PortalShell>
      <PageHeader title="Galería" />

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length === 0 && <EmptyState title="Sin álbumes" description="Todavía no hay fotos publicadas." />}
        {items && items.length > 0 && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {items.map((album) => (
              <Link key={album.id} href={`/portal/galeria/${album.id}`}>
                <Card className="transition hover:border-brand-turquoise-400">
                  <p className="font-medium text-gray-900">{album.name}</p>
                </Card>
              </Link>
            ))}
          </div>
        )}
      </div>
    </PortalShell>
  );
}
