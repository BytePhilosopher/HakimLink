import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Button, Card, Field, FormAlert, SelectInput, Steps } from "../components/ui.jsx";
import { post } from "../lib/api.js";
import { birr, km, useApp, useToast } from "../lib/app.jsx";
import { addHours, clock, DURATIONS, duration, specialtyHelp, TIMES } from "../lib/plain.js";

const STEPS = ["Kind of doctor", "How urgent", "Where and when", "Check and send"];
// Which step to go back to when the server finds a problem with a field.
const STEP_OF = { specialty: 0, urgency: 1, town: 2, start: 2, end: 2 };

const URGENCY_STYLE = {
  0: { icon: "🚨", ring: "border-red-500 bg-red-50 ring-red-100" },
  1: { icon: "⏰", ring: "border-amber-500 bg-amber-50 ring-amber-100" },
  2: { icon: "📅", ring: "border-sky-500 bg-sky-50 ring-sky-100" },
};

export default function NewRequest() {
  const { user, meta } = useApp();
  const notify = useToast();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const preset = params.get("specialty") ?? "";
  const [step, setStep] = useState(preset ? 1 : 0);
  const [form, setForm] = useState({ specialty: preset, urgency: "", town: user.town, start: "", hours: "1" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [review, setReview] = useState(null);
  const [busy, setBusy] = useState(false);

  const update = (changes) => {
    setForm((f) => ({ ...f, ...changes }));
    setErrors((e) => { const next = { ...e }; Object.keys(changes).forEach((k) => delete next[k]); return next; });
    setError(null);
  };
  const end = form.start ? addHours(form.start, form.hours) : "";
  const payload = { specialty: form.specialty, urgency: form.urgency, town: form.town, start: form.start, end };

  const fail = (err) => {
    const fieldErrors = err.errors ?? {};
    if (fieldErrors.end && !fieldErrors.start) fieldErrors.hours = fieldErrors.end;
    setErrors(fieldErrors);
    setError(err);
    const steps = Object.keys(fieldErrors).map((k) => STEP_OF[k]).filter((s) => s !== undefined);
    if (steps.length) setStep(Math.min(...steps));
  };

  const next = async () => {
    if (step === 0 && !form.specialty) return setErrors({ specialty: "Choose the kind of doctor you need." });
    if (step === 1 && form.urgency === "") return setErrors({ urgency: "Choose how urgent it is." });
    if (step === 2) {
      const problems = {};
      if (!form.start) problems.start = "Choose when the doctor should arrive.";
      else if (end > "24:00") problems.hours = `That would end after midnight. Choose a shorter visit or an earlier start.`;
      if (Object.keys(problems).length) return setErrors(problems);
      setBusy(true);
      try {
        setReview(await post("/requests/review", payload));
        setError(null);
        setStep(3);
      } catch (err) {
        fail(err);
      } finally {
        setBusy(false);
      }
      return;
    }
    setErrors({});
    setStep(step + 1);
  };

  const send = async () => {
    setBusy(true);
    try {
      const data = await post("/requests", payload);
      notify("Your request has been sent. We will show the doctor here as soon as one is booked.");
      navigate("/requests", { state: { fresh: data.request?.id } });
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="text-2xl font-bold text-slate-900">Request a doctor</h1>
      <p className="mt-1 text-slate-600">Answer three short questions. Nothing is sent until you press <strong>Send request</strong>.</p>
      <Steps steps={STEPS} current={step} onPick={(i) => i < step && setStep(i)} />

      <Card>
        <FormAlert error={error && !Object.keys(errors).length ? error : null} />

        {step === 0 && (
          <Field label="What kind of doctor do you need?" error={errors.specialty}
            hint="Not sure? Choose General Practice: they treat most common problems.">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {Object.entries(meta.specialties).map(([name, n]) => (
                <BigChoice key={name} selected={form.specialty === name} onClick={() => update({ specialty: name })}
                  title={name} text={specialtyHelp(name) || `${n} doctors`} />
              ))}
            </div>
          </Field>
        )}

        {step === 1 && (
          <Field label="How urgent is it?" error={errors.urgency}
            hint="Emergencies are always handled first, then urgent requests, then routine ones.">
            <div className="grid gap-3 sm:grid-cols-3">
              {meta.urgency.map((u) => (
                <BigChoice key={u.level} selected={String(form.urgency) === String(u.level)}
                  selectedClass={URGENCY_STYLE[u.level].ring} onClick={() => update({ urgency: String(u.level) })}
                  title={<><span className="mr-1.5" aria-hidden="true">{URGENCY_STYLE[u.level].icon}</span>{u.label}</>}
                  text={u.meaning} />
              ))}
            </div>
          </Field>
        )}

        {step === 2 && (
          <div className="space-y-5">
            <SelectInput label="Which town should the doctor come to?" name="town" value={form.town}
              onChange={(e) => update({ town: e.target.value })} error={errors.town} options={meta.towns}
              hint={form.town === user.town ? "This is your home town. Change it if you need the doctor somewhere else." : undefined} />
            <div className="grid gap-5 sm:grid-cols-2">
              <SelectInput label="What time should the doctor arrive (today)?" name="start" value={form.start}
                onChange={(e) => update({ start: e.target.value })} error={errors.start}
                placeholder="Choose a time" options={TIMES} />
              <SelectInput label="How long do you need the doctor?" name="hours" value={form.hours}
                onChange={(e) => update({ hours: e.target.value })} error={errors.hours ?? errors.end} options={DURATIONS} />
            </div>
            {form.start && end <= "24:00" && (
              <p className="rounded-lg bg-slate-50 px-4 py-3 text-slate-700">
                The doctor would be with you from <strong>{clock(form.start)}</strong> to <strong>{clock(end)}</strong>.
              </p>
            )}
          </div>
        )}

        {step === 3 && review && (
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Is this right?</h2>
            <p className="mt-3 text-lg leading-relaxed text-slate-800">
              A <strong>{review.specialty}</strong> doctor{specialtyHelp(review.specialty) && ` (${specialtyHelp(review.specialty).toLowerCase()})`},
              in <strong>{review.town}</strong>, today from <strong>{clock(form.start)}</strong> to <strong>{clock(end)}</strong>{" "}
              ({duration(Number(form.hours))}). Marked as <strong>{review.urgency.label.toLowerCase()}</strong>.
            </p>
            {review.doctors ? (
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                <Fact label="Doctors who could come" value={`${review.doctors}`} note={`The closest is ${review.nearest_km === 0 ? `in ${review.nearest_town}` : `${km(review.nearest_km)} away, in ${review.nearest_town}`}.`} />
                <Fact label="Expected cost" value={review.fee_min === review.fee_max ? birr(review.fee_min) : `${birr(review.fee_min)} – ${birr(review.fee_max)}`}
                  note="The exact amount depends on which doctor comes." />
              </div>
            ) : (
              <p className="mt-5 rounded-lg bg-amber-50 px-4 py-3 text-amber-900">
                ⚠️ We have no checked {review.specialty} doctor who can reach {review.town} by road, so we will probably not find one.
                You can still send it, or go back and choose another kind of doctor.
              </p>
            )}
            <div className="mt-6 rounded-lg bg-brand-50 px-5 py-4 text-slate-700">
              <h3 className="font-semibold text-brand-800">What happens after you send it</h3>
              <ol className="mt-2 list-decimal space-y-1 pl-5">
                <li>Your request joins the waiting list. Emergencies are handled first.</li>
                <li>HakimLink picks the <strong>closest doctor who is free</strong> at that time and whose license has been checked.</li>
                <li>You will see the doctor's name and the cost under <strong>My requests</strong>.</li>
              </ol>
            </div>
          </div>
        )}

        <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-5">
          <Button variant="secondary" onClick={() => (step === 0 ? navigate(-1) : setStep(step - 1))}>
            {step === 0 ? "Cancel" : "← Back"}
          </Button>
          {step < 3 ? (
            <Button busy={busy} onClick={next}>Next →</Button>
          ) : (
            <Button busy={busy} onClick={send} className="px-6 text-base">Send request</Button>
          )}
        </div>
      </Card>
    </div>
  );
}

function BigChoice({ selected, onClick, title, text, selectedClass = "border-brand-600 bg-brand-50 ring-brand-100" }) {
  return (
    <button type="button" onClick={onClick} aria-pressed={selected}
      className={`rounded-xl border-2 p-4 text-left transition ${selected ? `${selectedClass} ring-4` : "border-slate-200 bg-white hover:border-brand-400"}`}>
      <span className="block font-semibold text-slate-900">{title}</span>
      {text && <span className="mt-0.5 block text-sm text-slate-600">{text}</span>}
    </button>
  );
}

function Fact({ label, value, note }) {
  return (
    <div className="rounded-lg border border-slate-200 px-4 py-3">
      <div className="text-sm text-slate-500">{label}</div>
      <div className="text-xl font-bold text-slate-900">{value}</div>
      {note && <div className="text-sm text-slate-600">{note}</div>}
    </div>
  );
}
