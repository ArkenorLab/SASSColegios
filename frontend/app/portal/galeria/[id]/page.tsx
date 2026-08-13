"use client";

import { useEffect, useState, use } from "react";
import { PortalShell } from "@/components/PortalShell";
import { MediaGrid } from "@/components/MediaGrid";
import { Alert, PageHeader, Spinner } from "@/components/ui";
import { ApiError, getAlbum, type AlbumPublic } from "@/lib/api";

export default function PortalAlbumDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const albumId = Number(id);

  const [album, setAlbum] = useState<AlbumPublic | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getAlbum(albumId)
      .then(setAlbum)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar el álbum."));
  }, [albumId]);

  if (error) {
    return (
      <PortalShell>
        <Alert>{error}</Alert>
      </PortalShell>
    );
  }

  if (!album) {
    return (
      <PortalShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </PortalShell>
    );
  }

  return (
    <PortalShell>
      <PageHeader title={album.name} />
      <div className="mt-6">
        <MediaGrid albumId={albumId} />
      </div>
    </PortalShell>
  );
}
