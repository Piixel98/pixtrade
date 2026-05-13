export function ApiAccessSettings() {
  return (
    <section className="card space-y-4 p-5">
      <div>
        <h2 className="text-lg font-semibold">API Access</h2>
        <p className="text-sm text-secondary">
          Personal API tokens are disabled for the local backend profile. Use JWT login sessions
          and RBAC-protected routes for this environment.
        </p>
      </div>
      <div className="rounded-xl border border-border bg-surface p-4 text-sm text-secondary">
        Token creation is intentionally unavailable until a durable secret vault and token audit
        retention policy are configured.
      </div>
      <button className="btn-secondary cursor-not-allowed opacity-70" disabled type="button">
        API token creation unavailable
      </button>
    </section>
  );
}
