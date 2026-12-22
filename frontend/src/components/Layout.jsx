import { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useApp, useToast } from "../lib/app.jsx";
import NotificationBell from "./NotificationBell.jsx";
import { Badge } from "./ui.jsx";

const USER_NAV = [
  { to: "/", label: "Home", end: true },
  { to: "/requests/new", label: "Request a doctor" },
  { to: "/requests", label: "My requests", end: true },
  { to: "/doctors", label: "Doctors" },
];
/** Doctors only see their own work; "My profile" appears once the license is verified. */
const doctorNav = (user) => [
  { to: "/doctor", label: "My visits", end: true },
  ...(user.doctor_status === "approved" && user.license ? [{ to: `/doctors/${user.license}`, label: "My profile" }] : []),
  { to: "/account", label: "My account" },
];
const ADMIN_NAV = [
  { to: "/admin", label: "Dashboard", end: true },
  { to: "/admin/requests", label: "Requests" },
  { to: "/admin/doctor-signups", label: "Doctor sign-ups" },
  { to: "/admin/doctors", label: "Doctors" },
  { to: "/admin/activity", label: "Activity" },
  { to: "/admin/users", label: "Accounts" },
];

export function Logo() {
  return (
    <span className="flex items-center gap-2 text-lg font-bold text-slate-900">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">H</span>
      HakimLink
    </span>
  );
}

export default function Layout() {
  const { user, logout } = useApp();
  const notify = useToast();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const nav = user?.is_admin ? ADMIN_NAV : user?.is_doctor ? doctorNav(user) : USER_NAV;

  const onLogout = async () => {
    await logout();
    notify("You have been logged out.", "info");
    navigate("/login");
  };

  const linkClass = ({ isActive }) =>
    `rounded-lg px-3 py-2 text-sm font-medium transition ${
      isActive ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
    }`;

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center gap-6 px-4 py-3">
          <Link to={user.is_admin ? "/admin" : user.is_doctor ? "/doctor" : "/"}><Logo /></Link>
          <nav className="hidden flex-1 gap-1 md:flex">
            {nav.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.end} className={linkClass}>{item.label}</NavLink>
            ))}
          </nav>
          {!user.is_admin && <div className="ml-auto md:order-last md:ml-0"><NotificationBell /></div>}
          <div className={`hidden items-center gap-3 md:flex ${user.is_admin ? "ml-auto" : "md:ml-auto"}`}>
            <Link to="/account" className="text-sm font-medium text-slate-700 hover:text-slate-900">
              {user.name} <Badge tone="role">{user.role_label}</Badge>
            </Link>
            <button onClick={onLogout} className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50">
              Log out
            </button>
          </div>
          <button className={`${user.is_admin ? "ml-auto" : ""} rounded-lg p-2 text-slate-600 hover:bg-slate-100 md:hidden`} onClick={() => setOpen(!open)} aria-label="Menu">
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
              <path strokeLinecap="round" d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>
        </div>
        {open && (
          <nav className="flex flex-col gap-1 border-t border-slate-200 px-4 py-3 md:hidden" onClick={() => setOpen(false)}>
            {nav.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.end} className={linkClass}>{item.label}</NavLink>
            ))}
            {!user.is_doctor && <NavLink to="/account" className={linkClass}>My account</NavLink>}
            <button onClick={onLogout} className="rounded-lg px-3 py-2 text-left text-sm font-medium text-slate-600 hover:bg-slate-100">Log out</button>
          </nav>
        )}
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 py-4 text-center text-xs text-slate-500">
        HakimLink
      </footer>
    </div>
  );
}
