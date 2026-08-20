import { CurrentUserProvider } from "@/lib/useCurrentUser";
import type { ReactNode } from "react";

export default function EstudianteLayout({ children }: { children: ReactNode }) {
  return <CurrentUserProvider>{children}</CurrentUserProvider>;
}
