"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { AdminShell } from "@/components/AdminShell";
import { Alert, Badge, Button, Card, EmptyState, Field, Input, PageHeader, Pagination, Select, Spinner } from "@/components/ui";
import { ApiError, createAlbum, listAlbums, listCourses, type AlbumPrivacy, type AlbumPublic, type CoursePublic, type PageMeta } from "@/lib/api";

function NewAlbumForm({ onCreated }: { onCreated: () => void }) {
  const [privacy, setPrivacy] = useState<AlbumPrivacy>("SOLO_PADRES");
  const [courses, setCourses] = useState<CoursePublic[]>([]);
  const [courseIds, setCourseIds] = useState<number[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listCourses().then(setCourses);
  }, []);

  function toggleCourse(id: number) {
    setCourseIds((prev) => (prev.includes(id) ? prev.filter((c) => c !== id) : [...prev, id]));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const form = new FormData(event.currentTarget);
    try {
      await createAlbum({
        name: String(form.get("name")),
        privacy,
        course_ids: privacy === "CURSOS_ESPECIFICOS" ? courseIds : [],
      });
      (event.target as HTMLFormElement).reset();
      setCourseIds([]);
      onCreated();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo crear el álbum.");
    }
  }

  return (
    <Card>
      <h2 className="font-semibold text-gray-900">Nuevo álbum</h2>
      <form onSubmit={handleSubmit} className="mt-3 flex flex-col gap-3">
        <Field label="Nombre">
          <Input name="name" required />
        </Field>
        <Field label="Privacidad">
          <Select value={privacy} onChange={(e) => setPrivacy(e.target.value as AlbumPrivacy)}>
            <option value="PUBLICO">Público</option>
            <option value="SOLO_PADRES">Solo padres</option>
            <option value="CURSOS_ESPECIFICOS">Cursos específicos</option>
          </Select>
        </Field>
        {privacy === "CURSOS_ESPECIFICOS" && (
          <Field label="Cursos">
            <div className="flex flex-col gap-1 rounded-md border border-gray-200 p-2">
              {courses.map((c) => (
                <label key={c.id} className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={courseIds.includes(c.id)} onChange={() => toggleCourse(c.id)} />
                  {c.name}
                </label>
              ))}
            </div>
          </Field>
        )}
        {error && <Alert>{error}</Alert>}
        <div>
          <Button type="submit">Crear álbum</Button>
        </div>
      </form>
    </Card>
  );
}

export default function AlbumsPage() {
  const [items, setItems] = useState<AlbumPublic[] | null>(null);
  const [meta, setMeta] = useState<PageMeta | null>(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);

  function reload(overridePage?: number) {
    listAlbums({ page: overridePage ?? page, page_size: 24 })
      .then((res) => {
        setItems(res.items);
        setMeta(res.meta);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "No se pudo cargar la galería."));
  }

  // eslint-disable-next-line react-hooks/exhaustive-deps -- `reload` se redefine cada render, no es una dependencia real
  useEffect(() => reload(), [page]);

  return (
    <AdminShell>
      <PageHeader
        title="Galería"
        action={<Button onClick={() => setShowForm((v) => !v)}>{showForm ? "Cerrar" : "+ Nuevo álbum"}</Button>}
      />

      {showForm && (
        <div className="mt-4">
          <NewAlbumForm
            onCreated={() => {
              setPage(1);
              reload(1);
              setShowForm(false);
            }}
          />
        </div>
      )}

      {error && <p className="mt-4 text-sm text-brand-red-600">{error}</p>}

      <div className="mt-4">
        {!items && !error && (
          <div className="flex justify-center py-8">
            <Spinner className="h-6 w-6 text-brand-turquoise-600" />
          </div>
        )}
        {items && items.length === 0 && <EmptyState title="Sin álbumes" description="Todavía no hay álbumes creados." />}
        {items && items.length > 0 && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {items.map((album) => (
              <Link key={album.id} href={`/admin/galeria/${album.id}`}>
                <Card className="transition hover:border-brand-turquoise-400">
                  <p className="font-medium text-gray-900">{album.name}</p>
                  <div className="mt-2">
                    <Badge>{album.privacy}</Badge>
                  </div>
                </Card>
              </Link>
            ))}
          </div>
        )}
        {meta && <Pagination page={meta.page} pages={meta.pages} total={meta.total} onPageChange={setPage} />}
      </div>
    </AdminShell>
  );
}
