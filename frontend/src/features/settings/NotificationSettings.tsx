import React from "react";

import { Header, Input, SaveButton, Toggle } from "@/features/settings/PreferencesSettings";
import { useSettingsStore } from "@/features/settings/settingsStore";
import type { NotificationSettings as Notifications, ToastFn } from "@/features/settings/settingsTypes";

export function NotificationSettings({ onToast }: { onToast: ToastFn }) {
  const settings = useSettingsStore((state) => state.settings);
  const saveNotifications = useSettingsStore((state) => state.saveNotifications);
  const isSaving = useSettingsStore((state) => state.isSaving);
  const [draft, setDraft] = React.useState<Notifications | null>(settings?.notifications ?? null);

  React.useEffect(() => setDraft(settings?.notifications ?? null), [settings]);
  if (!draft) return null;

  const update = <K extends keyof Notifications>(key: K, value: Notifications[K]) => {
    setDraft((current) => (current ? { ...current, [key]: value } : current));
  };

  return (
    <section className="card space-y-5 p-5">
      <Header title="Notifications" description="Choose which operational events should notify you." />
      <div className="grid gap-3 md:grid-cols-3">
        <Toggle checked={draft.inApp} label="In-app notifications" onChange={(value) => update("inApp", value)} />
        <Toggle checked={draft.email} label="Email notifications" onChange={(value) => update("email", value)} />
        <Toggle checked={draft.telegram} label="Telegram notifications" onChange={(value) => update("telegram", value)} />
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <Input label="Webhook URL" value={draft.webhookUrl} onChange={(value) => update("webhookUrl", value)} />
        <Input label="Quiet hours start" value={draft.quietHoursStart} onChange={(value) => update("quietHoursStart", value)} />
        <Input label="Quiet hours end" value={draft.quietHoursEnd} onChange={(value) => update("quietHoursEnd", value)} />
      </div>
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        <Toggle checked={draft.riskAlerts} label="Risk alerts" onChange={(value) => update("riskAlerts", value)} />
        <Toggle checked={draft.orderEvents} label="Order events" onChange={(value) => update("orderEvents", value)} />
        <Toggle checked={draft.positionUpdates} label="Position updates" onChange={(value) => update("positionUpdates", value)} />
        <Toggle checked={draft.brokerConnectionStatus} label="Broker status" onChange={(value) => update("brokerConnectionStatus", value)} />
        <Toggle checked={draft.backtestCompletion} label="Backtest completion" onChange={(value) => update("backtestCompletion", value)} />
        <Toggle checked={draft.optimizationCompletion} label="Optimization completion" onChange={(value) => update("optimizationCompletion", value)} />
        <Toggle checked={draft.systemHealth} label="System health" onChange={(value) => update("systemHealth", value)} />
      </div>
      <div className="flex flex-wrap justify-end gap-3">
        <button className="btn-secondary" onClick={() => onToast("success", "Test notification delivered in-app")} type="button">
          Test notification
        </button>
        <SaveButton disabled={isSaving} label={isSaving ? "Saving..." : "Save notifications"} onClick={async () => { await saveNotifications(draft); onToast("success", "Notifications saved"); }} />
      </div>
    </section>
  );
}
