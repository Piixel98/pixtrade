import { create } from "zustand";

import { useAuthStore } from "@/features/auth/authStore";
import { settingsService } from "@/features/settings/settingsService";
import type {
  DisplaySettings,
  NotificationSettings,
  PreferencesSettings,
  TradingDefaultsSettings,
  UserProfile,
  UserSession,
  UserSettings,
} from "@/features/settings/settingsTypes";

type SettingsState = {
  profile: UserProfile | null;
  settings: UserSettings | null;
  sessions: UserSession[];
  isLoading: boolean;
  isSaving: boolean;
  error: string | null;
  load: () => Promise<void>;
  saveProfile: (profile: UserProfile) => Promise<void>;
  savePreferences: (values: PreferencesSettings) => Promise<void>;
  saveTradingDefaults: (values: TradingDefaultsSettings) => Promise<void>;
  saveNotifications: (values: NotificationSettings) => Promise<void>;
  saveDisplay: (values: DisplaySettings) => Promise<void>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
  revokeSession: (sessionId: string) => Promise<void>;
  revokeOtherSessions: () => Promise<number>;
};

export const useSettingsStore = create<SettingsState>((set, get) => ({
  profile: null,
  settings: null,
  sessions: [],
  isLoading: false,
  isSaving: false,
  error: null,

  async load() {
    const token = requireAccessToken();
    set({ isLoading: true, error: null });
    try {
      const [profile, settings, sessions] = await Promise.all([
        settingsService.getProfile(token),
        settingsService.getSettings(token),
        settingsService.getSessions(token),
      ]);
      set({ profile, settings, sessions, isLoading: false });
    } catch {
      set({ error: "Unable to load profile settings.", isLoading: false });
    }
  },

  async saveProfile(profile) {
    await save(async (token) => {
      const saved = await settingsService.updateProfile(token, profile);
      set({ profile: saved });
    }, set);
  },

  async savePreferences(values) {
    await saveSection((token) => settingsService.savePreferences(token, values), set);
  },

  async saveTradingDefaults(values) {
    await saveSection((token) => settingsService.saveTradingDefaults(token, values), set);
  },

  async saveNotifications(values) {
    await saveSection((token) => settingsService.saveNotifications(token, values), set);
  },

  async saveDisplay(values) {
    await saveSection((token) => settingsService.saveDisplay(token, values), set);
  },

  async changePassword(currentPassword, newPassword) {
    await save(async (token) => {
      await settingsService.changePassword(token, currentPassword, newPassword);
      const profile = await settingsService.getProfile(token);
      const sessions = await settingsService.getSessions(token);
      set({ profile, sessions });
    }, set);
  },

  async revokeSession(sessionId) {
    await save(async (token) => {
      await settingsService.revokeSession(token, sessionId);
      set({ sessions: get().sessions.filter((session) => session.id !== sessionId) });
    }, set);
  },

  async revokeOtherSessions() {
    let revoked = 0;
    await save(async (token) => {
      revoked = await settingsService.revokeOtherSessions(token);
      set({ sessions: await settingsService.getSessions(token) });
    }, set);
    return revoked;
  },
}));

async function save(
  action: (token: string) => Promise<void>,
  set: (state: Partial<SettingsState>) => void,
): Promise<void> {
  const token = requireAccessToken();
  set({ isSaving: true, error: null });
  try {
    await action(token);
    set({ isSaving: false });
  } catch {
    set({ error: "Unable to save changes.", isSaving: false });
    throw new Error("Unable to save changes.");
  }
}

async function saveSection(
  action: (token: string) => Promise<UserSettings>,
  set: (state: Partial<SettingsState>) => void,
): Promise<void> {
  await save(async (token) => {
    const settings = await action(token);
    set({ settings });
  }, set);
}

function requireAccessToken(): string {
  const token = useAuthStore.getState().accessToken;
  if (!token) {
    throw new Error("Authenticated session required");
  }
  return token;
}
