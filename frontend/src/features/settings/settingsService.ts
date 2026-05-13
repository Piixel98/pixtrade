import { z } from "zod";

import type {
  DisplaySettings,
  NotificationSettings,
  PreferencesSettings,
  TradingDefaultsSettings,
  UserProfile,
  UserSession,
  UserSettings,
} from "@/features/settings/settingsTypes";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

const profileSchema = z.object({
  user_id: z.string(),
  email: z.string(),
  roles: z.array(z.string()),
  created_at: z.string(),
  first_name: z.string(),
  last_name: z.string(),
  display_name: z.string(),
  phone_number: z.string(),
  timezone: z.string(),
  locale: z.string(),
  job_title: z.string(),
  company: z.string(),
  avatar_initials: z.string(),
  avatar_color: z.string(),
  last_password_change_at: z.string().nullable(),
});

const settingsSchema = z.object({
  preferences: z.record(z.unknown()),
  trading_defaults: z.record(z.unknown()),
  notifications: z.record(z.unknown()),
  display: z.record(z.unknown()),
});

const sessionsSchema = z.object({
  sessions: z.array(
    z.object({
      id: z.string(),
      device: z.string(),
      ip: z.string(),
      location: z.string(),
      created_at: z.string(),
      last_seen_at: z.string(),
      current: z.boolean(),
    }),
  ),
});

export const settingsService = {
  async getProfile(accessToken: string): Promise<UserProfile> {
    return toProfile(profileSchema.parse(await request("/users/me/profile", accessToken)));
  },

  async updateProfile(accessToken: string, profile: UserProfile): Promise<UserProfile> {
    const body = {
      first_name: profile.firstName,
      last_name: profile.lastName,
      display_name: profile.displayName,
      phone_number: profile.phoneNumber,
      timezone: profile.timezone,
      locale: profile.locale,
      job_title: profile.jobTitle,
      company: profile.company,
      avatar_initials: profile.avatarInitials,
      avatar_color: profile.avatarColor,
    };
    return toProfile(profileSchema.parse(await request("/users/me/profile", accessToken, "PATCH", body)));
  },

  async getSettings(accessToken: string): Promise<UserSettings> {
    return toSettings(settingsSchema.parse(await request("/users/me/settings", accessToken)));
  },

  async savePreferences(accessToken: string, values: PreferencesSettings): Promise<UserSettings> {
    return patchSection(accessToken, "/users/me/preferences", toSnake(values));
  },

  async saveTradingDefaults(
    accessToken: string,
    values: TradingDefaultsSettings,
  ): Promise<UserSettings> {
    return patchSection(accessToken, "/users/me/trading-defaults", toSnake(values));
  },

  async saveNotifications(accessToken: string, values: NotificationSettings): Promise<UserSettings> {
    return patchSection(accessToken, "/users/me/notifications", toSnake(values));
  },

  async saveDisplay(accessToken: string, values: DisplaySettings): Promise<UserSettings> {
    return patchSection(accessToken, "/users/me/display", toSnake(values));
  },

  async changePassword(
    accessToken: string,
    currentPassword: string,
    newPassword: string,
  ): Promise<void> {
    await request("/users/me/change-password", accessToken, "POST", {
      current_password: currentPassword,
      new_password: newPassword,
    });
  },

  async getSessions(accessToken: string): Promise<UserSession[]> {
    const parsed = sessionsSchema.parse(await request("/users/me/sessions", accessToken));
    return parsed.sessions.map((session) => ({
      id: session.id,
      device: session.device,
      ip: session.ip,
      location: session.location,
      createdAt: session.created_at,
      lastSeenAt: session.last_seen_at,
      current: session.current,
    }));
  },

  async revokeSession(accessToken: string, sessionId: string): Promise<void> {
    await request(`/users/me/sessions/${sessionId}`, accessToken, "DELETE");
  },

  async revokeOtherSessions(accessToken: string): Promise<number> {
    const response = z
      .object({ revoked: z.number() })
      .parse(await request("/users/me/sessions/revoke-others", accessToken, "POST"));
    return response.revoked;
  },
};

async function patchSection(
  accessToken: string,
  path: string,
  values: Record<string, unknown>,
): Promise<UserSettings> {
  const parsed = settingsSchema.parse(await request(path, accessToken, "PATCH", { values }));
  return toSettings(parsed);
}

async function request(
  path: string,
  accessToken: string,
  method = "GET",
  body?: object,
): Promise<unknown> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${accessToken}`,
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    throw new Error("Settings request failed");
  }
  return response.json();
}

function toProfile(value: z.infer<typeof profileSchema>): UserProfile {
  return {
    userId: value.user_id,
    email: value.email,
    roles: value.roles,
    createdAt: value.created_at,
    firstName: value.first_name,
    lastName: value.last_name,
    displayName: value.display_name,
    phoneNumber: value.phone_number,
    timezone: value.timezone,
    locale: value.locale,
    jobTitle: value.job_title,
    company: value.company,
    avatarInitials: value.avatar_initials,
    avatarColor: value.avatar_color,
    lastPasswordChangeAt: value.last_password_change_at,
  };
}

function toSettings(value: z.infer<typeof settingsSchema>): UserSettings {
  return {
    preferences: toCamel(value.preferences) as PreferencesSettings,
    tradingDefaults: toCamel(value.trading_defaults) as TradingDefaultsSettings,
    notifications: toCamel(value.notifications) as NotificationSettings,
    display: toCamel(value.display) as DisplaySettings,
  };
}

function toCamel(value: Record<string, unknown>): Record<string, unknown> {
  return Object.fromEntries(
    Object.entries(value).map(([key, item]) => [key.replace(/_([a-z])/g, (_, char: string) => char.toUpperCase()), item]),
  );
}

function toSnake(value: Record<string, unknown>): Record<string, unknown> {
  return Object.fromEntries(
    Object.entries(value).map(([key, item]) => [key.replace(/[A-Z]/g, (char) => `_${char.toLowerCase()}`), item]),
  );
}
