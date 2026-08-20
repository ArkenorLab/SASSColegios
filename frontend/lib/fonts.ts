import { Inter, Lora, Merriweather, Montserrat, Nunito, Poppins, Roboto } from "next/font/google";

/**
 * Catálogo cerrado de fuentes personalizables por institución (Fase 35) —
 * mismas claves que `app.schemas.institution.FONT_CHOICES` en el backend.
 * `next/font/google` empaqueta cada fuente en build time (nunca una
 * petición a Google Fonts en runtime), así que solo estas 7 tienen una
 * variable CSS real disponible — un `font_family` que no esté acá no debería
 * poder guardarse (el backend ya lo rechaza).
 */
const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const poppins = Poppins({ subsets: ["latin"], weight: ["400", "500", "600", "700"], variable: "--font-poppins" });
const nunito = Nunito({ subsets: ["latin"], variable: "--font-nunito" });
const lora = Lora({ subsets: ["latin"], variable: "--font-lora" });
const roboto = Roboto({ subsets: ["latin"], weight: ["400", "500", "700"], variable: "--font-roboto" });
const merriweather = Merriweather({ subsets: ["latin"], weight: ["400", "700"], variable: "--font-merriweather" });
const montserrat = Montserrat({ subsets: ["latin"], variable: "--font-montserrat" });

export const FONT_VARIABLE_CLASSES = [
  inter.variable,
  poppins.variable,
  nunito.variable,
  lora.variable,
  roboto.variable,
  merriweather.variable,
  montserrat.variable,
].join(" ");

export const FONT_OPTIONS: { key: string; label: string }[] = [
  { key: "inter", label: "Inter" },
  { key: "poppins", label: "Poppins" },
  { key: "nunito", label: "Nunito" },
  { key: "lora", label: "Lora" },
  { key: "roboto", label: "Roboto" },
  { key: "merriweather", label: "Merriweather" },
  { key: "montserrat", label: "Montserrat" },
];

const FONT_VARS: Record<string, string> = {
  inter: "var(--font-inter)",
  poppins: "var(--font-poppins)",
  nunito: "var(--font-nunito)",
  lora: "var(--font-lora)",
  roboto: "var(--font-roboto)",
  merriweather: "var(--font-merriweather)",
  montserrat: "var(--font-montserrat)",
};

/** `null`/clave desconocida devuelve `undefined`: cae a la tipografía por defecto de siempre. */
export function fontFamilyCss(fontFamily: string | null | undefined): string | undefined {
  return fontFamily ? FONT_VARS[fontFamily] : undefined;
}
