import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import DoctorDetails, { EMPTY_DOCTOR } from "../components/DoctorDetails.jsx";
import { Button, Field, FormAlert, Loading, TextInput } from "../components/ui.jsx";
import { useApp, useToast } from "../lib/app.jsx";
import { AuthShell } from "./Login.jsx";

const EMPTY = { ...EMPTY_DOCTOR, username: "", password: "", password2: "", confirm: false };

export default function DoctorSignup() {
  const { meta, signupDoctor } = useApp();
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
      await signupDoctor(form);
      notify("Registration sent. We will check your license and notify you.", "success", 9000);
      navigate("/doctor", { replace: true });
    } catch (err) {
      setErrors(err.errors ?? {});
      setError(err);
      setForm((f) => ({ ...f, password: "", password2: "" }));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell wide title="Register as a doctor"
      subtitle="Patients near you can book home visits once we have checked your medical license.">
      <form onSubmit={submit} className="space-y-5" noValidate>
        <FormAlert error={error} />
        <DoctorDetails form={form} setForm={setForm} errors={errors} meta={meta} />
        <div className="grid gap-5 border-t border-slate-100 pt-5 sm:grid-cols-2">
          <TextInput label="Username" name="username" autoComplete="username" value={form.username}
            onChange={set("username")} error={errors.username} hint={`${meta.rules.username}.`} />
          <div className="hidden sm:block" />
          <TextInput label="Password" name="password" type="password" autoComplete="new-password" value={form.password}
            onChange={set("password")} error={errors.password} hint={`${meta.rules.password}.`} />
          <TextInput label="Repeat password" name="password2" type="password" autoComplete="new-password"
            value={form.password2} onChange={set("password2")} error={errors.password2} />
        </div>
        <Field error={errors.confirm}>
          <label className="flex items-start gap-2 text-sm text-slate-700">
            <input type="checkbox" className="mt-1 accent-brand-600" checked={form.confirm}
              onChange={(e) => setForm({ ...form, confirm: e.target.checked })} />
            This license is mine and the details above are true. I understand HakimLink checks the license with the
            Ministry of Health before I can be booked.
          </label>
        </Field>
        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" busy={busy}>Send for review</Button>
          <Link to="/login" className="text-sm font-semibold text-brand-700 hover:underline">I already have an account</Link>
        </div>
      </form>
    </AuthShell>
  );
}
