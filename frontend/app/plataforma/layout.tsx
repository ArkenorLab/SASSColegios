import { CurrentUserProvider } from "@/lib/useCurrentUser";
import type { ReactNode } from "react";

export default function PlataformaLayout({ children }: { children: ReactNode }) {
  return <CurrentUserProvider>{children}</CurrentUserProvider>;
}
