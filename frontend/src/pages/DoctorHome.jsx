import { useEffect, useState } from "react";
import DoctorDetails from "../components/DoctorDetails.jsx";
import { Badge, Button, Card, Empty, FormAlert, Loading, LoadError, PageHeader, Stat, StatusBadge } from "../components/ui.jsx";
import { post, put } from "../lib/api.js";
import { birr, km, useApi, useApp, useReloadOnNotification, useToast } from "../lib/app.jsx";
import { clockRange } from "../lib/plain.js";

function Details({ application: a }) {
  const rows = [
    ["License", a.license], ["Specialty", a.specialty], ["Town", a.town], ["Phone", a.phone],
    ["Languages", a.languages.join(", ")], ["Hourly rate", a.rate ? birr(a.rate) : "—"],
    ["Sent", a.submitted?.replace("T", " ") ?? "—"],
  ];
  return (
    <dl className="mt-4 grid grid-cols-[110px_1fr] gap-x-4 gap-y-1.5 text-sm">
      {rows.map(([k, v]) => (
        <div key={k} className="contents"><dt className="text-slate-500">{k}</dt><dd className="font-medium">{v}</dd></div>
      ))}
    </dl>
  );
}

/** Pending, rejected or removed: what happens next, and a way to correct the details. */
function Registration({ application: a, onChanged }) {
  const { meta, setUser } = useApp();
  const notify = useToast();
  const [form, setForm] = useState({
    name: a.name.replace(/^Dr\. /, ""), license: a.license, specialty: a.specialty ?? "", town: a.town,
    phone: a.phone, rate: a.rate ? String(a.rate) : "", languages: a.languages,
  });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(a.status !== "pending");

  const resend = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const data = await put("/doctor/application", form);
      setUser(data.user);
      notify(data.message);
      setErrors({});
      setEditing(false);
      onChanged();
    } catch (err) {
      setErrors(err.errors ?? {});
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      {a.status === "pending" ? (
        <Card>
          <div className="flex items-start gap-4">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-amber-100 text-lg">⏳</span>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">We are checking your license</h2>
              <p className="mt-1 text-slate-600">
                A HakimLink admin is checking license <strong>{a.license}</strong> with the Ministry of Health records.
                You will get a notification here when it is done. Patients cannot book you until then.
              </p>
              {a.note && <p className="mt-2 text-sm text-slate-500">{a.note}</p>}
              <Details application={a} />
              {!editing && <Button variant="secondary" size="sm" className="mt-4" onClick={() => setEditing(true)}>Correct my details</Button>}
            </div>
          </div>
        </Card>
      ) : (
        <div className="rounded-xl border border-red-200 bg-red-50 p-5 text-red-900">
          <h2 className="text-lg font-semibold">{a.status === "removed" ? "Your profile was removed" : "Your registration was not approved"}</h2>
          <p className="mt-1"><strong>Reason:</strong> {a.note}</p>
          <p className="mt-1 text-sm">Correct your details below and send them again.</p>
        </div>
      )}

      {editing && (
        <Card title={a.status === "pending" ? "Correct my details" : "Send my details again"}>
          <form onSubmit={resend} className="space-y-5" noValidate>
            <FormAlert error={error} />
            <DoctorDetails form={form} setForm={setForm} errors={errors} meta={meta} />
            <div className="flex gap-3">
              <Button type="submit" busy={busy}>Send for review</Button>
              {a.status === "pending" && <Button variant="secondary" onClick={() => setEditing(false)}>Cancel</Button>}
            </div>
          </form>
        </Card>
      )}
    </div>
  );
}

function VisitCard({ visit: v, onChanged }) {
  const notify = useToast();
  const [busy, setBusy] = useState(false);
  const markVisited = async () => {
    if (!window.confirm(`Confirm you visited ${v.patient.name} in ${v.town} (${v.time})?`)) return;
    setBusy(true);
    try {
      notify((await post(`/doctor/visits/${v.id}/visited`)).message);
      onChanged();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setBusy(false);
    }
  };
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-lg font-semibold text-slate-900">Today, {clockRange(v.time)}</p>
          <p className="text-slate-600">{v.town}{v.distance_km ? ` · ${km(v.distance_km)} from you` : " · your town"}</p>
        </div>
        <Badge tone={v.urgency_label}>{v.urgency_label}</Badge>
      </div>
      <div className="mt-4 grid gap-1 rounded-lg bg-slate-50 px-4 py-3 text-sm sm:grid-cols-2">
        <p><span className="text-slate-500">{v.patient.type === "Health Center" ? "Health center" : v.patient.type}:</span> <strong>{v.patient.name}</strong></p>
        <p><span className="text-slate-500">Phone:</span>{" "}
          {v.patient.phone ? <a href={`tel:${v.patient.phone}`} className="font-semibold text-brand-700 hover:underline">{v.patient.phone}</a> : "—"}
        </p>
        <p><span className="text-slate-500">Needs:</span> {v.specialty}</p>
        <p><span className="text-slate-500">Fee:</span> <strong>{birr(v.fee_etb)}</strong></p>
      </div>
      <div className="mt-4 flex items-center justify-between gap-3">
        <span className="text-xs text-slate-400">Reference: {v.id}</span>
        <Button busy={busy} onClick={markVisited}>✓ Mark as visited</Button>
      </div>
    </article>
  );
}

export default function DoctorHome() {
  const { data, error, loading, reload } = useApi("/doctor/me", { refreshEvery: 15000 });
  const { user, setUser } = useApp();
  useReloadOnNotification(reload);

  // Approval can happen while the doctor is logged in: keep the menu ("My profile") in step.
  const status = data?.application.status;
  const license = data?.application.license;
  useEffect(() => {
    if (status && (status !== user.doctor_status || license !== user.license)) {
      setUser((u) => ({ ...u, doctor_status: status, license }));
    }
  }, [status, license, user.doctor_status, user.license, setUser]);

  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;
  if (!data.profile) return <Registration key={data.application.submitted} application={data.application} onChanged={reload} />;

  const { profile: p, stats } = data;
  return (
    <div className="space-y-8">
      <PageHeader title={`Hello, ${p.name}`}
        subtitle={`${p.specialty} · ${p.town} · license ${p.license} · ${birr(p.rate)} per hour`} />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Stat label="Visits to do" value={stats.upcoming} tone="text-amber-600" />
        <Stat label="Visits done" value={stats.visited} tone="text-emerald-600" />
        <Stat label="Earned from visits" value={birr(stats.earned_etb)} />
      </div>

      <section>
        <h2 className="mb-3 text-lg font-semibold text-slate-900">Visits to do ({data.upcoming.length})</h2>
        {data.upcoming.length ? (
          <div className="space-y-4">
            {data.upcoming.map((v) => <VisitCard key={v.id} visit={v} onChanged={reload} />)}
          </div>
        ) : (
          <Card><Empty>No visits booked right now. When a patient is matched to you, you will get a notification.</Empty></Card>
        )}
      </section>

      {data.history.length > 0 && (
        <section>
          <h2 className="mb-3 text-lg font-semibold text-slate-900">Past and cancelled visits</h2>
          <Card padded={false}>
            <ul className="divide-y divide-slate-100">
              {data.history.map((v) => (
                <li key={v.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3 text-sm">
                  <span>
                    <strong>{v.time}</strong> · {v.town} · {v.patient.name}
                    <span className="block text-xs text-slate-400">{v.id} · {v.specialty}</span>
                  </span>
                  <span className="flex items-center gap-3">
                    {v.status === "visited" && <span className="font-semibold">{birr(v.fee_etb)}</span>}
                    <StatusBadge status={v.status} />
                  </span>
                </li>
              ))}
            </ul>
          </Card>
        </section>
      )}
    </div>
  );
}
