import React from "react";

import { Header, Input, SaveButton, Select } from "@/features/settings/PreferencesSettings";
import { useSettingsStore } from "@/features/settings/settingsStore";
import type { ToastFn, TradingDefaultsSettings as TradingDefaults } from "@/features/settings/settingsTypes";
import { validateTradingDefaults } from "@/features/settings/settingsValidation";

export function TradingDefaultsSettings({ onToast }: { onToast: ToastFn }) {
  const settings = useSettingsStore((state) => state.settings);
  const saveTradingDefaults = useSettingsStore((state) => state.saveTradingDefaults);
  const isSaving = useSettingsStore((state) => state.isSaving);
  const [draft, setDraft] = React.useState<TradingDefaults | null>(settings?.tradingDefaults ?? null);
  const [errors, setErrors] = React.useState<Record<string, string>>({});

  React.useEffect(() => setDraft(settings?.tradingDefaults ?? null), [settings]);
  if (!draft) return null;

  const update = <K extends keyof TradingDefaults>(key: K, value: TradingDefaults[K]) => {
    setDraft((current) => (current ? { ...current, [key]: value } : current));
  };

  return (
    <section className="card space-y-5 p-5">
      <Header
        title="Trading Defaults"
        description="Defaults speed up order entry but never bypass backend risk policies."
      />
      <div className="rounded-xl border border-warning/40 bg-warning/10 p-3 text-sm text-warning">
        Risk manager checks still apply to every paper and live order.
      </div>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        <Select label="Default pair" value={draft.defaultPair} options={["EUR_USD", "GBP_USD", "USD_JPY", "EUR_JPY", "AUD_USD", "USD_CHF"]} onChange={(value) => update("defaultPair", value)} />
        <Select label="Default timeframe" value={draft.defaultTimeframe} options={["M5", "M15", "H1", "H4", "D"]} onChange={(value) => update("defaultTimeframe", value)} />
        <NumberField error={errors.defaultLotSize} label="Default lot size" value={draft.defaultLotSize} onChange={(value) => update("defaultLotSize", value)} />
        <NumberField error={errors.defaultRiskPerTrade} label="Risk per trade %" value={draft.defaultRiskPerTrade} onChange={(value) => update("defaultRiskPerTrade", value)} />
        <NumberField label="Stop loss pips" value={draft.defaultStopLossPips} onChange={(value) => update("defaultStopLossPips", value)} />
        <NumberField label="Take profit pips" value={draft.defaultTakeProfitPips} onChange={(value) => update("defaultTakeProfitPips", value)} />
        <NumberField label="Max daily loss warning %" value={draft.maxDailyLossWarning} onChange={(value) => update("maxDailyLossWarning", value)} />
        <NumberField error={errors.maxOpenPositionsWarning} label="Max open positions warning" value={draft.maxOpenPositionsWarning} onChange={(value) => update("maxOpenPositionsWarning", value)} />
        <NumberField label="Slippage tolerance pips" value={draft.defaultSlippageTolerance} onChange={(value) => update("defaultSlippageTolerance", value)} />
        <Select label="Default broker" value={draft.defaultBroker} options={["PaperBroker", "OANDA Demo", "IBKR Gateway", "MT5 Bridge"]} onChange={(value) => update("defaultBroker", value)} />
      </div>
      <SaveButton
        disabled={isSaving}
        label={isSaving ? "Saving..." : "Save trading defaults"}
        onClick={async () => {
          const nextErrors = validateTradingDefaults(draft);
          setErrors(nextErrors);
          if (Object.keys(nextErrors).length > 0) {
            onToast("warning", "Fix trading defaults before saving");
            return;
          }
          await saveTradingDefaults(draft);
          onToast("success", "Trading defaults saved");
        }}
      />
    </section>
  );
}

function NumberField({ error, label, onChange, value }: { error?: string; label: string; onChange: (value: number) => void; value: number }) {
  return (
    <div>
      <Input label={label} type="number" value={String(value)} onChange={(next) => onChange(Number(next))} />
      {error ? <p className="mt-1 text-xs text-danger">{error}</p> : null}
    </div>
  );
}
