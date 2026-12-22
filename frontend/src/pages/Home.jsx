import { Link } from "react-router-dom";
import RequestCard from "../components/RequestCard.jsx";
import { Loading, LoadError } from "../components/ui.jsx";
import { useApi, useApp } from "../lib/app.jsx";
import { specialtyHelp } from "../lib/plain.js";

export const HOW_IT_WORKS = [
  { icon: "📝", title: "Tell us what you need", text: "Choose the kind of doctor, how urgent it is, and when and where you need them." },
  { icon: "📍", title: "We find the closest doctor", text: "HakimLink picks the nearest doctor by road who is free at that time and whose license has been checked." },
  { icon: "✅", title: "See who is coming", text: "The doctor's name, where they come from and the cost appear under My requests." },
];

export function HowItWorks() {
  return (
    <ol className="grid gap-4 md:grid-cols-3">
      {HOW_IT_WORKS.map((s, i) => (
        <li key={s.title} className="flex gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-brand-50 text-xl" aria-hidden="true">{s.icon}</span>
          <div>
            <h3 className="font-semibold text-slate-900"><span className="text-brand-700">{i + 1}.</span> {s.title}</h3>
            <p className="mt-1 text-sm text-slate-600">{s.text}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}

export default function Home() {
  const { user, meta } = useApp();
  const { data, error, loading, reload } = useApi("/requests/mine", { refreshEvery: 10000 });

  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;

  const open = data.requests.filter((r) => ["waiting", "booked"].includes(r.status));

  return (
    <div className="space-y-10">
      <section className="rounded-2xl bg-gradient-to-br from-brand-600 to-brand-800 px-6 py-10 text-white shadow-sm sm:px-10">
        <p className="text-brand-100">Hello, {user.name.split(" ")[0]} 👋</p>
        <h1 className="mt-1 text-3xl font-bold sm:text-4xl">Need a doctor?</h1>
        <p className="mt-2 max-w-xl text-lg text-brand-50">
          Tell us what you need and we will find the closest checked doctor who is free.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link to="/requests/new" className="rounded-lg bg-white px-6 py-3 text-base font-semibold text-brand-800 shadow hover:bg-brand-50">
            Request a doctor
          </Link>
          <Link to="/doctors" className="rounded-lg border border-white/40 px-6 py-3 text-base font-semibold text-white hover:bg-white/10">
            Look at doctors first
          </Link>
        </div>
      </section>

      {open.length > 0 && (
        <section>
          <div className="mb-3 flex items-end justify-between">
            <h2 className="text-xl font-semibold text-slate-900">Your requests in progress</h2>
            <Link to="/requests" className="text-sm font-semibold text-brand-700 hover:underline">See all my requests →</Link>
          </div>
          <div className="space-y-4">
            {open.slice(0, 3).map((r) => <RequestCard key={r.id} request={r} onChanged={reload} />)}
          </div>
        </section>
      )}

      <section>
        <h2 className="mb-3 text-xl font-semibold text-slate-900">How it works</h2>
        <HowItWorks />
      </section>

      <section>
        <h2 className="text-xl font-semibold text-slate-900">What kind of doctor?</h2>
        <p className="mb-4 text-slate-600">Tap one to see those doctors, nearest to {user.town} first.</p>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(meta.specialties).map(([name, n]) => (
            <Link key={name} to={`/doctors?specialty=${encodeURIComponent(name)}`}
              className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-brand-500 hover:bg-brand-50">
              <span>
                <span className="block font-semibold text-slate-900">{name}</span>
                <span className="block text-sm text-slate-600">{specialtyHelp(name) || "Specialist doctors"}</span>
              </span>
              <span className="shrink-0 text-xs text-slate-500">{n} doctor{n === 1 ? "" : "s"}</span>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
