import React from "react";

import { useSettingsStore } from "@/features/settings/settingsStore";
import type { ToastFn, UserProfile } from "@/features/settings/settingsTypes";
import { validateProfile } from "@/features/settings/settingsValidation";

export function ProfileSettings({ onToast }: { onToast: ToastFn }) {
  const profile = useSettingsStore((state) => state.profile);
  const saveProfile = useSettingsStore((state) => state.saveProfile);
  const isSaving = useSettingsStore((state) => state.isSaving);
  const [draft, setDraft] = React.useState<UserProfile | null>(profile);
  const [errors, setErrors] = React.useState<Record<string, string>>({});

  React.useEffect(() => setDraft(profile), [profile]);

  React.useEffect(() => {
    const listener = (event: BeforeUnloadEvent) => {
      if (JSON.stringify(draft) !== JSON.stringify(profile)) {
        event.preventDefault();
      }
    };
    window.addEventListener("beforeunload", listener);
    return () => window.removeEventListener("beforeunload", listener);
  }, [draft, profile]);

  if (!draft || !profile) {
    return null;
  }

  const dirty = JSON.stringify(draft) !== JSON.stringify(profile);
  const update = (key: keyof UserProfile, value: string) => {
    setDraft((current) => (current ? { ...current, [key]: value } : current));
  };

  return (
    <section className="card space-y-5 p-5">
      <Header
        description="Email, role and account metadata are read-only. Editable fields are saved to your user profile."
        title="Profile"
      />
      {dirty ? (
        <div className="rounded-xl border border-warning/40 bg-warning/10 p-3 text-sm text-warning">
          You have unsaved profile changes.
        </div>
      ) : null}
      <div className="grid gap-4 lg:grid-cols-[160px_1fr]">
        <div className="flex flex-col items-center gap-3 rounded-xl border border-border bg-surface p-4">
          <div
            className="grid h-20 w-20 place-items-center rounded-xl border border-primary/30 bg-primary/10 text-2xl font-semibold text-primary"
            style={{ color: draft.avatarColor }}
          >
            {draft.avatarInitials}
          </div>
          <Field label="Initials" value={draft.avatarInitials} onChange={(value) => update("avatarInitials", value)} />
          <Field label="Avatar color" type="color" value={draft.avatarColor} onChange={(value) => update("avatarColor", value)} />
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <Field label="First name" value={draft.firstName} onChange={(value) => update("firstName", value)} />
          <Field label="Last name" value={draft.lastName} onChange={(value) => update("lastName", value)} />
          <Field
            error={errors.displayName}
            label="Display name"
            value={draft.displayName}
            onChange={(value) => update("displayName", value)}
          />
          <Readonly label="Email" value={draft.email} />
          <Field label="Phone number" value={draft.phoneNumber} onChange={(value) => update("phoneNumber", value)} />
          <Field label="Timezone" value={draft.timezone} onChange={(value) => update("timezone", value)} />
          <Field label="Locale" value={draft.locale} onChange={(value) => update("locale", value)} />
          <Field label="Job title" value={draft.jobTitle} onChange={(value) => update("jobTitle", value)} />
          <Field label="Company" value={draft.company} onChange={(value) => update("company", value)} />
          <Readonly label="User ID" value={draft.userId} />
          <Readonly label="Role" value={draft.roles.join(", ")} />
          <Readonly label="Created" value={new Date(draft.createdAt).toLocaleDateString()} />
        </div>
      </div>
      <Actions
        disabled={!dirty || isSaving}
        isSaving={isSaving}
        onReset={() => {
          setDraft(profile);
          setErrors({});
        }}
        onSave={async () => {
          const nextErrors = validateProfile(draft);
          setErrors(nextErrors);
          if (Object.keys(nextErrors).length > 0) {
            onToast("warning", "Fix profile validation errors before saving");
            return;
          }
          await saveProfile(draft);
          onToast("success", "Profile saved");
        }}
      />
    </section>
  );
}

function Header({ title, description }: { title: string; description: string }) {
  return (
    <div>
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="text-sm text-secondary">{description}</p>
    </div>
  );
}

function Field({
  error,
  label,
  onChange,
  type = "text",
  value,
}: {
  error?: string;
  label: string;
  onChange: (value: string) => void;
  type?: string;
  value: string;
}) {
  return (
    <label className="text-sm text-secondary">
      {label}
      <input
        aria-invalid={Boolean(error)}
        className="mt-1 w-full rounded-xl border border-border bg-background px-3 py-2 text-foreground outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/20"
        onChange={(event) => onChange(event.target.value)}
        type={type}
        value={value}
      />
      {error ? <span className="mt-1 block text-xs text-danger">{error}</span> : null}
    </label>
  );
}

function Readonly({ label, value }: { label: string; value: string }) {
  return (
    <label className="text-sm text-secondary">
      {label}
      <input
        className="mt-1 w-full rounded-xl border border-border bg-surface px-3 py-2 text-secondary"
        readOnly
        value={value}
      />
    </label>
  );
}

function Actions({
  disabled,
  isSaving,
  onReset,
  onSave,
}: {
  disabled: boolean;
  isSaving: boolean;
  onReset: () => void;
  onSave: () => void;
}) {
  return (
    <div className="flex flex-wrap justify-end gap-3">
      <button className="btn-secondary" disabled={disabled} onClick={onReset} type="button">
        Reset changes
      </button>
      <button className="btn-primary" disabled={disabled} onClick={onSave} type="button">
        {isSaving ? "Saving..." : "Save profile"}
      </button>
    </div>
  );
}
