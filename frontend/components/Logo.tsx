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
 */
export function Logo({
  dark = false,
  size = "md",
  className = "",
}: {
  dark?: boolean;
  size?: "sm" | "md" | "lg";
  className?: string;
}) {
  const { circle, text } = SIZES[size];
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <span
        className={`flex shrink-0 items-center justify-center rounded-full font-bold ${circle} ${
          dark
            ? "bg-brand-yellow-500 text-brand-turquoise-900"
            : "bg-brand-turquoise-600 text-brand-yellow-500"
        }`}
      >
        H
      </span>
      <span className={`font-bold ${text} ${dark ? "text-white" : "text-brand-turquoise-900"}`}>
        Happy Face
      </span>
    </span>
  );
}
