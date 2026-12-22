import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Badge, Button, Card, Empty, Field, Loading, LoadError, PageHeader } from "../../components/ui.jsx";
import { post } from "../../lib/api.js";
import { birr, useApi, useApp, useToast } from "../../lib/app.jsx";

const TONE = { pending: "waiting", approved: "verified", rejected: "unverified", removed: "cancelled" };

function Review({ signup: s, onDone }) {
  const notify = useToast();
  const { refreshMeta } = useApp();
  const [mode, setMode] = useState(null); // "approve" | "reject"
  const [checked, setChecked] = useState(false);
  const [reason, setReason] = useState("");
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);

  const send = async (action, payload) => {
    setBusy(true);
    try {
      const data = await post(`/admin/doctor-signups/${s.username}/${action}`, payload);
      notify(data.message);
      if (action === "approve") await refreshMeta();
      onDone();
    } catch (err) {
      setErrors(err.errors ?? {});
      if (!err.errors || !Object.keys(err.errors).length) notify(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  if (mode === "approve") {
    return (
      <div className="mt-4 space-y-3 rounded-lg border border-emerald-200 bg-emerald-50 p-4">
        <Field error={errors.license_checked}>
          <label className="flex items-start gap-2 text-sm text-emerald-900">
            <input type="checkbox" className="mt-1 accent-emerald-600" checked={checked} onChange={(e) => setChecked(e.target.checked)} />
            I checked license <strong>{s.license}</strong> in the Ministry of Health records: it is valid and belongs
            to {s.name}, {s.specialty}.
          </label>
        </Field>
        <div className="flex gap-2">
          <Button size="sm" busy={busy} disabled={!checked} onClick={() => send("approve", { license_checked: checked })}>Approve and list the doctor</Button>
          <Button size="sm" variant="secondary" onClick={() => setMode(null)}>Back</Button>
        </div>
      </div>
    );
  }
  if (mode === "reject") {
    return (
      <div className="mt-4 space-y-3 rounded-lg border border-red-200 bg-red-50 p-4">
        <Field label="Reason (the doctor will see this)" error={errors.reason} htmlFor={`reason-${s.username}`}>
          <textarea id={`reason-${s.username}`} rows={3} className={`input ${errors.reason ? "input-error" : ""}`} value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="e.g. The license number is not in the Ministry of Health records." />
        </Field>
        <div className="flex gap-2">
          <Button size="sm" variant="danger" busy={busy} onClick={() => send("reject", { reason })}>Send reason</Button>
          <Button size="sm" variant="secondary" onClick={() => setMode(null)}>Back</Button>
        </div>
      </div>
    );
  }
  return (
    <div className="mt-4 flex gap-2">
      <Button size="sm" onClick={() => setMode("approve")}>Approve…</Button>
      <Button size="sm" variant="secondary" onClick={() => setMode("reject")}>Reject…</Button>
    </div>
  );
}

export default function DoctorSignups() {
  const [params] = useSearchParams();
  const status = params.get("status") ?? "pending";
  const { data, error, loading, reload } = useApi(`/admin/doctor-signups?status=${status}`, { refreshEvery: 15000 });

  return (
    <>
      <PageHeader title="Doctor sign-ups"
        subtitle="Check each license with the Ministry of Health before approving. Approved doctors can be booked straight away." />
      {loading && !data ? <Loading /> : error ? <LoadError error={error} /> : (
        <>
          <div className="mb-4 flex flex-wrap gap-2">
            {[...Object.keys(data.labels), "all"].map((value) => (
              <Link key={value} to={`?status=${value}`}
                className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                  status === value ? "bg-brand-600 text-white" : "border border-slate-300 bg-white text-slate-600 hover:bg-slate-50"}`}>
                {value === "all" ? "All" : `${data.labels[value]} (${data.counts[value]})`}
              </Link>
            ))}
          </div>
          {data.signups.length === 0 ? (
            <Card><Empty>{status === "pending" ? "No doctors are waiting for review." : "Nothing here."}</Empty></Card>
          ) : (
            <div className="grid gap-4 lg:grid-cols-2">
              {data.signups.map((s) => (
                <Card key={s.username}>
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <h3 className="text-lg font-semibold text-slate-900">{s.name}</h3>
                      <p className="text-sm text-slate-500">@{s.username} · sent {s.submitted?.replace("T", " ")}</p>
                    </div>
                    <Badge tone={TONE[s.status]}>{s.status_label}</Badge>
                  </div>
                  <dl className="mt-4 grid grid-cols-[110px_1fr] gap-x-4 gap-y-1.5 text-sm">
                    <dt className="text-slate-500">License</dt><dd className="font-mono font-semibold">{s.license}</dd>
                    <dt className="text-slate-500">Specialty</dt><dd>{s.specialty}</dd>
                    <dt className="text-slate-500">Town</dt><dd>{s.town}</dd>
                    <dt className="text-slate-500">Phone</dt><dd>{s.phone}</dd>
                    <dt className="text-slate-500">Languages</dt><dd>{s.languages.join(", ")}</dd>
                    <dt className="text-slate-500">Hourly rate</dt><dd>{birr(s.rate)}</dd>
                  </dl>
                  {s.registry && (
                    <p className="mt-3 rounded-lg bg-sky-50 px-3 py-2 text-sm text-sky-900">
                      This license is already in the registry as <strong>{s.registry.name}</strong> ({s.registry.specialty},{" "}
                      {s.registry.town}). Approving links this account to that profile and updates it.
                    </p>
                  )}
                  {s.note && <p className="mt-3 text-sm text-slate-600"><strong>Note:</strong> {s.note}</p>}
                  {s.reviewed && <p className="mt-2 text-xs text-slate-400">Reviewed by {s.reviewed_by} on {s.reviewed.replace("T", " ")}</p>}
                  {s.status === "pending" && <Review signup={s} onDone={reload} />}
                </Card>
              ))}
            </div>
          )}
        </>
      )}
    </>
  );
}
