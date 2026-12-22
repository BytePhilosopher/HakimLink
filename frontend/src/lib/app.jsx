import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { get, post } from "./api.js";

// ------------------------------------------------------------ session + meta

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [user, setUser] = useState(undefined); // undefined = still loading
  const [meta, setMeta] = useState(null);

  const refreshMeta = useCallback(async () => setMeta(await get("/meta")), []);

  useEffect(() => {
    Promise.all([get("/session"), get("/meta")])
      .then(([session, metaData]) => {
        setUser(session.user);
        setMeta(metaData);
      })
      .catch(() => setUser(null));
  }, []);

  const login = async (username, password) => {
    const data = await post("/login", { username, password });
    setUser(data.user);
    return data.user;
  };
  const signup = async (fields) => {
    const data = await post("/signup", fields);
    setUser(data.user);
    return data.user;
  };
  const logout = async () => {
    await post("/logout");
    setUser(null);
  };

  return (
    <AppContext.Provider value={{ user, setUser, meta, refreshMeta, login, signup, logout }}>
      {children}
    </AppContext.Provider>
  );
}

export const useApp = () => useContext(AppContext);

// -------------------------------------------------------------------- toasts

const ToastContext = createContext(() => {});

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const nextId = useRef(1);

  const notify = useCallback((message, kind = "success") => {
    const id = nextId.current++;
    setToasts((list) => [...list, { id, message, kind }]);
    setTimeout(() => setToasts((list) => list.filter((t) => t.id !== id)), 6000);
  }, []);

  const styles = {
    success: "border-emerald-200 bg-emerald-50 text-emerald-800",
    error: "border-red-200 bg-red-50 text-red-800",
    info: "border-sky-200 bg-sky-50 text-sky-800",
  };

  return (
    <ToastContext.Provider value={notify}>
      {children}
      <div className="pointer-events-none fixed right-4 bottom-4 left-4 z-50 flex flex-col items-end gap-2 sm:left-auto" aria-live="polite">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`pointer-events-auto w-full max-w-md rounded-lg border px-4 py-3 text-sm shadow-lg ${styles[t.kind]}`}
            role="status"
          >
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);

// ------------------------------------------------------------- data loading

/** Load `path` from the API; `reload()` fetches it again. */
/** Load `path` from the API. With `refreshEvery` (ms) it reloads quietly while the tab is visible. */
export function useApi(path, { refreshEvery } = {}) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    if (!path) return undefined;
    let cancelled = false;
    setState((s) => ({ ...s, loading: true }));
    get(path)
      .then((data) => !cancelled && setState({ data, error: null, loading: false }))
      // A failed background refresh keeps what is already on screen.
      .catch((error) => !cancelled && setState((s) => (s.data && tick ? { ...s, loading: false } : { data: null, error, loading: false })));
    return () => {
      cancelled = true;
    };
  }, [path, tick]);

  useEffect(() => {
    if (!refreshEvery) return undefined;
    const id = setInterval(() => document.visibilityState === "visible" && setTick((n) => n + 1), refreshEvery);
    return () => clearInterval(id);
  }, [refreshEvery]);

  return { ...state, reload: () => setTick((n) => n + 1) };
}

// ---------------------------------------------------------------- formatting

export const birr = (value) => `${Math.round(value).toLocaleString("en-US")} ETB`;
export const km = (value) => (value === null || value === undefined ? "—" : `${value} km`);
