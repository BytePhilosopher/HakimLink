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
  const signupDoctor = async (fields) => {
    const data = await post("/signup/doctor", fields);
    setUser(data.user);
    return data.user;
  };
  const logout = async () => {
    await post("/logout");
    setUser(null);
  };

  return (
    <AppContext.Provider value={{ user, setUser, meta, refreshMeta, login, signup, signupDoctor, logout }}>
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

  const notify = useCallback((message, kind = "success", ms = 6000) => {
    const id = nextId.current++;
    setToasts((list) => [...list, { id, message, kind }]);
    setTimeout(() => setToasts((list) => list.filter((t) => t.id !== id)), ms);
  }, []);

  const styles = {
    success: "border-emerald-200 bg-emerald-50 text-emerald-800",
    error: "border-red-200 bg-red-50 text-red-800",
    warning: "border-amber-200 bg-amber-50 text-amber-900",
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

// ------------------------------------------------------------- notifications

/** Toast colour for each notification kind the API sends. */
export const NOTE_TONE = {
  booked: "success", not_matched: "warning", cancelled: "error", visited: "success",
  assigned: "success", approved: "success", rejected: "error",
};

const NotificationsContext = createContext({ items: [], unread: 0, version: 0, markAllRead() {} });
const POLL_MS = 5000;

/**
 * Polls /api/notifications for patient, clinic and health-center accounts.
 * A notification that arrives while the page is open pops up as a toast, and
 * `version` goes up so pages showing requests can reload them.
 */
export function NotificationsProvider({ children }) {
  const { user } = useApp();
  const notify = useToast();
  const [state, setState] = useState({ items: [], unread: 0, version: 0 });
  const seen = useRef(null); // ids already on screen; null until the first load
  const enabled = Boolean(user && !user.is_admin);

  useEffect(() => {
    seen.current = null;
    setState({ items: [], unread: 0, version: 0 });
    if (!enabled) return undefined;
    let cancelled = false;

    const load = async () => {
      let data;
      try {
        data = await get("/notifications");
      } catch {
        return; // try again on the next round
      }
      if (cancelled) return;
      const fresh = data.notifications.filter((n) => !n.read && seen.current && !seen.current.has(n.id));
      if (seen.current === null && data.unread > 0) {
        notify(`You have ${data.unread} new notification${data.unread === 1 ? "" : "s"}. Open the bell to read them.`, "info");
      }
      fresh.slice().reverse().forEach((n) => notify(
        <span><strong className="block">{n.title}</strong>{n.message}</span>,
        NOTE_TONE[n.kind] ?? "info",
        12000,
      ));
      seen.current = new Set(data.notifications.map((n) => n.id));
      setState((s) => ({ items: data.notifications, unread: data.unread, version: s.version + (fresh.length ? 1 : 0) }));
    };

    load();
    const id = setInterval(() => document.visibilityState === "visible" && load(), POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [enabled, user?.username, notify]);

  const markAllRead = useCallback(async () => {
    setState((s) => ({ ...s, unread: 0, items: s.items.map((n) => ({ ...n, read: true })) }));
    try {
      await post("/notifications/read", {});
    } catch {
      /* stays unread on the server; the next poll shows it again */
    }
  }, []);

  return (
    <NotificationsContext.Provider value={{ ...state, markAllRead }}>
      {children}
    </NotificationsContext.Provider>
  );
}

export const useNotifications = () => useContext(NotificationsContext);

/** Call `reload` whenever a new notification arrives. */
export function useReloadOnNotification(reload) {
  const { version } = useNotifications();
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [version]);
}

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
