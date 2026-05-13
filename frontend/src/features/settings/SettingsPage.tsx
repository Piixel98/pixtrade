import React from "react";
import { KeyRound, MonitorCog, Palette, ShieldCheck, Sliders, UserRound } from "lucide-react";
import { clsx } from "clsx";

import { ApiAccessSettings } from "@/features/settings/ApiAccessSettings";
import { DisplaySettings } from "@/features/settings/DisplaySettings";
import { NotificationSettings } from "@/features/settings/NotificationSettings";
import { PreferencesSettings } from "@/features/settings/PreferencesSettings";
import { ProfileSettings } from "@/features/settings/ProfileSettings";
import { SecuritySettings } from "@/features/settings/SecuritySettings";
import { SessionSettings } from "@/features/settings/SessionSettings";
import { TradingDefaultsSettings } from "@/features/settings/TradingDefaultsSettings";
import { useSettingsStore } from "@/features/settings/settingsStore";
import type { ToastFn } from "@/features/settings/settingsTypes";

type TabId =
  | "profile"
  | "security"
  | "preferences"
  | "trading"
  | "notifications"
  | "display"
  | "sessions"
  | "api";

const tabs: Array<{ id: TabId; label: string; icon: typeof UserRound }> = [
  { id: "profile", label: "Profile", icon: UserRound },
  { id: "security", label: "Security", icon: ShieldCheck },
  { id: "preferences", label: "Preferences", icon: Sliders },
  { id: "trading", label: "Trading Defaults", icon: MonitorCog },
  { id: "notifications", label: "Notifications", icon: KeyRound },
  { id: "display", label: "Display", icon: Palette },
  { id: "sessions", label: "Sessions", icon: ShieldCheck },
  { id: "api", label: "API Access", icon: KeyRound },
];

export function SettingsPage({ onToast }: { onToast: ToastFn }) {
  const [activeTab, setActiveTab] = React.useState<TabId>("profile");
  const { error, isLoading, load, profile, settings } = useSettingsStore();

  React.useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
          <p className="text-sm text-secondary">
            Profile, security and workspace defaults saved per authenticated user.
          </p>
        </div>
        <span className="rounded-full border border-primary/30 bg-primary/10 px-3 py-1 text-xs text-primary">
          User scoped
        </span>
      </div>

      <div className="grid gap-4 xl:grid-cols-[240px_1fr]">
        <aside className="card h-fit p-2">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                className={clsx(
                  "flex w-full cursor-pointer items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm transition",
                  active
                    ? "bg-primary/10 text-primary shadow-[0_0_18px_rgba(0,229,176,0.14)]"
                    : "text-secondary hover:bg-primary/5 hover:text-primary",
                )}
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                type="button"
              >
                <Icon className="h-4 w-4" />
                {tab.label}
              </button>
            );
          })}
        </aside>

        <section className="min-w-0">
          {isLoading ? <SettingsSkeleton /> : null}
          {error ? (
            <div className="card border-danger/40 bg-danger/10 p-4 text-sm text-danger">{error}</div>
          ) : null}
          {!isLoading && profile && settings ? (
            <>
              {activeTab === "profile" ? <ProfileSettings onToast={onToast} /> : null}
              {activeTab === "security" ? <SecuritySettings onToast={onToast} /> : null}
              {activeTab === "preferences" ? <PreferencesSettings onToast={onToast} /> : null}
              {activeTab === "trading" ? <TradingDefaultsSettings onToast={onToast} /> : null}
              {activeTab === "notifications" ? <NotificationSettings onToast={onToast} /> : null}
              {activeTab === "display" ? <DisplaySettings onToast={onToast} /> : null}
              {activeTab === "sessions" ? <SessionSettings onToast={onToast} /> : null}
              {activeTab === "api" ? <ApiAccessSettings /> : null}
            </>
          ) : null}
        </section>
      </div>
    </div>
  );
}

function SettingsSkeleton() {
  return (
    <div className="card space-y-4 p-5">
      <div className="h-6 w-56 animate-pulse rounded bg-surface" />
      <div className="grid gap-3 md:grid-cols-2">
        {Array.from({ length: 6 }).map((_, index) => (
          <div className="h-12 animate-pulse rounded-xl bg-surface" key={index} />
        ))}
      </div>
    </div>
  );
}
