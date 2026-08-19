import { CurrentUserProvider } from "@/lib/useCurrentUser";
import type { ReactNode } from "react";

export default function PortalLayout({ children }: { children: ReactNode }) {
  return <CurrentUserProvider>{children}</CurrentUserProvider>;
}
