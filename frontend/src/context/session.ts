import { createContext, useContext } from "react";
import type { User, Providers } from "../types";
export const Session = createContext<{
  user: User | null;
  reload: () => Promise<void>;
  logout: () => Promise<void>;
  dark: boolean;
  toggle: () => void;
  providers: Providers;
  model: string;
  choose: (v: string) => void;
  draft: string;
  setDraft: (v: string) => void;
}>(null!);
export const useSession = () => useContext(Session);
