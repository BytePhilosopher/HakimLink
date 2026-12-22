import { useLocation } from "react-router-dom";
import RequestCard from "../components/RequestCard.jsx";
import { ButtonLink, Card, Empty, Loading, LoadError, PageHeader } from "../components/ui.jsx";
import { useApi } from "../lib/app.jsx";

export default function MyRequests() {
  const { data, error, loading, reload } = useApi("/requests/mine", { refreshEvery: 10000 });
  const fresh = useLocation().state?.fresh;

  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;

  const open = data.requests.filter((r) => ["waiting", "booked"].includes(r.status));
  const closed = data.requests.filter((r) => !["waiting", "booked"].includes(r.status));

  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader title="My requests"
        subtitle="See whether a doctor has been found, who is coming and what it costs."
        actions={<ButtonLink to="/requests/new">+ Request a doctor</ButtonLink>} />

      {data.requests.length === 0 ? (
        <Card>
          <Empty>
            <p className="text-base text-slate-700">You have not asked for a doctor yet.</p>
            <ButtonLink to="/requests/new" className="mt-4">Request a doctor</ButtonLink>
          </Empty>
        </Card>
      ) : (
        <div className="space-y-8">
          <section>
            <h2 className="mb-3 text-lg font-semibold text-slate-900">In progress ({open.length})</h2>
            {open.length ? (
              <div className="space-y-4">
                {open.map((r) => <RequestCard key={r.id} request={r} onChanged={reload} highlight={r.id === fresh} />)}
              </div>
            ) : (
              <p className="rounded-xl border border-dashed border-slate-300 px-4 py-6 text-center text-slate-500">Nothing in progress right now.</p>
            )}
          </section>
          {closed.length > 0 && (
            <section>
              <h2 className="mb-3 text-lg font-semibold text-slate-900">Finished or cancelled ({closed.length})</h2>
              <div className="space-y-4">
                {closed.map((r) => <RequestCard key={r.id} request={r} onChanged={reload} />)}
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
