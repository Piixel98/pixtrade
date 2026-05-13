import type { TradingDefaultsSettings, UserProfile } from "@/features/settings/settingsTypes";

export function validateProfile(profile: UserProfile): Record<string, string> {
  const errors: Record<string, string> = {};
  if (!profile.displayName.trim()) {
    errors.displayName = "Display name is required.";
  }
  if (profile.avatarInitials.length > 4) {
    errors.avatarInitials = "Use four characters or fewer.";
  }
  if (!/^#[0-9a-fA-F]{6}$/.test(profile.avatarColor)) {
    errors.avatarColor = "Use a valid hex color.";
  }
  return errors;
}

export function validateTradingDefaults(
  values: TradingDefaultsSettings,
): Record<string, string> {
  const errors: Record<string, string> = {};
  if (values.defaultLotSize <= 0) {
    errors.defaultLotSize = "Lot size must be positive.";
  }
  if (values.defaultRiskPerTrade <= 0 || values.defaultRiskPerTrade > 10) {
    errors.defaultRiskPerTrade = "Risk must be between 0 and 10%.";
  }
  if (values.maxOpenPositionsWarning < 1) {
    errors.maxOpenPositionsWarning = "At least one position is required.";
  }
  return errors;
}

export function passwordStrength(password: string): {
  label: string;
  score: number;
  valid: boolean;
} {
  const checks = [
    password.length >= 12,
    /[a-z]/.test(password),
    /[A-Z]/.test(password),
    /\d/.test(password),
    /[^a-zA-Z0-9]/.test(password),
  ];
  const score = checks.filter(Boolean).length;
  return {
    label: score >= 5 ? "Strong" : score >= 3 ? "Medium" : "Weak",
    score,
    valid: score >= 5,
  };
}
