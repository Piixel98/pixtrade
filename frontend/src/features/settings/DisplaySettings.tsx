import React from "react";
import { clsx } from "clsx";

import { Header, SaveButton, Select, Toggle } from "@/features/settings/PreferencesSettings";
import { useSettingsStore } from "@/features/settings/settingsStore";
import type { DisplaySettings as Display, ToastFn } from "@/features/settings/settingsTypes";

const accentColors = ["#00e5b0", "#58a6ff", "#e3b341", "#f778ba"];

export function DisplaySettings({ onToast }: { onToast: ToastFn }) {
  const settings = useSettingsStore((state) => state.settings);
  const saveDisplay = useSettingsStore((state) => state.saveDisplay);
  const isSaving = useSettingsStore((state) => state.isSaving);
  const [draft, setDraft] = React.useState<Display | null>(settings?.display ?? null);

  React.useEffect(() => setDraft(settings?.display ?? null), [settings]);
  if (!draft) return null;

  const update = <K extends keyof Display>(key: K, value: Display[K]) => {
    setDraft((current) => (current ? { ...current, [key]: value } : current));
  };

  return (
    <section className="card space-y-5 p-5">
      <Header title="Display" description="Dark-only workspace appearance and chart rendering preferences." />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        <Select label="Density" value={draft.density} options={["comfortable", "compact"]} onChange={(value) => update("density", value as Display["density"])} />
        <Select label="Chart theme" value={draft.chartTheme} options={["professional", "contrast", "muted"]} onChange={(value) => update("chartTheme", value)} />
        <Select label="Dashboard widget density" value={draft.dashboardWidgetDensity} options={["balanced", "compact", "expanded"]} onChange={(value) => update("dashboardWidgetDensity", value)} />
      </div>
      <div>
        <div className="mb-2 text-sm text-secondary">Accent color</div>
        <div className="flex flex-wrap gap-3">
          {accentColors.map((color) => (
            <button
              aria-label={`Use accent ${color}`}
              className={clsx("h-10 w-10 rounded-xl border transition", draft.accentColor === color ? "border-primary ring-2 ring-primary/30" : "border-border")}
              key={color}
              onClick={() => update("accentColor", color)}
              style={{ background: color }}
              type="button"
            />
          ))}
        </div>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <label className="text-sm text-secondary">Bullish candle color<input className="mt-1 w-full rounded-xl border border-border bg-background px-3 py-2" onChange={(event) => update("bullishCandleColor", event.target.value)} type="color" value={draft.bullishCandleColor} /></label>
        <label className="text-sm text-secondary">Bearish candle color<input className="mt-1 w-full rounded-xl border border-border bg-background px-3 py-2" onChange={(event) => update("bearishCandleColor", event.target.value)} type="color" value={draft.bearishCandleColor} /></label>
      </div>
      <Toggle checked={draft.sidebarCollapsed} label="Start with sidebar collapsed" onChange={(value) => update("sidebarCollapsed", value)} />
      <SaveButton disabled={isSaving} label={isSaving ? "Saving..." : "Save display"} onClick={async () => { await saveDisplay(draft); onToast("success", "Display preferences saved"); }} />
    </section>
  );
}
