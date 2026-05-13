import React from "react";

import { useSettingsStore } from "@/features/settings/settingsStore";
import type { ToastFn } from "@/features/settings/settingsTypes";
import { passwordStrength } from "@/features/settings/settingsValidation";

export function SecuritySettings({ onToast }: { onToast: ToastFn }) {
  const profile = useSettingsStore((state) => state.profile);
  const changePassword = useSettingsStore((state) => state.changePassword);
  const revokeOtherSessions = useSettingsStore((state) => state.revokeOtherSessions);
  const isSaving = useSettingsStore((state) => state.isSaving);
  const [currentPassword, setCurrentPassword] = React.useState("");
  const [newPassword, setNewPassword] = React.useState("");
  const [confirmPassword, setConfirmPassword] = React.useState("");
  const strength = passwordStrength(newPassword);
  const mismatch = confirmPassword.length > 0 && newPassword !== confirmPassword;

  return (
    <section className="space-y-4">
      <div className="card space-y-4 p-5">
        <div>
          <h2 className="text-lg font-semibold">Security</h2>
          <p className="text-sm text-secondary">
            Password changes revoke other refresh sessions and keep the current session active.
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          <PasswordField label="Current password" value={currentPassword} onChange={setCurrentPassword} />
          <PasswordField label="New password" value={newPassword} onChange={setNewPassword} />
          <PasswordField label="Confirm password" value={confirmPassword} onChange={setConfirmPassword} />
        </div>
        <div>
          <div className="mb-2 flex items-center justify-between text-sm">
            <span className="text-secondary">Password strength</span>
            <span className={strength.valid ? "text-primary" : "text-warning"}>{strength.label}</span>
          </div>
          <div className="h-2 rounded-full bg-surface">
            <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${strength.score * 20}%` }} />
          </div>
          {mismatch ? <p className="mt-2 text-sm text-danger">Password confirmation does not match.</p> : null}
        </div>
        <div className="grid gap-3 text-sm md:grid-cols-2">
          <Info label="Last password change" value={profile?.lastPasswordChangeAt ? new Date(profile.lastPasswordChangeAt).toLocaleString() : "Not changed in this workspace"} />
          <Info label="MFA" value="Not enabled for the local backend. Use network and RBAC controls." />
        </div>
        <div className="flex flex-wrap justify-end gap-3">
          <button
            className="btn-secondary"
            onClick={async () => {
              const revoked = await revokeOtherSessions();
              onToast("success", `${revoked} other sessions revoked`);
            }}
            type="button"
          >
            Logout all other sessions
          </button>
          <button
            className="btn-primary"
            disabled={!currentPassword || !strength.valid || mismatch || isSaving}
            onClick={async () => {
              await changePassword(currentPassword, newPassword);
              setCurrentPassword("");
              setNewPassword("");
              setConfirmPassword("");
              onToast("success", "Password changed");
            }}
            type="button"
          >
            {isSaving ? "Changing..." : "Change password"}
          </button>
        </div>
      </div>
    </section>
  );
}

function PasswordField({
  label,
  onChange,
  value,
}: {
  label: string;
  onChange: (value: string) => void;
  value: string;
}) {
  return (
    <label className="text-sm text-secondary">
      {label}
      <input
        className="mt-1 w-full rounded-xl border border-border bg-background px-3 py-2 text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
        onChange={(event) => onChange(event.target.value)}
        type="password"
        value={value}
      />
    </label>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-border bg-surface p-3">
      <div className="text-secondary">{label}</div>
      <div className="mt-1 text-foreground">{value}</div>
    </div>
  );
}
