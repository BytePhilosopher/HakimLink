import { Link } from "react-router-dom";
import RequestDetail from "../components/RequestDetail.jsx";
import { Badge, ButtonLink, Card, Empty, Loading, LoadError, PageHeader, Stat } from "../components/ui.jsx";
import { useApi, useApp } from "../lib/app.jsx";

export default function Home() {
  const { user, meta } = useApp();
  const { data, error, loading } = useApi("/requests/mine");

  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;

  const requests = data.requests;
  const count = (...statuses) => requests.filter((r) => statuses.includes(r.status)).length;

  return (
    <>
      <PageHeader
        title={`Hello, ${user.name}`}
        subtitle={`${user.role_label} account · ${user.town}`}
        actions={<ButtonLink to="/requests/new">Request a doctor</ButtonLink>}
      />
      <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-4">
        <Stat label="Waiting" value={count("waiting")} to="/requests" tone="text-amber-600" />
        <Stat label="Booked" value={count("booked")} to="/requests" tone="text-emerald-600" />
        <Stat label="Not matched" value={count("not matched")} to="/requests" tone="text-red-600" />
        <Stat label="Cancelled" value={count("cancelled", "withdrawn")} to="/requests" tone="text-slate-500" />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Your latest requests" action={<Link to="/requests" className="text-sm font-semibold text-brand-700 hover:underline">See all</Link>}>
          {requests.length ? (
            <ul className="divide-y divide-slate-100">
              {requests.slice(0, 5).map((r) => (
                <li key={r.id} className="py-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-slate-800">{r.specialty}</span>
                    <Badge tone={r.status}>{r.status_label}</Badge>
                    <Badge tone={r.urgency_label}>{r.urgency_label}</Badge>
                  </div>
                  <p className="text-xs text-slate-500">{r.id} · {r.town} · {r.time}</p>
                  <p className="mt-1 text-sm text-slate-700"><RequestDetail request={r} /></p>
                </li>
              ))}
            </ul>
          ) : (
            <Empty>No requests yet. <Link to="/requests/new" className="font-semibold text-brand-700">Request a doctor</Link> to get started.</Empty>
          )}
        </Card>

        <Card title="Browse by specialty">
          <p className="-mt-2 mb-4 text-sm text-slate-500">Nearest doctors to {user.town} come first, by road.</p>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {Object.entries(meta.specialties).map(([name, n]) => (
              <Link key={name} to={`/doctors?specialty=${encodeURIComponent(name)}`}
                className="rounded-lg border border-slate-200 p-3 transition hover:border-brand-500 hover:bg-brand-50">
                <div className="text-sm font-semibold text-slate-800">{name}</div>
                <div className="text-xs text-slate-500">{n} doctor{n === 1 ? "" : "s"}</div>
              </Link>
            ))}
          </div>
        </Card>
      </div>
    </>
  );
}
