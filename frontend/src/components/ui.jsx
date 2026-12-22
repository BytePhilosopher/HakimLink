import { Link } from "react-router-dom";
import { STATUS_TEXT } from "../lib/plain.js";

// ------------------------------------------------------------------ buttons

const BUTTON = {
  primary: "bg-brand-600 text-white hover:bg-brand-700 shadow-sm",
  secondary: "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 shadow-sm",
  danger: "bg-red-600 text-white hover:bg-red-700 shadow-sm",
  ghost: "text-slate-600 hover:bg-slate-100",
};
const SIZE = { sm: "px-3 py-1.5 text-xs", md: "px-4 py-2 text-sm" };

export function Button({ variant = "primary", size = "md", busy, className = "", children, ...props }) {
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-lg font-semibold transition
        disabled:cursor-not-allowed disabled:opacity-50 ${BUTTON[variant]} ${SIZE[size]} ${className}`}
      disabled={busy || props.disabled}
      {...props}
    >
      {busy && <Spinner className="h-4 w-4" />}
      {children}
    </button>
  );
}

export function ButtonLink({ variant = "primary", size = "md", className = "", ...props }) {
  return (
    <Link
      className={`inline-flex items-center justify-center gap-2 rounded-lg font-semibold transition
        ${BUTTON[variant]} ${SIZE[size]} ${className}`}
      {...props}
    />
  );
}

export function Spinner({ className = "h-5 w-5" }) {
  return (
    <svg className={`animate-spin ${className}`} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="10" stroke="currentColor" strokeOpacity=".25" strokeWidth="4" />
      <path d="M22 12a10 10 0 0 1-10 10" stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
    </svg>
  );
}

// -------------------------------------------------------------------- forms

export function Field({ label, error, hint, children, htmlFor }) {
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={htmlFor} className="block text-sm font-semibold text-slate-700">
          {label}
        </label>
      )}
      {children}
      {error && <p className="text-sm font-medium text-red-600">{error}</p>}
      {hint && !error && <p className="text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

export function TextInput({ label, name, error, hint, ...props }) {
  return (
    <Field label={label} error={error} hint={hint} htmlFor={name}>
      <input id={name} name={name} className={`input ${error ? "input-error" : ""}`} {...props} />
    </Field>
  );
}

export function SelectInput({ label, name, error, hint, options, placeholder, ...props }) {
  return (
    <Field label={label} error={error} hint={hint} htmlFor={name}>
      <select id={name} name={name} className={`input ${error ? "input-error" : ""}`} {...props}>
        {placeholder && <option value="">{placeholder}</option>}
        {options.map((option) =>
          typeof option === "string" ? (
            <option key={option} value={option}>{option}</option>
          ) : (
            <option key={option.value} value={option.value}>{option.label}</option>
          ),
        )}
      </select>
    </Field>
  );
}

/** Large radio cards: options = [{value, label, hint}] */
export function ChoiceCards({ name, value, onChange, options, error, columns = 3 }) {
  return (
    <div>
      <div className={`grid gap-3 ${columns === 2 ? "sm:grid-cols-2" : "sm:grid-cols-3"}`}>
        {options.map((option) => {
          const checked = String(value) === String(option.value);
          return (
            <label
              key={option.value}
              className={`flex cursor-pointer gap-3 rounded-lg border p-3 transition ${
                checked ? "border-brand-600 bg-brand-50 ring-2 ring-brand-100" : "border-slate-200 bg-white hover:border-brand-500"
              }`}
            >
              <input
                type="radio"
                name={name}
                value={option.value}
                checked={checked}
                onChange={() => onChange(option.value)}
                className="mt-1 accent-brand-600"
              />
              <span>
                <span className="block text-sm font-semibold text-slate-800">{option.label}</span>
                {option.hint && <span className="block text-xs text-slate-500">{option.hint}</span>}
              </span>
            </label>
          );
        })}
      </div>
      {error && <p className="mt-1.5 text-sm font-medium text-red-600">{error}</p>}
    </div>
  );
}

export function FormAlert({ error }) {
  if (!error) return null;
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800" role="alert">
      {error.message}
    </div>
  );
}

// --------------------------------------------------------------- display

const BADGE = {
  waiting: "bg-amber-50 text-amber-700 ring-amber-600/20",
  booked: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  visited: "bg-sky-50 text-sky-700 ring-sky-600/20",
  visit: "bg-sky-50 text-sky-700 ring-sky-600/20",
  "not matched": "bg-red-50 text-red-700 ring-red-600/20",
  withdrawn: "bg-slate-100 text-slate-600 ring-slate-500/20",
  cancelled: "bg-slate-100 text-slate-600 ring-slate-500/20",
  Emergency: "bg-red-50 text-red-700 ring-red-600/20",
  Urgent: "bg-amber-50 text-amber-700 ring-amber-600/20",
  Routine: "bg-sky-50 text-sky-700 ring-sky-600/20",
  verified: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  unverified: "bg-red-50 text-red-700 ring-red-600/20",
  booking: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  cancellation: "bg-amber-50 text-amber-700 ring-amber-600/20",
  removal: "bg-red-50 text-red-700 ring-red-600/20",
  role: "bg-brand-50 text-brand-700 ring-brand-600/20",
};

export function Badge({ tone, children }) {
  return (
    <span className={`inline-flex shrink-0 items-center whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${BADGE[tone] ?? BADGE.withdrawn}`}>
      {children}
    </span>
  );
}

export const VerifiedBadge = ({ verified }) =>
  verified ? <Badge tone="verified">✓ License checked</Badge> : <Badge tone="unverified">License not checked</Badge>;

export function Rating({ value }) {
  if (!value) return <span className="text-slate-400">No ratings</span>;
  return (
    <span className="whitespace-nowrap">
      <span className="text-amber-500">★</span> {value.toFixed(1)}
    </span>
  );
}

export function Card({ title, action, children, className = "", padded = true }) {
  return (
    <section className={`min-w-0 rounded-xl border border-slate-200 bg-white shadow-sm ${padded ? "p-5" : ""} ${className}`}>
      {(title || action) && (
        <div className={`flex items-center justify-between gap-3 ${padded ? "mb-4" : "px-5 pt-5 pb-3"}`}>
          {title && <h2 className="text-base font-semibold text-slate-900">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

export function Stat({ label, value, to, tone = "text-slate-900" }) {
  const body = (
    <>
      <div className={`text-3xl font-bold ${tone}`}>{value}</div>
      <div className="mt-1 text-sm text-slate-500">{label}</div>
    </>
  );
  const cls = "block rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition";
  return to ? <Link to={to} className={`${cls} hover:border-brand-500`}>{body}</Link> : <div className={cls}>{body}</div>;
}

export function Empty({ children }) {
  return <div className="px-4 py-10 text-center text-sm text-slate-500">{children}</div>;
}

export function Loading() {
  return (
    <div className="flex justify-center py-16 text-brand-600">
      <Spinner className="h-8 w-8" />
    </div>
  );
}

export function LoadError({ error }) {
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
      {error?.message ?? "Could not load this page."}
    </div>
  );
}

export function Table({ head, children }) {
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full divide-y divide-slate-200">
        <thead className="bg-slate-50">
          <tr>{head.map((h, i) => <th key={i} className="th">{h}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-slate-100 bg-white">{children}</tbody>
      </table>
    </div>
  );
}

/** A day from 00:00 to 24:00 with the doctor's booked intervals drawn on it. */
export function DayTimeline({ bookings }) {
  return (
    <div className="pb-6">
      <div className="relative h-10 rounded-lg bg-slate-100" aria-label="Bookings over the day">
        {bookings.map((b) => (
          <div
            key={b.time}
            title={b.time}
            className="absolute inset-y-1 flex items-center justify-center overflow-hidden rounded-md bg-emerald-500 text-[10px] font-semibold text-white"
            style={{ left: `${(b.start / 24) * 100}%`, width: `${((b.end - b.start) / 24) * 100}%` }}
          >
            {b.time.split("–")[0]}
          </div>
        ))}
        {[0, 3, 6, 9, 12, 15, 18, 21, 24].map((h) => (
          <span key={h} className="absolute top-11 -translate-x-1/2 text-[10px] text-slate-400" style={{ left: `${(h / 24) * 100}%` }}>
            {h === 0 || h === 24 ? "12am" : h === 12 ? "12pm" : h < 12 ? `${h}am` : `${h - 12}pm`}
          </span>
        ))}
      </div>
    </div>
  );
}

/** "Step 2 of 4" bar for multi-step forms. Earlier steps can be clicked to go back. */
export function Steps({ steps, current, onPick }) {
  return (
    <ol className="my-6 flex items-center gap-2" aria-label={`Step ${current + 1} of ${steps.length}`}>
      {steps.map((label, i) => {
        const done = i < current;
        const active = i === current;
        return (
          <li key={label} className="flex flex-1 items-center gap-2">
            <button type="button" onClick={() => onPick?.(i)} disabled={!done}
              className={`flex items-center gap-2 text-left ${done ? "cursor-pointer" : "cursor-default"}`}>
              <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
                active ? "bg-brand-600 text-white" : done ? "bg-brand-100 text-brand-700" : "bg-slate-200 text-slate-500"}`}>
                {done ? "✓" : i + 1}
              </span>
              <span className={`hidden text-sm sm:block ${active ? "font-semibold text-slate-900" : "text-slate-500"}`}>{label}</span>
            </button>
            {i < steps.length - 1 && <span className={`h-0.5 flex-1 rounded ${done ? "bg-brand-300" : "bg-slate-200"}`} />}
          </li>
        );
      })}
    </ol>
  );
}

/** A request's status in everyday words. */
export function StatusBadge({ status }) {
  return <Badge tone={status}>{STATUS_TEXT[status] ?? status}</Badge>;
}

/** Clickable stars: 1 to 5. */
export function StarPicker({ onPick, busy }) {
  return (
    <span className="inline-flex items-center gap-0.5" role="group" aria-label="Rate from 1 to 5 stars">
      {[1, 2, 3, 4, 5].map((n) => (
        <button key={n} type="button" disabled={busy} onClick={() => onPick(n)} title={`${n} star${n === 1 ? "" : "s"}`}
          className="peer text-2xl leading-none text-slate-300 transition hover:text-amber-400 disabled:opacity-50 [&:has(~button:hover)]:text-amber-400">
          ★
        </button>
      ))}
    </span>
  );
}
