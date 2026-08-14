"use client";

import { useEffect, useState } from "react";
import { Input } from "@/components/ui";
import { listStudents, type StudentListItem } from "@/lib/api";

/**
 * Buscador de estudiante con autocompletar contra `GET /students?q=...`.
 * Reemplaza al `<select>` plano que antes solo traía los primeros 100
 * estudiantes (con 500+ en la institución, la mayoría no aparecían).
 */
export function StudentPicker({
  onSelect,
  required,
  placeholder = "Buscar estudiante por nombre o documento...",
}: {
  onSelect: (student: StudentListItem | null) => void;
  required?: boolean;
  placeholder?: string;
}) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<StudentListItem[]>([]);
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState<StudentListItem | null>(null);

  useEffect(() => {
    const timeout = setTimeout(() => {
      const request = query ? listStudents({ q: query, page_size: 10 }) : Promise.resolve({ items: [] });
      request.then((page) => setResults(page.items));
    }, 250);
    return () => clearTimeout(timeout);
  }, [query]);

  function handlePick(student: StudentListItem) {
    setSelected(student);
    setQuery("");
    setOpen(false);
    onSelect(student);
  }

  function handleInputChange(value: string) {
    setQuery(value);
    setOpen(true);
    if (selected) {
      setSelected(null);
      onSelect(null);
    }
  }

  return (
    <div className="relative">
      <Input
        value={open || !selected ? query : `${selected.first_name} ${selected.last_name}`}
        onChange={(e) => handleInputChange(e.target.value)}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        placeholder={placeholder}
        required={required && !selected}
      />
      {open && results.length > 0 && (
        <ul className="absolute z-10 mt-1 max-h-56 w-full overflow-auto rounded-md border border-gray-200 bg-white shadow-md">
          {results.map((s) => (
            <li key={s.id}>
              <button
                type="button"
                className="block w-full px-3 py-2 text-left text-sm text-gray-800 hover:bg-brand-turquoise-50"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => handlePick(s)}
              >
                {s.first_name} {s.last_name}
                {s.doc_number && <span className="text-gray-500"> — {s.doc_number}</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
