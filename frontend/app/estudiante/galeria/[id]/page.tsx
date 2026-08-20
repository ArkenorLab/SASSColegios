"use client";

import { useEffect, useState, use } from "react";
import { EstudianteShell } from "@/components/EstudianteShell";
import { MediaGrid } from "@/components/MediaGrid";
import { Alert, PageHeader, Spinner } from "@/components/ui";
import { ApiError, getAlbum, type AlbumPublic } from "@/lib/api";

export default function EstudianteAlbumDetailPage({ params }: { params: Promise<{ id: string }> }) {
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
      <EstudianteShell>
        <Alert>{error}</Alert>
      </EstudianteShell>
    );
  }

  if (!album) {
    return (
      <EstudianteShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </EstudianteShell>
    );
  }

  return (
    <EstudianteShell>
      <PageHeader title={album.name} />
      <div className="mt-6">
        <MediaGrid albumId={albumId} />
      </div>
    </EstudianteShell>
  );
}
