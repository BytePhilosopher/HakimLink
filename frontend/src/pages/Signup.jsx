import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button, ChoiceCards, Field, FormAlert, Loading, SelectInput, TextInput } from "../components/ui.jsx";
import { useApp, useToast } from "../lib/app.jsx";
import { AuthShell } from "./Login.jsx";

const EMPTY = { role: "patient", username: "", name: "", town: "", phone: "", password: "", password2: "" };

export default function Signup() {
  const { meta, signup } = useApp();
  const notify = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  if (!meta) return <Loading />;
  const set = (name) => (event) => setForm({ ...form, [name]: event.target.value });

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const user = await signup(form);
      notify(`Account created. Welcome, ${user.name}!`);
      navigate("/", { replace: true });
    } catch (err) {
      setErrors(err.errors ?? {});
      setError(err);
      setForm((f) => ({ ...f, password: "", password2: "" }));
    } finally {
      setBusy(false);
    }
  };

  const isPatient = form.role === "patient";

  return (
    <AuthShell wide title="Create an account">
      <form onSubmit={submit} className="space-y-5" noValidate>
        <FormAlert error={error} />
        <Field label="I am a…" error={errors.role}>
          <ChoiceCards name="role" value={form.role} onChange={(role) => setForm({ ...form, role })}
            options={meta.roles.map((r) => ({ value: r.value, label: r.label, hint: r.hint }))} />
        </Field>
        <div className="grid gap-5 sm:grid-cols-2">
          <TextInput label="Username" name="username" autoComplete="username" value={form.username}
            onChange={set("username")} error={errors.username} hint={`${meta.rules.username}.`} />
          <TextInput label={isPatient ? "Full name" : "Clinic or health-center name"} name="name" value={form.name}
            onChange={set("name")} error={errors.name} placeholder={isPatient ? "e.g. Abebe Kebede" : "e.g. Hawassa Health Center"} />
          <SelectInput label="Home town" name="town" value={form.town} onChange={set("town")} error={errors.town}
            options={meta.towns} placeholder="Choose your town" />
          <TextInput label="Mobile number" name="phone" type="tel" value={form.phone} onChange={set("phone")}
            error={errors.phone} placeholder="0911 22 33 44" hint={`${meta.rules.phone}.`} />
          <TextInput label="Password" name="password" type="password" autoComplete="new-password" value={form.password}
            onChange={set("password")} error={errors.password} hint={`${meta.rules.password}.`} />
          <TextInput label="Repeat password" name="password2" type="password" autoComplete="new-password"
            value={form.password2} onChange={set("password2")} error={errors.password2} />
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" busy={busy}>Create account</Button>
          <Link to="/login" className="text-sm font-semibold text-brand-700 hover:underline">I already have an account</Link>
        </div>
        <p className="border-t border-slate-100 pt-4 text-sm text-slate-600">
          Are you a doctor? <Link to="/signup/doctor" className="font-semibold text-brand-700 hover:underline">Register as a doctor →</Link>
        </p>
      </form>
    </AuthShell>
  );
}
