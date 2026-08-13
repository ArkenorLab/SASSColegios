import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Política de tratamiento de datos — Happy Face",
};

export default function PrivacyPage() {
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-6 px-6 py-16 text-gray-800">
      <Link href="/" className="text-sm text-gray-500 underline hover:text-gray-700">
        ← Volver al inicio
      </Link>

      <h1 className="text-2xl font-semibold text-gray-900">
        Política de tratamiento de datos personales
      </h1>

      <p className="text-sm text-gray-500">
        Este texto es un borrador de ingeniería preparado para cumplir, en
        estructura, con la Ley 1581 de 2012 y el Decreto 1377 de 2013 de
        Colombia. No es un dictamen legal — debe ser revisado y aprobado por
        un abogado antes de usarse en producción real con datos de menores.
      </p>

      <section className="flex flex-col gap-2">
        <h2 className="text-lg font-semibold text-gray-900">
          1. Datos que recolectamos
        </h2>
        <p>
          Recolectamos únicamente los datos necesarios para la gestión
          académica y administrativa del estudiante: identificación, fecha
          de nacimiento, información de contacto, información médica
          relevante (alergias, EPS, contacto de emergencia) y datos de los
          acudientes responsables. No recolectamos datos que no tengan un
          uso operativo directo.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="text-lg font-semibold text-gray-900">
          2. Datos de menores de edad
        </h2>
        <p>
          El tratamiento de datos de niños, niñas y adolescentes se realiza
          siempre en función de su interés superior y respetando sus
          derechos fundamentales, conforme al artículo 12 del Decreto 1377
          de 2013. La autorización para el tratamiento de estos datos —
          incluyendo el uso de fotografías en la galería institucional — la
          otorga el representante legal del menor de forma explícita al
          momento de la matrícula, y queda registrada con fecha y versión
          del texto aceptado.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="text-lg font-semibold text-gray-900">
          3. Uso de la información
        </h2>
        <p>
          La información se usa exclusivamente para la operación de la
          institución: matrícula, seguimiento académico, cobro de
          mensualidades y comunicación con los acudientes. Nunca se vende ni
          se comparte con terceros ajenos a la institución, salvo obligación
          legal.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="text-lg font-semibold text-gray-900">
          4. Derechos del titular
        </h2>
        <p>
          El representante legal del estudiante puede, en cualquier momento,
          solicitar acceso, corrección o eliminación de los datos de su
          hijo o hija, contactando directamente a la institución. Estas
          solicitudes se atienden conforme al derecho de habeas data.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="text-lg font-semibold text-gray-900">
          5. Seguridad de la información
        </h2>
        <p>
          El acceso a los datos está restringido por rol: un acudiente solo
          puede consultar la información de sus propios hijos vinculados.
          Todas las acciones sensibles sobre estos datos quedan registradas
          en un historial de auditoría.
        </p>
      </section>
    </main>
  );
}
