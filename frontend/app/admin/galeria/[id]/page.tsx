"use client";

import { useEffect, useState, use } from "react";
import { AdminShell } from "@/components/AdminShell";
import { MediaGrid } from "@/components/MediaGrid";
import { Alert, Badge, Button, Card, PageHeader, Spinner } from "@/components/ui";
import { ApiError, getAlbum, uploadAlbumMedia, type AlbumPublic } from "@/lib/api";

export default function AlbumDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const albumId = Number(id);

  const [album, setAlbum] = useState<AlbumPublic | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    getAlbum(albumId)
      .then(setAlbum)
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar el álbum."));
  }, [albumId]);

  async function handleUpload() {
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await uploadAlbumMedia(albumId, file);
      setFile(null);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo subir la foto.");
    } finally {
      setUploading(false);
    }
  }

  if (error && !album) {
    return (
      <AdminShell>
        <Alert>{error}</Alert>
      </AdminShell>
    );
  }

  if (!album) {
    return (
      <AdminShell>
        <div className="flex justify-center py-8">
          <Spinner className="h-8 w-8 text-brand-turquoise-600" />
        </div>
      </AdminShell>
    );
  }

  return (
    <AdminShell>
      <PageHeader title={album.name} action={<Badge>{album.privacy}</Badge>} />

      <Card className="mt-6 max-w-md">
        <h2 className="font-semibold text-gray-900">Subir foto</h2>
        <div className="mt-2 flex items-center gap-2">
          <input
            type="file"
            accept=".jpg,.jpeg,.png"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="text-sm"
          />
          <Button variant="secondary" onClick={handleUpload} disabled={!file || uploading}>
            {uploading ? "Subiendo..." : "Subir"}
          </Button>
        </div>
        {error && <p className="mt-2 text-sm text-brand-red-600">{error}</p>}
      </Card>

      <div className="mt-6" key={refreshKey}>
        <MediaGrid albumId={albumId} />
      </div>
    </AdminShell>
  );
}
