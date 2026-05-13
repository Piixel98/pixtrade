import React from "react";

import { useSettingsStore } from "@/features/settings/settingsStore";
import type { PreferencesSettings as Preferences, ToastFn } from "@/features/settings/settingsTypes";

export function PreferencesSettings({ onToast }: { onToast: ToastFn }) {
  const settings = useSettingsStore((state) => state.settings);
  const savePreferences = useSettingsStore((state) => state.savePreferences);
  const isSaving = useSettingsStore((state) => state.isSaving);
  const [draft, setDraft] = React.useState<Preferences | null>(settings?.preferences ?? null);

  React.useEffect(() => setDraft(settings?.preferences ?? null), [settings]);
  if (!draft) return null;

  const update = <K extends keyof Preferences>(key: K, value: Preferences[K]) => {
    setDraft((current) => (current ? { ...current, [key]: value } : current));
  };

  return (
    <section className="card space-y-5 p-5">
      <Header title="Preferences" description="Workspace defaults applied after sign-in and saved per user." />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        <Select label="Default landing page" value={draft.defaultLandingPage} options={["/dashboard", "/market", "/risk", "/reports"]} onChange={(value) => update("defaultLandingPage", value)} />
        <Select label="Account mode" value={draft.accountMode} options={["Paper", "Live-readonly", "Research"]} onChange={(value) => update("accountMode", value as Preferences["accountMode"])} />
        <Select label="Default currency" value={draft.defaultCurrency} options={["USD", "EUR", "GBP", "JPY"]} onChange={(value) => update("defaultCurrency", value)} />
        <Input label="Timezone" value={draft.timezone} onChange={(value) => update("timezone", value)} />
        <Select label="Date format" value={draft.dateFormat} options={["YYYY-MM-DD", "DD/MM/YYYY", "MM/DD/YYYY"]} onChange={(value) => update("dateFormat", value)} />
        <Select label="Number format" value={draft.numberFormat} options={["1,234.56", "1.234,56"]} onChange={(value) => update("numberFormat", value)} />
        <Select label="PnL display" value={draft.pnlDisplay} options={["currency", "percent", "both"]} onChange={(value) => update("pnlDisplay", value as Preferences["pnlDisplay"])} />
        <Input label="Auto-refresh interval seconds" type="number" value={String(draft.autoRefreshInterval)} onChange={(value) => update("autoRefreshInterval", Number(value))} />
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <Toggle checked={draft.confirmBeforeLiveTrading} label="Confirm before live trading" onChange={(value) => update("confirmBeforeLiveTrading", value)} />
        <Toggle checked={draft.compactMode} label="Compact mode" onChange={(value) => update("compactMode", value)} />
      </div>
      <SaveButton disabled={isSaving} label={isSaving ? "Saving..." : "Save preferences"} onClick={async () => { await savePreferences(draft); onToast("success", "Preferences saved"); }} />
    </section>
  );
}

export function Header({ title, description }: { title: string; description: string }) {
  return <div><h2 className="text-lg font-semibold">{title}</h2><p className="text-sm text-secondary">{description}</p></div>;
}

export function Input({ label, onChange, type = "text", value }: { label: string; onChange: (value: string) => void; type?: string; value: string }) {
  return <label className="text-sm text-secondary">{label}<input className="mt-1 w-full rounded-xl border border-border bg-background px-3 py-2 text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20" onChange={(event) => onChange(event.target.value)} type={type} value={value} /></label>;
}

export function Select({ label, onChange, options, value }: { label: string; onChange: (value: string) => void; options: string[]; value: string }) {
  return <label className="text-sm text-secondary">{label}<select className="mt-1 w-full rounded-xl border border-border bg-background px-3 py-2 text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20" onChange={(event) => onChange(event.target.value)} value={value}>{options.map((option) => <option key={option}>{option}</option>)}</select></label>;
}

export function Toggle({ checked, label, onChange }: { checked: boolean; label: string; onChange: (value: boolean) => void }) {
  return <label className="flex items-center justify-between rounded-xl border border-border bg-surface p-3 text-sm"><span>{label}</span><input checked={checked} className="h-4 w-4 accent-primary" onChange={(event) => onChange(event.target.checked)} type="checkbox" /></label>;
}

export function SaveButton({ disabled, label, onClick }: { disabled: boolean; label: string; onClick: () => void }) {
  return <div className="flex justify-end"><button className="btn-primary" disabled={disabled} onClick={onClick} type="button">{label}</button></div>;
}
