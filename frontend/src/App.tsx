import { useState, useEffect, lazy, Suspense } from "react";
import {
  Routes,
  Route,
  Navigate,
  useNavigate,
  useLocation,
} from "react-router-dom";
import { Session } from "./context/session";
import { api, refresh, setToken } from "./services/api";
import type { Providers, User } from "./types";
import { Busy } from "./components/Common";
import Landing from "./pages/Landing";
import Auth from "./pages/Auth";
const Chat = lazy(() => import("./pages/Chat"));
const Settings = lazy(() => import("./pages/Settings"));
const Admin = lazy(() => import("./pages/Admin"));
export default function App() {
  const [user, setUser] = useState<User | null>(null),
    [dark, setDark] = useState(localStorage.theme === "dark"),
    [loading, setLoading] = useState(true),
    [draft, setDraft] = useState("");
  const [providers, setProviders] = useState<Providers>({
      models: {},
      default: "",
    }),
    [model, setModel] = useState("");
  const nav = useNavigate();
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [pathname]);
  function choose(v: string) {
    localStorage.model = v;
    setModel(v);
  }
  async function reload() {
    const [profile, models] = await Promise.all([
      api.get("/users/profile"),
      api.get("/providers"),
    ]);
    setUser(profile.data);
    setProviders(models.data);
    choose(
      Object.hasOwn(models.data.models, localStorage.model)
        ? localStorage.model
        : models.data.default,
    );
  }
  function clear() {
    setToken("");
    setUser(null);
    setDraft("");
  }
  useEffect(() => {
    if (!user || !providers.quota) return;
    const refetch = () => void reload().catch(() => {});
    const timer = setTimeout(
      refetch,
      Math.max(5000, Date.parse(providers.quota.resets_at) - Date.now() + 1000),
    );
    window.addEventListener("focus", refetch);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("focus", refetch);
    };
  }, [user, providers]);
  async function logout() {
    await api.post("/auth/logout");
    clear();
    nav("/login");
  }
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  useEffect(() => {
    window.addEventListener("expired", clear);
    refresh()
      .then(reload)
      .catch(() => {})
      .finally(() => setLoading(false));
    return () => window.removeEventListener("expired", clear);
  }, []);
  const wait = (
    <div className="center h-screen">
      <Busy />
    </div>
  );
  const guard = (page: React.ReactNode) =>
    loading ? wait : user ? page : <Navigate to="/login" replace />;
  return (
    <Session.Provider
      value={{
        user,
        reload,
        logout,
        dark,
        toggle: () => setDark(!dark),
        providers,
        model,
        choose,
        draft,
        setDraft,
      }}
    >
      <Suspense fallback={wait}>
        <Routes>
          <Route path="/" element={<Landing />} />
          {["login", "register"].map((k) => (
            <Route
              key={k}
              path={"/" + k}
              element={
                user ? (
                  <Navigate to="/chat" replace />
                ) : (
                  <Auth key={k} register={k === "register"} />
                )
              }
            />
          ))}
          <Route path="/chat/:id?" element={guard(<Chat />)} />
          <Route path="/settings" element={guard(<Settings />)} />
          <Route
            path="/admin/:section?"
            element={guard(
              user?.role === "admin" ? (
                <Admin />
              ) : (
                <Navigate to="/chat" replace />
              ),
            )}
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </Session.Provider>
  );
}
