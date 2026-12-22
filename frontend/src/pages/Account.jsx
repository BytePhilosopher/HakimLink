import { useState } from "react";
import { Button, Card, FormAlert, PageHeader, SelectInput, TextInput } from "../components/ui.jsx";
import { post } from "../lib/api.js";
import { useApp, useToast } from "../lib/app.jsx";

function useForm(initial) {
  const [form, setForm] = useState(initial);
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (name) => (event) => setForm({ ...form, [name]: event.target.value });
  const submit = async (path, onDone) => {
    setBusy(true);
    setError(null);
    try {
      const data = await post(path, form);
      setErrors({});
      onDone(data);
    } catch (err) {
      setErrors(err.errors ?? {});
      setError(err);
    } finally {
      setBusy(false);
    }
  };
  return { form, setForm, errors, error, busy, set, submit };
}

export default function Account() {
  const { user, setUser, meta } = useApp();
  const notify = useToast();
  const profile = useForm({ town: user.town, phone: user.phone });
  const password = useForm({ current_password: "", new_password: "", new_password2: "" });

  const facts = [
    ["Username", user.username],
    ["Account type", user.role_label],
    ["Name", user.name],
    ...(user.is_admin ? [] : [["Town", user.town], ["Phone", user.phone]]),
    ["Member since", user.created || "—"],
  ];

  return (
    <>
      <PageHeader title="My account" />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Profile">
          <dl className="grid grid-cols-[130px_1fr] gap-x-4 gap-y-2 text-sm">
            {facts.map(([k, v]) => (
              <div key={k} className="contents"><dt className="text-slate-500">{k}</dt><dd className="font-medium">{v}</dd></div>
            ))}
          </dl>
          {!user.is_admin && !user.is_doctor && (
            <form className="mt-6 space-y-4 border-t border-slate-100 pt-5" noValidate
              onSubmit={(e) => {
                e.preventDefault();
                profile.submit("/account/profile", (data) => {
                  setUser(data.user);
                  notify(data.message);
                });
              }}>
              <h3 className="text-sm font-semibold text-slate-900">Change town or phone</h3>
              <FormAlert error={profile.error} />
              <div className="grid gap-4 sm:grid-cols-2">
                <SelectInput label="Home town" name="town" value={profile.form.town} onChange={profile.set("town")}
                  error={profile.errors.town} options={meta.towns} />
                <TextInput label="Mobile number" name="phone" type="tel" value={profile.form.phone} onChange={profile.set("phone")}
                  error={profile.errors.phone} hint={`${meta.rules.phone}.`} />
              </div>
              <Button variant="secondary" type="submit" busy={profile.busy}>Save profile</Button>
            </form>
          )}
        </Card>

        <Card title="Change password">
          <form className="space-y-4" noValidate
            onSubmit={(e) => {
              e.preventDefault();
              password.submit("/account/password", (data) => {
                notify(data.message);
                password.setForm({ current_password: "", new_password: "", new_password2: "" });
              });
            }}>
            <FormAlert error={password.error} />
            <TextInput label="Current password" name="current_password" type="password" autoComplete="current-password"
              value={password.form.current_password} onChange={password.set("current_password")} error={password.errors.current_password} />
            <TextInput label="New password" name="new_password" type="password" autoComplete="new-password"
              value={password.form.new_password} onChange={password.set("new_password")} error={password.errors.new_password}
              hint={`${meta.rules.password}.`} />
            <TextInput label="Repeat new password" name="new_password2" type="password" autoComplete="new-password"
              value={password.form.new_password2} onChange={password.set("new_password2")} error={password.errors.new_password2} />
            <Button type="submit" busy={password.busy}>Change password</Button>
          </form>
        </Card>
      </div>
    </>
  );
}
