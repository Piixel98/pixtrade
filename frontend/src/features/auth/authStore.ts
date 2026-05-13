import { create } from "zustand";

import { authService } from "@/features/auth/authService";
import type { AuthSession, AuthUser, LoginCredentials, Permission } from "@/features/auth/authTypes";
import { tokenStorage } from "@/features/auth/tokenStorage";

type AuthState = {
  user: AuthUser | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  login: (credentials: LoginCredentials) => Promise<void>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<void>;
  hasPermission: (permission?: Permission) => boolean;
};

const initialSession = typeof window === "undefined" ? null : tokenStorage.read();

export const useAuthStore = create<AuthState>((set, get) => ({
  user: initialSession?.user ?? null,
  accessToken: initialSession?.accessToken ?? null,
  refreshToken: initialSession?.refreshToken ?? null,
  isAuthenticated: Boolean(initialSession?.accessToken),
  isLoading: false,
  error: null,

  async login(credentials) {
    set({ isLoading: true, error: null });
    try {
      const session = await authService.login(credentials);
      persistIfRequested(session, credentials.remember);
      set({
        user: session.user,
        accessToken: session.accessToken,
        refreshToken: session.refreshToken,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch {
      set({ error: "Invalid email or password.", isLoading: false, isAuthenticated: false });
    }
  },

  async logout() {
    const { accessToken, refreshToken } = get();
    await authService.logout(accessToken, refreshToken);
    tokenStorage.clear();
    set({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      error: null,
    });
  },

  async refreshSession() {
    const { refreshToken } = get();
    if (!refreshToken) {
      tokenStorage.clear();
      set({ user: null, accessToken: null, refreshToken: null, isAuthenticated: false });
      return;
    }
    try {
      const session = await authService.refresh(refreshToken);
      tokenStorage.write(session);
      set({
        user: session.user,
        accessToken: session.accessToken,
        refreshToken: session.refreshToken,
        isAuthenticated: true,
      });
    } catch {
      tokenStorage.clear();
      set({ user: null, accessToken: null, refreshToken: null, isAuthenticated: false });
    }
  },

  hasPermission(permission) {
    if (!permission) {
      return true;
    }
    return get().user?.permissions.includes(permission) ?? false;
  },
}));

function persistIfRequested(session: AuthSession, remember: boolean): void {
  if (remember) {
    tokenStorage.write(session);
  } else {
    tokenStorage.clear();
  }
}

