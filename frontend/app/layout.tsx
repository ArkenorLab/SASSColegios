import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import { FONT_VARIABLE_CLASSES } from "@/lib/fonts";

export const metadata: Metadata = {
  title: "Happy Face",
  description: "Sistema de gestión para guardería y colegio",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es" className={FONT_VARIABLE_CLASSES}>
      <body>{children}</body>
    </html>
  );
}
