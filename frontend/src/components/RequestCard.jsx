import { useState } from "react";
import { Link } from "react-router-dom";
import { post } from "../lib/api.js";
import { birr, km, useApp, useToast } from "../lib/app.jsx";
import { clock, clockRange, specialtyHelp } from "../lib/plain.js";
import { Badge, Button, ButtonLink, StarPicker, StatusBadge } from "./ui.jsx";

/** Sent -> Finding a doctor -> Doctor booked -> Visit done */
function Tracker({ status }) {
  const reached = { waiting: 2, booked: 3, visited: 4 }[status];
  const labels = ["Request sent", "Finding a doctor", "Doctor booked", "Visit done"];
  return (
    <ol className="mt-4 flex items-center gap-2 text-xs sm:text-sm">
      {labels.map((label, i) => {
        const done = i < reached;
        const now = i === reached - 1 && status === "waiting";
        return (
          <li key={label} className="flex flex-1 items-center gap-2">
            <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
              done ? (now ? "bg-amber-500 text-white" : "bg-emerald-600 text-white") : "bg-slate-200 text-slate-500"}`}>
              {done && !now ? "✓" : i + 1}
            </span>
            <span className={done ? "font-medium text-slate-800" : "text-slate-400"}>{label}</span>
            {i < labels.length - 1 && <span className={`h-0.5 flex-1 rounded ${i < reached - 1 ? "bg-emerald-500" : "bg-slate-200"}`} />}
          </li>
        );
      })}
    </ol>
  );
}

function Message({ tone, children }) {
  const styles = {
    amber: "bg-amber-50 text-amber-900",
    green: "bg-emerald-50 text-emerald-900",
    red: "bg-red-50 text-red-900",
    grey: "bg-slate-50 text-slate-600",
  };
  return <div className={`mt-4 rounded-lg px-4 py-3 ${styles[tone]}`}>{children}</div>;
}

export default function RequestCard({ request: r, onChanged, highlight = false }) {
  const notify = useToast();
  const { meta } = useApp();
  const [busy, setBusy] = useState(null);

  const act = async (kind, path, body) => {
    setBusy(kind);
    try {
      notify((await post(path, body)).message);
      onChanged?.();
    } catch (err) {
      notify(err.errors?.stars ?? err.message, "error");
    } finally {
      setBusy(null);
    }
  };
  const cancel = () => {
    const what = r.status === "booked" ? `your booking with ${r.doctor.name}` : "this request";
    if (window.confirm(`Cancel ${what}? This cannot be undone.`)) act("cancel", `/requests/${r.id}/cancel`);
  };

  return (
    <article className={`rounded-xl border bg-white p-5 shadow-sm ${highlight ? "border-brand-500 ring-4 ring-brand-100" : "border-slate-200"}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">
            {r.specialty} doctor
            {specialtyHelp(r.specialty) && <span className="ml-2 text-sm font-normal text-slate-500">{specialtyHelp(r.specialty)}</span>}
          </h3>
          <p className="text-slate-600">Today, {clockRange(r.time)} · {r.town}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={r.urgency_label}>{r.urgency_label}</Badge>
          <StatusBadge status={r.status} />
        </div>
      </div>

      {["waiting", "booked", "visited"].includes(r.status) && <Tracker status={r.status} />}

      {r.status === "waiting" && (
        <Message tone="amber">
          {meta?.auto_match_every ? (
            <>
              <p className="flex items-center gap-2 font-medium">
                <span className="relative flex h-2.5 w-2.5"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-amber-400 opacity-75" /><span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-amber-500" /></span>
                Finding the nearest {r.specialty} doctor for you…
              </p>
              <p className="mt-1 text-sm">You are <strong>number {r.queue_position}</strong> in line. We will notify you as soon as a doctor is assigned.</p>
            </>
          ) : (
            <>You are <strong>number {r.queue_position}</strong> in line.</>
          )}
        </Message>
      )}

      {["booked", "visited"].includes(r.status) && r.doctor && (
        <Message tone="green">
          {r.status === "visited" && <p className="mb-1 font-semibold">✓ {r.doctor.name} confirmed the visit.</p>}
          <p>
            <strong>
              <Link to={`/doctors/${r.doctor.license}`} className="underline decoration-emerald-400 underline-offset-2 hover:text-emerald-700">{r.doctor.name}</Link>
            </strong>{" "}
            {r.status === "visited" ? "came from" : "will come from"} {r.doctor.town}
            {r.distance_km ? ` (${km(r.distance_km)} away)` : " (same town)"}, {clockRange(r.time)}.
          </p>
          <p className="mt-1">Cost: <strong>{birr(r.fee_etb)}</strong></p>
          <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-emerald-200 pt-3">
            {r.status === "booked" ? (
              <span className="text-emerald-800">You can rate the doctor after the visit.</span>
            ) : r.rating_given ? (
              <span>Your rating: <span className="text-amber-500">{"★".repeat(r.rating_given)}</span><span className="text-slate-300">{"★".repeat(5 - r.rating_given)}</span></span>
            ) : (
              <>
                <span>Rate the doctor:</span>
                <StarPicker busy={busy === "rate"} onPick={(stars) => act("rate", `/requests/${r.id}/rate`, { stars: String(stars) })} />
              </>
            )}
          </div>
        </Message>
      )}

      {r.status === "not matched" && (
        <Message tone="red">
          <p><strong>No doctor found.</strong> {r.reason}</p>
          {r.suggestion && <p className="mt-1">{r.suggestion.doctor} is free from {clock(r.suggestion.from)}.</p>}
          <div className="mt-3">
            <ButtonLink size="sm" to={`/requests/new?specialty=${encodeURIComponent(r.specialty)}`}>Try again</ButtonLink>
          </div>
        </Message>
      )}

      {r.status === "withdrawn" && <Message tone="grey">You cancelled this request.</Message>}
      {r.status === "cancelled" && <Message tone="grey">This booking was cancelled.</Message>}

      <div className="mt-3 flex items-center justify-between gap-3 text-xs text-slate-400">
        <span>Reference: {r.id}</span>
        {["waiting", "booked"].includes(r.status) && (
          <Button variant="ghost" size="sm" busy={busy === "cancel"} onClick={cancel}>
            {r.status === "booked" ? "Cancel booking" : "Cancel request"}
          </Button>
        )}
      </div>
    </article>
  );
}
