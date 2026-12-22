import { useState } from "react";
import { Link } from "react-router-dom";
import { Badge, Button, ButtonLink, Card, Empty, Loading, LoadError, PageHeader, Stat, Table } from "../../components/ui.jsx";
import { post } from "../../lib/api.js";
import { useApi, useApp, useToast } from "../../lib/app.jsx";

export default function Dashboard() {
  const { data, error, loading, reload } = useApi("/admin/dashboard", { refreshEvery: 10000 });
  const { refreshMeta } = useApp();
  const notify = useToast();
  const [busy, setBusy] = useState(null);
  const [last, setLast] = useState(null);

  const processNext = async () => {
    setBusy("process");
    try {
      const res = await post("/admin/process");
      setLast(res);
      notify(res.message, res.matched === false ? "error" : res.matched ? "success" : "info");
      reload();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setBusy(null);
    }
  };

  const processAll = async () => {
    if (!window.confirm(`Find doctors for all ${data.pending_total} waiting requests now?`)) return;
    setBusy("all");
    try {
      const res = await post("/admin/process-all");
      setLast(null);
      notify(res.message, res.not_matched ? "info" : "success");
      reload();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setBusy(null);
    }
  };

  const reset = async () => {
    if (!window.confirm("Reset all doctors, requests and bookings to the sample data? Accounts are kept.")) return;
    setBusy("reset");
    try {
      notify((await post("/admin/reset")).message);
      setLast(null);
      await refreshMeta();
      reload();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setBusy(null);
    }
  };

  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;
  const c = data.counts;

  return (
    <>
      <PageHeader
        title="Dashboard"
        subtitle={data.auto_match_every
          ? `Automatic matching is on: waiting requests are matched every ${data.auto_match_every} s, emergencies at once. The buttons match right now.`
          : "Automatic matching is off: requests wait until you match them."}
        actions={<>
          <Button busy={busy === "process"} disabled={!data.pending_total || busy} onClick={processNext}>Match next request</Button>
          <Button variant="secondary" busy={busy === "all"} disabled={!data.pending_total || busy} onClick={processAll}>Match everyone waiting</Button>
          <ButtonLink variant="secondary" to="/admin/doctor-signups">Verify doctor sign-ups</ButtonLink>
        </>}
      />

      {data.doctor_signups > 0 && (
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 px-5 py-4 text-amber-900">
          <p><strong>{data.doctor_signups}</strong> doctor{data.doctor_signups === 1 ? " is" : "s are"} waiting for a license check.</p>
          <ButtonLink size="sm" to="/admin/doctor-signups">Review sign-ups</ButtonLink>
        </div>
      )}

      <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-5">
        <Stat label={`Doctors (${data.verified} license checked)`} value={data.doctors} to="/admin/doctors" />
        <Stat label="Waiting for a doctor" value={data.pending_total} to="/admin/requests?status=waiting" tone="text-amber-600" />
        <Stat label="Doctor booked" value={c.booked ?? 0} to="/admin/requests?status=booked" tone="text-emerald-600" />
        <Stat label="No doctor found" value={c["not matched"] ?? 0} to="/admin/requests?status=not%20matched" tone="text-red-600" />
        <Stat label="User accounts" value={data.accounts} to="/admin/users" />
      </div>

      {last?.request && (
        <div className={`mb-6 rounded-xl border px-5 py-4 text-sm ${last.matched ? "border-emerald-200 bg-emerald-50 text-emerald-900" : "border-red-200 bg-red-50 text-red-900"}`}>
          <div className="font-semibold">{last.matched ? "✓ Matched" : "✗ Could not match"}: {last.request.specialty} in {last.request.town} ({last.request.urgency_label.toLowerCase()}, {last.request.requested_by})</div>
          <div className="mt-1">{last.message}</div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-5">
        <Card padded={false} className="lg:col-span-3" title="Waiting line"
>
          {data.queue.length ? (
            <>
              <Table head={["#", "Needs", "Urgency", "Asked by"]}>
                {data.queue.map((r, i) => (
                  <tr key={r.id} className={i === 0 ? "bg-brand-50/50" : "hover:bg-slate-50"}>
                    <td className="td font-semibold text-slate-500">{i + 1}</td>
                    <td className="td"><span className="font-semibold">{r.specialty}</span> · {r.town}<div className="text-xs text-slate-500">{r.id} · {r.time}</div></td>
                    <td className="td"><Badge tone={r.urgency_label}>{r.urgency_label}</Badge></td>
                    <td className="td text-xs text-slate-600">{r.requested_by}</td>
                  </tr>
                ))}
              </Table>
              {data.pending_total > data.queue.length && (
                <p className="px-5 py-3 text-xs text-slate-500">
                  …and {data.pending_total - data.queue.length} more. <Link to="/admin/requests?status=waiting" className="font-semibold text-brand-700 hover:underline">See all</Link>
                </p>
              )}
            </>
          ) : (
            <Empty>Nobody is waiting.</Empty>
          )}
        </Card>

        <div className="min-w-0 space-y-6 lg:col-span-2">
          <Card title="Recent activity" action={<Link to="/admin/activity" className="text-sm font-semibold text-brand-700 hover:underline">See all</Link>}>
            {data.activity.length ? (
              <ul className="space-y-2.5 text-sm">
                {data.activity.map((e, i) => (
                  <li key={i} className="flex items-start gap-2"><Badge tone={e.kind}>{e.kind}</Badge><span className="text-slate-700">{e.text}</span></li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500">Nothing has happened yet.</p>
            )}
          </Card>
          <Card title="Start the demo again">
            <p className="mb-4 text-sm text-slate-500">Back to the sample doctors and requests. Accounts are kept.</p>
            <Button variant="secondary" busy={busy === "reset"} onClick={reset}>Reset demo data</Button>
          </Card>
        </div>
      </div>
    </>
  );
}
