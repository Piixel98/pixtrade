import React from "react";
import { Navigate, useLocation } from "react-router-dom";

import type { Permission } from "@/features/auth/authTypes";
import { useAuthStore } from "@/features/auth/authStore";

export function ProtectedRoute({
  permission,
  children,
}: {
  permission?: Permission;
  children: React.ReactNode;
}) {
  const location = useLocation();
  const { isAuthenticated, hasPermission } = useAuthStore();

  if (!isAuthenticated) {
    return <Navigate replace state={{ from: location.pathname }} to="/login" />;
  }

  if (!hasPermission(permission)) {
    return <Unauthorized />;
  }

  return <>{children}</>;
}

function Unauthorized() {
  return (
    <div className="grid min-h-[60vh] place-items-center">
      <div className="card max-w-md text-center">
        <h1 className="text-xl font-semibold text-danger">Access denied</h1>
        <p className="mt-2 text-sm text-secondary">
          Your current role does not include the permission required for this workspace route.
        </p>
      </div>
    </div>
  );
}

