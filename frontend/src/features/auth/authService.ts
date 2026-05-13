import { z } from "zod";

import type { AuthSession, LoginCredentials } from "@/features/auth/authTypes";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

const userSchema = z.object({
  email: z.string(),
  roles: z.array(z.string()),
  permissions: z.array(z.string()),
});

const tokenSchema = z.object({
  access_token: z.string(),
  refresh_token: z.string(),
  user: userSchema,
});

const meSchema = userSchema;

export const authService = {
  async login(credentials: LoginCredentials): Promise<AuthSession> {
    const response = await postJson("/auth/login", {
      email: credentials.email,
      password: credentials.password,
    });
    const parsed = tokenSchema.parse(response);
    return toSession(parsed);
  },

  async refresh(refreshToken: string): Promise<AuthSession> {
    const response = await postJson("/auth/refresh", { refresh_token: refreshToken });
    return toSession(tokenSchema.parse(response));
  },

  async me(accessToken: string) {
    const response = await fetch(`${API_BASE_URL}/auth/me`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    if (!response.ok) {
      throw new Error("Session validation failed");
    }
    return meSchema.parse(await response.json());
  },

  async logout(accessToken: string | null, refreshToken: string | null): Promise<void> {
    if (!accessToken && !refreshToken) {
      return;
    }
    await fetch(`${API_BASE_URL}/auth/logout`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  },
};

async function postJson(path: string, body: object): Promise<unknown> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error("Authentication failed");
  }
  return response.json();
}

function toSession(parsed: z.infer<typeof tokenSchema>): AuthSession {
  return {
    accessToken: parsed.access_token,
    refreshToken: parsed.refresh_token,
    user: {
      email: parsed.user.email,
      roles: parsed.user.roles,
      permissions: parsed.user.permissions as AuthSession["user"]["permissions"],
    },
  };
}

