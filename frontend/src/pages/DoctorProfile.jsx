import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Button, ButtonLink, Card, DayTimeline, Loading, LoadError, Rating, VerifiedBadge } from "../components/ui.jsx";
import { del, post } from "../lib/api.js";
import { birr, km, useApi, useApp, useToast } from "../lib/app.jsx";
import { clock, clockRange, duration, specialtyHelp } from "../lib/plain.js";

export default function DoctorProfile() {
  const { license } = useParams();
  const { user, refreshMeta } = useApp();
  const notify = useToast();
  const navigate = useNavigate();
  const { data, error, loading, reload } = useApi(`/doctors/${encodeURIComponent(license)}`);
  const [busy, setBusy] = useState(null);

  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;
  const { doctor, bookings, next_free: nextFree, from_town: fromTown } = data;

  const remove = async () => {
    const extra = bookings.length ? ` Their ${bookings.length} booking(s) will be cancelled.` : "";
    if (!window.confirm(`Remove ${doctor.name} permanently?${extra}`)) return;
    setBusy("remove");
    try {
      const res = await del(`/admin/doctors/${doctor.license}`);
      notify(res.message);
      await refreshMeta();
      navigate("/admin/doctors");
    } catch (err) {
      notify(err.message, "error");
      setBusy(null);
    }
  };

  const cancelBooking = async (b) => {
    if (!window.confirm(`Cancel the booking ${b.time}?`)) return;
    setBusy(b.time);
    try {
      const res = await post(`/admin/doctors/${doctor.license}/cancel-booking`, { start: b.start, end: b.end });
      notify(res.message);
      reload();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setBusy(null);
    }
  };

  const facts = [
    ["Kind of doctor", <>{doctor.specialty}{specialtyHelp(doctor.specialty) && <span className="text-slate-500"> · {specialtyHelp(doctor.specialty)}</span>}</>],
    ["Based in", <>
      {doctor.town}{" "}
      {doctor.distance_km === 0 ? <span className="text-slate-500">(your town)</span>
        : doctor.distance_km != null && <span className="text-slate-500">({km(doctor.distance_km)} by road from {fromTown})</span>}
    </>],
    ["Speaks", doctor.languages.join(", ") || "Not listed"],
    ["Cost", `${birr(doctor.rate)} per hour`],
    ["Rating", <><Rating value={doctor.rating} />{doctor.rating_count > 0 && <span className="text-xs text-slate-500"> ({doctor.rating_count} new)</span>}</>],
  ];

  return (
    <>
      <button onClick={() => navigate(-1)} className="mb-4 text-sm font-semibold text-brand-700 hover:underline">← Back</button>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <div className="mb-5 flex items-center gap-4">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-brand-100 text-xl font-bold text-brand-700">
              {doctor.name.replace("Dr. ", "")[0]}
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">{doctor.name}</h1>
              <div className="mt-1 flex items-center gap-2"><VerifiedBadge verified={doctor.verified} /><span className="text-xs text-slate-500">{doctor.license}</span></div>
            </div>
          </div>
          <dl className="grid grid-cols-[130px_1fr] gap-x-4 gap-y-2 text-sm">
            {facts.map(([k, v]) => (
              <div key={k} className="contents">
                <dt className="text-slate-500">{k}</dt>
                <dd className="font-medium text-slate-800">{v}</dd>
              </div>
            ))}
          </dl>
          <div className="mt-6 flex flex-wrap gap-2">
            {user.is_admin ? (
              <>
                <ButtonLink variant="secondary" to={`/admin/doctors/${doctor.license}/edit`}>Edit</ButtonLink>
                <Button variant="danger" busy={busy === "remove"} onClick={remove}>Remove doctor</Button>
              </>
            ) : doctor.verified ? (
              <ButtonLink to={`/requests/new?specialty=${encodeURIComponent(doctor.specialty)}`}>Request a {doctor.specialty} doctor</ButtonLink>
            ) : (
              <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">This doctor's license is not verified yet, so they cannot be booked.</p>
            )}
          </div>
        </Card>

        <Card title="When is this doctor busy today?">
          <p className="-mt-2 mb-4 text-sm text-slate-500">Green blocks are times already booked. The doctor cannot be booked twice at the same time.</p>
          <DayTimeline bookings={bookings} />
          {bookings.length ? (
            <ul className="divide-y divide-slate-100 text-sm">
              {bookings.map((b) => (
                <li key={b.time} className="flex items-center justify-between py-2">
                  <span className="font-medium">Busy {clockRange(b.time)} <span className="text-slate-500">({duration(b.end - b.start)})</span></span>
                  {user.is_admin && (
                    <Button variant="ghost" size="sm" busy={busy === b.time} onClick={() => cancelBooking(b)}>Cancel booking</Button>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-500">Free all day: no bookings yet.</p>
          )}
          <p className="mt-4 text-sm">First free hour from 8:00 am: <strong>{nextFree && nextFree < "23:01" ? clock(nextFree) : "none left today"}</strong></p>
          {!user.is_admin && <p className="mt-2 text-xs text-slate-500"><Link to="/requests" className="text-brand-700 hover:underline">See your requests</Link></p>}
        </Card>
      </div>
    </>
  );
}
