import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useApp, useNotifications } from "../lib/app.jsx";

const ICON = {
  booked: { mark: "✓", style: "bg-emerald-100 text-emerald-700" },
  not_matched: { mark: "!", style: "bg-amber-100 text-amber-700" },
  cancelled: { mark: "×", style: "bg-red-100 text-red-700" },
  visited: { mark: "★", style: "bg-emerald-100 text-emerald-700" },
  assigned: { mark: "+", style: "bg-sky-100 text-sky-700" },
  approved: { mark: "✓", style: "bg-emerald-100 text-emerald-700" },
  rejected: { mark: "!", style: "bg-red-100 text-red-700" },
};

function when(iso) {
  const minutes = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (Number.isNaN(minutes)) return "";
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  return new Date(iso).toLocaleDateString();
}

/** Bell with an unread count; opening it shows the latest notifications and marks them read. */
export default function NotificationBell() {
  const { items, unread, markAllRead } = useNotifications();
  const [open, setOpen] = useState(false);
  const box = useRef(null);
  const navigate = useNavigate();
  const { user } = useApp();

  useEffect(() => {
    if (!open) return undefined;
    const close = (e) => box.current && !box.current.contains(e.target) && setOpen(false);
    const escape = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);

  const toggle = () => {
    if (!open && unread) markAllRead();
    setOpen(!open);
  };

  return (
    <div className="relative" ref={box}>
      <button onClick={toggle} className="relative rounded-lg p-2 text-slate-600 hover:bg-slate-100 hover:text-slate-900"
        aria-label={unread ? `Notifications, ${unread} unread` : "Notifications"} aria-expanded={open}>
        <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 17h5l-1.4-1.4A2 2 0 0 1 18 14.2V11a6 6 0 1 0-12 0v3.2a2 2 0 0 1-.6 1.4L4 17h5m6 0a3 3 0 1 1-6 0m6 0H9" />
        </svg>
        {unread > 0 && (
          <span className="absolute -top-0.5 -right-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-xs font-bold text-white">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 z-50 mt-2 w-[min(24rem,calc(100vw-2rem))] overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl">
          <p className="border-b border-slate-100 px-4 py-3 text-sm font-semibold text-slate-900">Notifications</p>
          {items.length === 0 ? (
            <p className="px-4 py-8 text-center text-sm text-slate-500">
              {user.is_doctor
                ? "Nothing yet. We will tell you here about your registration and new visits."
                : "Nothing yet. We will tell you here when a doctor is assigned to your request."}
            </p>
          ) : (
            <ul className="max-h-[28rem] divide-y divide-slate-100 overflow-y-auto">
              {items.map((n) => {
                const icon = ICON[n.kind] ?? ICON.booked;
                return (
                  <li key={n.id}>
                    <button className="flex w-full gap-3 px-4 py-3 text-left hover:bg-slate-50"
                      onClick={() => {
                        setOpen(false);
                        navigate(user.is_doctor ? "/doctor" : "/requests", { state: { fresh: n.request_id } });
                      }}>
                      <span className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-sm font-bold ${icon.style}`}>{icon.mark}</span>
                      <span className="min-w-0">
                        <span className="block text-sm font-semibold text-slate-900">{n.title}</span>
                        <span className="block text-sm text-slate-600">{n.message}</span>
                        <span className="mt-1 block text-xs text-slate-400">{when(n.created)}</span>
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
