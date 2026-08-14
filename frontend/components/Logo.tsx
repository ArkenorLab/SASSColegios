const SIZES = {
  sm: { circle: "h-8 w-8 text-sm", text: "text-base" },
  md: { circle: "h-10 w-10 text-base", text: "text-lg" },
  lg: { circle: "h-14 w-14 text-xl", text: "text-2xl" },
} as const;

/**
 * Insignia placeholder — reemplazar por el logo real de la guardería el
 * día que exista. El PDF de certificados (`backend/app/services/
 * certificates.py`) dibuja la misma insignia con los mismos colores para
 * que ambos se actualicen juntos.
 *
 * Con `logoUrl` (marca de una institución, Fase 24 — SaaS) se renderiza
 * la imagen real en vez de la insignia; con `primaryColor` sin `logoUrl`,
 * la insignia usa ese color inline en vez del turquí por defecto. Sin
 * ninguno de los dos, Happy Face se ve exactamente igual que siempre.
 */
export function Logo({
  dark = false,
  size = "md",
  className = "",
  name = "Happy Face",
  logoUrl,
  primaryColor,
}: {
  dark?: boolean;
  size?: "sm" | "md" | "lg";
  className?: string;
  name?: string;
  logoUrl?: string | null;
  primaryColor?: string | null;
}) {
  const { circle, text } = SIZES[size];
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      {logoUrl ? (
        // eslint-disable-next-line @next/next/no-img-element -- URL externa pegada por el tenant, no un asset propio de next/image
        <img src={logoUrl} alt={name} className={`shrink-0 rounded-full object-cover ${circle}`} />
      ) : (
        <span
          className={`flex shrink-0 items-center justify-center rounded-full font-bold ${circle} ${
            primaryColor
              ? "text-white"
              : dark
                ? "bg-brand-yellow-500 text-brand-turquoise-900"
                : "bg-brand-turquoise-600 text-brand-yellow-500"
          }`}
          style={primaryColor ? { backgroundColor: primaryColor } : undefined}
        >
          H
        </span>
      )}
      <span className={`font-bold ${text} ${dark ? "text-white" : "text-brand-turquoise-900"}`}>{name}</span>
    </span>
  );
}
