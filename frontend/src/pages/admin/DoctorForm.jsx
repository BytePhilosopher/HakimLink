import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Button, Card, Field, FormAlert, Loading, LoadError, SelectInput, TextInput } from "../../components/ui.jsx";
import { get, post, put } from "../../lib/api.js";
import { useApp, useToast } from "../../lib/app.jsx";

const EMPTY = { license: "", name: "", specialty: "", town: "", rate: "", languages: ["Amharic"], verified: true };

export default function DoctorForm() {
  const { license } = useParams();
  const editing = Boolean(license);
  const { meta, refreshMeta } = useApp();
  const notify = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState(editing ? null : EMPTY);
  const [loadError, setLoadError] = useState(null);
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!editing) return;
    get(`/doctors/${encodeURIComponent(license)}`)
      .then(({ doctor }) => setForm({
        license: doctor.license, name: doctor.name.replace(/^Dr\. /, ""), specialty: doctor.specialty,
        town: doctor.town, rate: String(doctor.rate), languages: doctor.languages, verified: doctor.verified,
      }))
      .catch(setLoadError);
  }, [editing, license]);

  if (loadError) return <LoadError error={loadError} />;
  if (!form) return <Loading />;

  const set = (name) => (event) => setForm({ ...form, [name]: event.target.value });
  const toggleLanguage = (lang) =>
    setForm({ ...form, languages: form.languages.includes(lang) ? form.languages.filter((l) => l !== lang) : [...form.languages, lang] });

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = editing ? await put(`/admin/doctors/${license}`, form) : await post("/admin/doctors", form);
      notify(res.message);
      await refreshMeta();
      navigate(`/doctors/${res.doctor.license}`);
    } catch (err) {
      setErrors(err.errors ?? {});
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl">
      <Card>
        <h1 className="text-2xl font-bold text-slate-900">{editing ? `Edit Dr. ${form.name}` : "Register a doctor"}</h1>
        {editing && <p className="mt-1 text-sm text-slate-500">License {form.license} cannot be changed.</p>}
        <form onSubmit={submit} className="mt-6 space-y-5" noValidate>
          <FormAlert error={error} />
          {!editing && (
            <TextInput label="License number" name="license" value={form.license} onChange={set("license")}
              error={errors.license} placeholder="MOH-2019-04517" hint={`${meta.rules.license}.`} />
          )}
          <div className="grid gap-5 sm:grid-cols-2">
            <TextInput label="Full name" name="name" value={form.name} onChange={set("name")} error={errors.name}
              placeholder="e.g. Selam Tesfaye" hint={'"Dr." is added for you.'} />
            <Field label="Specialty" error={errors.specialty} hint="Pick an existing specialty or type a new one." htmlFor="specialty">
              <input id="specialty" list="specialty-list" className={`input ${errors.specialty ? "input-error" : ""}`}
                value={form.specialty} onChange={set("specialty")} placeholder="Choose or type" />
              <datalist id="specialty-list">{Object.keys(meta.specialties).map((s) => <option key={s} value={s} />)}</datalist>
            </Field>
            <SelectInput label="Town where the doctor works" name="town" value={form.town} onChange={set("town")}
              error={errors.town} options={meta.towns} placeholder="Choose a town" />
            <TextInput label="Hourly rate (ETB)" name="rate" inputMode="numeric" value={form.rate} onChange={set("rate")}
              error={errors.rate} placeholder="600" hint="Whole birr, 100 to 10,000." />
          </div>
          <Field label="Languages" error={errors.languages}>
            <div className="flex flex-wrap gap-x-5 gap-y-2">
              {meta.languages.map((lang) => (
                <label key={lang} className="flex items-center gap-2 text-sm">
                  <input type="checkbox" className="accent-brand-600" checked={form.languages.includes(lang)} onChange={() => toggleLanguage(lang)} />
                  {lang}
                </label>
              ))}
            </div>
          </Field>
          <Field label="License verified with the Ministry of Health?" error={errors.verified}>
            <div className="flex gap-5 text-sm">
              <label className="flex items-center gap-2"><input type="radio" className="accent-brand-600" checked={form.verified} onChange={() => setForm({ ...form, verified: true })} /> Yes, can be booked</label>
              <label className="flex items-center gap-2"><input type="radio" className="accent-brand-600" checked={!form.verified} onChange={() => setForm({ ...form, verified: false })} /> Not yet</label>
            </div>
          </Field>
          <div className="flex gap-2">
            <Button type="submit" busy={busy}>{editing ? "Save changes" : "Register doctor"}</Button>
            <Button type="button" variant="secondary" onClick={() => navigate(-1)}>Cancel</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
