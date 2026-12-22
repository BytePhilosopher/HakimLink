import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Button, Card, ChoiceCards, Field, FormAlert, SelectInput } from "../components/ui.jsx";
import { post } from "../lib/api.js";
import { birr, km, useApp, useToast } from "../lib/app.jsx";

export default function NewRequest() {
  const { user, meta } = useApp();
  const notify = useToast();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [form, setForm] = useState({
    specialty: params.get("specialty") ?? "",
    town: user.town,
    urgency: "",
    start: "",
    end: "",
  });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [review, setReview] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (name) => (event) => setForm({ ...form, [name]: event.target.value });

  const send = async (path) => {
    setBusy(true);
    setError(null);
    try {
      return await post(path, form);
    } catch (err) {
      setErrors(err.errors ?? {});
      setError(err);
      setReview(null);
      return null;
    } finally {
      setBusy(false);
    }
  };

  const onReview = async (event) => {
    event.preventDefault();
    const data = await send("/requests/review");
    if (data) {
      setErrors({});
      setReview(data);
    }
  };

  const onConfirm = async () => {
    const data = await send("/requests");
    if (data) {
      notify(data.message);
      navigate("/requests");
    }
  };

  if (review) {
    const facts = [
      ["Doctor", review.specialty],
      ["Where", review.town],
      ["When", `${review.time} (${review.hours} hour${review.hours === 1 ? "" : "s"})`],
      ["Urgency", <>{review.urgency.label}: <span className="text-slate-500">{review.urgency.meaning}</span></>],
      ["Requested as", `${user.role_label} · ${user.name}`],
      ...(review.doctors
        ? [["Doctors available", `${review.doctors} verified · nearest ${km(review.nearest_km)} away (${review.nearest_town})`],
           ["Expected fee", `${birr(review.fee_min)} – ${birr(review.fee_max)}, depending on the doctor`]]
        : []),
    ];
    return (
      <div className="mx-auto max-w-2xl">
        <Card>
          <h1 className="text-2xl font-bold text-slate-900">Check your request</h1>
          <p className="mt-1 text-sm text-slate-500">Nothing has been sent yet.</p>
          <dl className="mt-5 grid grid-cols-[150px_1fr] gap-x-4 gap-y-2 text-sm">
            {facts.map(([k, v]) => (
              <div key={k} className="contents"><dt className="text-slate-500">{k}</dt><dd className="font-medium text-slate-800">{v}</dd></div>
            ))}
          </dl>
          {review.doctors ? (
            <p className="mt-5 rounded-lg bg-sky-50 px-4 py-3 text-sm text-sky-800">
              An administrator processes the queue: the nearest verified doctor who is free at that time is booked. You can follow it under <em>My requests</em>.
            </p>
          ) : (
            <p className="mt-5 rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-800">
              No verified {review.specialty} doctor can reach {review.town} by road, so this request will probably not be matched.
            </p>
          )}
          <FormAlert error={error} />
          <div className="mt-6 flex flex-wrap gap-2">
            <Button busy={busy} onClick={onConfirm}>Submit request</Button>
            <Button variant="secondary" onClick={() => setReview(null)}>Change something</Button>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl">
      <Card>
        <h1 className="text-2xl font-bold text-slate-900">Request a doctor</h1>
        <p className="mt-1 text-sm text-slate-500">You will see the nearest doctors and the expected fee before anything is sent.</p>
        <form onSubmit={onReview} className="mt-6 space-y-5" noValidate>
          <FormAlert error={error} />
          <div className="grid gap-5 sm:grid-cols-2">
            <SelectInput label="Kind of doctor" name="specialty" value={form.specialty} onChange={set("specialty")}
              error={errors.specialty} placeholder="Choose a specialty"
              options={Object.entries(meta.specialties).map(([name, n]) => ({ value: name, label: `${name} (${n})` }))} />
            <SelectInput label="Where do you need the doctor?" name="town" value={form.town} onChange={set("town")}
              error={errors.town} options={meta.towns} hint="Your home town is chosen for you; change it if needed." />
          </div>
          <Field label="How urgent is it?" error={errors.urgency}
            hint="Emergencies are processed first, then urgent, then routine requests, each in order of arrival.">
            <ChoiceCards name="urgency" value={form.urgency} onChange={(urgency) => setForm({ ...form, urgency: String(urgency) })}
              options={meta.urgency.map((u) => ({ value: u.level, label: u.label, hint: u.meaning }))} />
          </Field>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label="Start time" error={errors.start} htmlFor="start">
              <input id="start" type="time" step="900" className={`input ${errors.start ? "input-error" : ""}`} value={form.start} onChange={set("start")} />
            </Field>
            <Field label="End time" error={errors.end} htmlFor="end">
              <input id="end" type="time" step="900" className={`input ${errors.end ? "input-error" : ""}`} value={form.end} onChange={set("end")} />
            </Field>
          </div>
          <p className="-mt-2 text-xs text-slate-500">15-minute steps; a visit lasts from 30 minutes to 12 hours.</p>
          <div className="flex gap-2">
            <Button type="submit" busy={busy}>Review request</Button>
            <Button type="button" variant="secondary" onClick={() => navigate("/")}>Cancel</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
