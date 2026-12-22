import { Field, SelectInput, TextInput } from "./ui.jsx";

export const EMPTY_DOCTOR = { name: "", license: "", specialty: "", town: "", phone: "", rate: "", languages: [] };

/** The professional details a doctor sends for review (sign-up and corrections). */
export default function DoctorDetails({ form, setForm, errors, meta }) {
  const set = (name) => (event) => setForm({ ...form, [name]: event.target.value });
  const toggle = (lang) => setForm({
    ...form,
    languages: form.languages.includes(lang) ? form.languages.filter((l) => l !== lang) : [...form.languages, lang],
  });
  return (
    <>
      <div className="grid gap-5 sm:grid-cols-2">
        <TextInput label="Full name" name="name" value={form.name} onChange={set("name")} error={errors.name}
          placeholder="e.g. Meron Alemu" hint="Shown to patients as “Dr. …”." />
        <TextInput label="Medical license number" name="license" value={form.license} onChange={set("license")}
          error={errors.license} placeholder="MOH-2020-12345" hint={`${meta.rules.license}. We check it before you can be booked.`} />
        <SelectInput label="Specialty" name="specialty" value={form.specialty} onChange={set("specialty")}
          error={errors.specialty} options={Object.keys(meta.specialties)} placeholder="Choose your specialty" />
        <SelectInput label="Town you work from" name="town" value={form.town} onChange={set("town")}
          error={errors.town} options={meta.towns} placeholder="Choose a town" />
        <TextInput label="Mobile number" name="phone" type="tel" value={form.phone} onChange={set("phone")}
          error={errors.phone} placeholder="0911 22 33 44" hint="Patients you are booked with can call you." />
        <TextInput label="Hourly rate (ETB)" name="rate" inputMode="numeric" value={form.rate} onChange={set("rate")}
          error={errors.rate} placeholder="600" hint="Whole birr, 100 to 10,000." />
      </div>
      <Field label="Languages you speak with patients" error={errors.languages}>
        <div className="flex flex-wrap gap-x-5 gap-y-2">
          {meta.languages.map((lang) => (
            <label key={lang} className="flex items-center gap-2 text-sm">
              <input type="checkbox" className="accent-brand-600" checked={form.languages.includes(lang)} onChange={() => toggle(lang)} />
              {lang}
            </label>
          ))}
        </div>
      </Field>
    </>
  );
}
