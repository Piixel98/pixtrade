import React from "react";

import { useSettingsStore } from "@/features/settings/settingsStore";
import type { ToastFn } from "@/features/settings/settingsTypes";

export function SessionSettings({ onToast }: { onToast: ToastFn }) {
  const sessions = useSettingsStore((state) => state.sessions);
  const revokeSession = useSettingsStore((state) => state.revokeSession);
  const revokeOtherSessions = useSettingsStore((state) => state.revokeOtherSessions);

  return (
    <section className="card space-y-5 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">Sessions</h2>
          <p className="text-sm text-secondary">Refresh-token backed browser sessions for this account.</p>
        </div>
        <button
          className="btn-secondary"
          onClick={async () => {
            const revoked = await revokeOtherSessions();
            onToast("success", `${revoked} other sessions revoked`);
          }}
          type="button"
        >
          Revoke all other sessions
        </button>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-secondary">
            <tr>
              {["Device", "IP", "Location", "Created", "Last seen", "Status", ""].map((heading) => (
                <th className="p-3 text-left" key={heading}>{heading}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sessions.map((session) => (
              <tr className="border-t border-border hover:bg-primary/5" key={session.id}>
                <td className="p-3">{session.device}</td>
                <td>{session.ip}</td>
                <td>{session.location}</td>
                <td>{new Date(session.createdAt).toLocaleString()}</td>
                <td>{new Date(session.lastSeenAt).toLocaleString()}</td>
                <td>{session.current ? <Badge>Current</Badge> : <span className="text-secondary">Active</span>}</td>
                <td>
                  <button
                    className="text-danger disabled:cursor-not-allowed disabled:text-secondary"
                    disabled={session.current}
                    onClick={async () => {
                      await revokeSession(session.id);
                      onToast("success", "Session revoked");
                    }}
                    type="button"
                  >
                    {session.current ? "Protected" : "Revoke"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function Badge({ children }: { children: React.ReactNode }) {
  return <span className="rounded-full border border-primary/30 bg-primary/10 px-2 py-1 text-xs text-primary">{children}</span>;
}
