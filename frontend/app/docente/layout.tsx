import { CurrentUserProvider } from "@/lib/useCurrentUser";
import type { ReactNode } from "react";

export default function DocenteLayout({ children }: { children: ReactNode }) {
  return <CurrentUserProvider>{children}</CurrentUserProvider>;
}
