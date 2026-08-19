"use client";

import { useEffect, useState } from "react";
import { Input } from "@/components/ui";
import { listGuardians, type GuardianPublic } from "@/lib/api";

/**
 * Buscador de acudiente con autocompletar contra `GET /guardians?q=...` —
 * mismo patrón que `StudentPicker` (Fase 23), para no repetir el mismo
 * problema de un `<select>` plano que solo trae la primera página.
 */
export function GuardianPicker({
  onSelect,
  required,
  placeholder = "Buscar acudiente por nombre o documento...",
}: {
  onSelect: (guardian: GuardianPublic | null) => void;
  required?: boolean;
  placeholder?: string;
}) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<GuardianPublic[]>([]);
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState<GuardianPublic | null>(null);

  useEffect(() => {
    const timeout = setTimeout(() => {
      const request = query ? listGuardians({ q: query, page_size: 10 }) : Promise.resolve({ items: [] });
      request.then((page) => setResults(page.items));
    }, 250);
    return () => clearTimeout(timeout);
  }, [query]);

  function handlePick(guardian: GuardianPublic) {
    setSelected(guardian);
    setQuery("");
    setOpen(false);
    onSelect(guardian);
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
          {results.map((g) => (
            <li key={g.id}>
              <button
                type="button"
                className="block w-full px-3 py-2 text-left text-sm text-gray-800 hover:bg-brand-turquoise-50"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => handlePick(g)}
              >
                {g.first_name} {g.last_name}
                <span className="text-gray-500"> — {g.doc_number}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
