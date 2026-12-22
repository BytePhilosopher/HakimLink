import { Link } from "react-router-dom";
import RequestCard from "../components/RequestCard.jsx";
import { Loading, LoadError } from "../components/ui.jsx";
import { useApi, useApp, useReloadOnNotification } from "../lib/app.jsx";
import { specialtyHelp } from "../lib/plain.js";

export default function Home() {
  const { user, meta } = useApp();
  const { data, error, loading, reload } = useApi("/requests/mine", { refreshEvery: 10000 });
  useReloadOnNotification(reload);

  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;

  const open = data.requests.filter((r) => ["waiting", "booked"].includes(r.status));

  return (
    <div className="space-y-10">
      <section className="rounded-2xl bg-gradient-to-br from-brand-600 to-brand-800 px-6 py-10 text-white shadow-sm sm:px-10">
        <p className="text-brand-100">Hello, {user.name.split(" ")[0]} 👋</p>
        <h1 className="mt-1 text-3xl font-bold sm:text-4xl">Need a doctor?</h1>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link to="/requests/new" className="rounded-lg bg-white px-6 py-3 text-base font-semibold text-brand-800 shadow hover:bg-brand-50">
            Request a doctor
          </Link>
          <Link to="/doctors" className="rounded-lg border border-white/40 px-6 py-3 text-base font-semibold text-white hover:bg-white/10">
            Browse doctors
          </Link>
        </div>
      </section>

      {open.length > 0 && (
        <section>
          <div className="mb-3 flex items-end justify-between">
            <h2 className="text-xl font-semibold text-slate-900">Your requests in progress</h2>
            <Link to="/requests" className="text-sm font-semibold text-brand-700 hover:underline">See all →</Link>
          </div>
          <div className="space-y-4">
            {open.slice(0, 3).map((r) => <RequestCard key={r.id} request={r} onChanged={reload} />)}
          </div>
        </section>
      )}

      <section>
        <h2 className="mb-4 text-xl font-semibold text-slate-900">Doctors by kind</h2>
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
