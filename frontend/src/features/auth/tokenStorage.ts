import type { AuthSession } from "@/features/auth/authTypes";

const ACCESS_TOKEN_KEY = "pixtrade.access_token";
const REFRESH_TOKEN_KEY = "pixtrade.refresh_token";
const USER_KEY = "pixtrade.user";

export const tokenStorage = {
  read(): AuthSession | null {
    const accessToken = window.localStorage.getItem(ACCESS_TOKEN_KEY);
    const refreshToken = window.localStorage.getItem(REFRESH_TOKEN_KEY);
    const rawUser = window.localStorage.getItem(USER_KEY);
    if (!accessToken || !refreshToken || !rawUser) {
      return null;
    }
    try {
      const user = JSON.parse(rawUser) as unknown;
      if (!isStoredUser(user)) {
        return null;
      }
      return { accessToken, refreshToken, user };
    } catch {
      return null;
    }
  },
  write(session: AuthSession): void {
    window.localStorage.setItem(ACCESS_TOKEN_KEY, session.accessToken);
    window.localStorage.setItem(REFRESH_TOKEN_KEY, session.refreshToken);
    window.localStorage.setItem(USER_KEY, JSON.stringify(session.user));
  },
  clear(): void {
    window.localStorage.removeItem(ACCESS_TOKEN_KEY);
    window.localStorage.removeItem(REFRESH_TOKEN_KEY);
    window.localStorage.removeItem(USER_KEY);
  },
};

function isStoredUser(value: unknown): value is AuthSession["user"] {
  return (
    typeof value === "object" &&
    value !== null &&
    "email" in value &&
    "roles" in value &&
    "permissions" in value &&
    typeof value.email === "string" &&
    Array.isArray(value.roles) &&
    Array.isArray(value.permissions)
  );
}

