"use client";

import { useEffect, useState } from "react";
import { Pagination, Spinner } from "@/components/ui";
import { getMediaDownloadUrl, listAlbumMedia, type MediaPublic, type PageMeta } from "@/lib/api";

function MediaThumbnail({ albumId, media }: { albumId: number; media: MediaPublic }) {
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    getMediaDownloadUrl(albumId, media.id).then((res) => setUrl(res.url));
  }, [albumId, media.id]);

  if (!url) {
    return (
      <div className="flex aspect-square items-center justify-center rounded-md bg-gray-100">
        <Spinner className="h-5 w-5 text-brand-turquoise-600" />
      </div>
    );
  }

  return (
    <a href={url} target="_blank" rel="noopener noreferrer" className="block aspect-square overflow-hidden rounded-md bg-gray-100">
      {/* eslint-disable-next-line @next/next/no-img-element -- foto servida vía URL firmada temporal, no un asset estático */}
      <img src={url} alt="" className="h-full w-full object-cover" />
    </a>
  );
}

export function MediaGrid({ albumId }: { albumId: number }) {
  const [media, setMedia] = useState<MediaPublic[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);

  useEffect(() => {
    listAlbumMedia(albumId, { page, page_size: 24 }).then((res) => {
      setMedia(res.items);
      setMeta(res.meta);
    });
  }, [albumId, page]);

  if (!media) {
    return (
      <div className="flex justify-center py-8">
        <Spinner className="h-6 w-6 text-brand-turquoise-600" />
      </div>
    );
  }

  if (media.length === 0) {
    return <p className="text-sm text-gray-500">Sin fotos todavía.</p>;
  }

  return (
    <div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {media.map((m) => (
          <MediaThumbnail key={m.id} albumId={albumId} media={m} />
        ))}
      </div>
      {meta && <Pagination page={meta.page} pages={meta.pages} total={meta.total} onPageChange={setPage} />}
    </div>
  );
}
