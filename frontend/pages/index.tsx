import Head from "next/head";
import { useEffect, useState } from "react";

export default function Dashboard({ username }: any) {
  const [health, setHealth] = useState("...");
  const [state, setState] = useState<any>(null);
  const [tickResult, setTickResult] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [usage, setUsage] = useState<any>(null);
  const [activity, setActivity] = useState<any[]>([]);
  const [tab, setTab] = useState("overview");

  useEffect(() => {
    fetch("/health").then((r) => r.json()).then((d) => setHealth(d.status)).catch(() => setHealth("unreachable"));
    fetch("/world/state").then((r) => r.json()).then(setState).catch(() => {});
    fetch("/analytics/overview").then((r) => r.json()).then(setAnalytics).catch(() => {});
  }, []);

  useEffect(() => {
    if (username) {
      fetch("/usage/status?username=" + encodeURIComponent(username))
        .then((r) => r.json()).then(setUsage).catch(() => {});
      fetch("/analytics/activity")
        .then((r) => r.json()).then(setActivity).catch(() => {});
    }
  }, [username]);

  const runTick = async () => {
    // Check usage
    if (username) {
      const check = await fetch("/usage/check?username=" + encodeURIComponent(username) + "&action=world_tick");
      const checkData = await check.json();
      if (!checkData.allowed) { alert(checkData.reason || "Daily tick limit reached."); return; }
    }
    const res = await fetch("/world/tick", { method: "POST" });
    const data = await res.json();
    setTickResult(data);
    fetch("/world/state").then((r) => r.json()).then(setState).catch(() => {});
    // Log engagement
    if (username) {
      fetch("/engagement/action?username=" + encodeURIComponent(username) + "&action=world_tick", { method: "POST" });
    }
  };

  const card = (title: string, value: string | number) => (
    <div style={{ background: "#fff", borderRadius: 8, padding: "1rem 1.25rem", border: "1px solid #ddd", flex: 1, minWidth: 120 }}>
      <div style={{ fontSize: "0.75rem", color: "#888", textTransform: "uppercase", marginBottom: 4 }}>{title}</div>
      <div style={{ fontSize: "1.75rem", fontWeight: 700 }}>{value}</div>
    </div>
  );

  // Upgrade banner
  const showUpgradeBanner = usage && usage.plan === "free" && usage.daily_usage;
  const nearLimit = showUpgradeBanner && (
    (usage.daily_usage.chats.limit !== -1 && usage.daily_usage.chats.used / usage.daily_usage.chats.limit > 0.7) ||
    (usage.daily_usage.ticks.limit !== -1 && usage.daily_usage.ticks.used / usage.daily_usage.ticks.limit > 0.7)
  );

  return (
    <>
      <Head><title>Dashboard - Taixing AI</title></Head>

      {nearLimit && (
        <div style={{
          background: "linear-gradient(135deg, #1a1a2e, #e94560)", color: "#fff",
          borderRadius: 10, padding: "0.75rem 1.25rem", marginBottom: "1rem",
          display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem",
        }}>
          <span style={{ fontSize: "0.9rem" }}>⚡ You're approaching your daily usage limit.</span>
          <a href="/plans" style={{
            padding: "0.4rem 1rem", background: "#fff", color: "#1a1a2e",
            borderRadius: 5, textDecoration: "none", fontWeight: 600, fontSize: "0.85rem", whiteSpace: "nowrap",
          }}>Upgrade to Pro</a>
        </div>
      )}

      {/* Tab Navigation */}
      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem", borderBottom: "1px solid #ddd", paddingBottom: "0.5rem" }}>
        {[
          { key: "overview", label: "Overview" },
          { key: "analytics", label: "Analytics" },
          { key: "activity", label: "Activity" },
          { key: "usage", label: "Usage & Plan" },
        ].map((t) => (
          <button key={t.key} onClick={() => setTab(t.key)} style={{
            padding: "0.4rem 1rem", border: "none", borderRadius: 5,
            background: tab === t.key ? "#1a1a2e" : "transparent",
            color: tab === t.key ? "#fff" : "#666",
            cursor: "pointer", fontSize: "0.85rem", fontWeight: tab === t.key ? 600 : 400,
          }}>{t.label}</button>
        ))}
      </div>

      {tab === "overview" && (
        <>
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", marginBottom: "1.5rem" }}>
            {card("Characters", state?.characters ?? "-")}
            {card("Events", state?.events ?? "-")}
            {card("Factions", state?.factions ?? "-")}
            {card("Version", state?.version ?? "-")}
          </div>

          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", marginBottom: "1.5rem" }}>
            <button onClick={runTick} style={{
              padding: "0.5rem 1.25rem", background: "#1a1a2e", color: "#fff", border: "none",
              borderRadius: 6, cursor: "pointer", fontSize: "0.9rem",
            }}>
              ▶ Run World Tick
            </button>
            <a href="/onboarding" style={{
              padding: "0.5rem 1.25rem", background: "#fff", color: "#1a1a2e",
              border: "1px solid #1a1a2e", borderRadius: 6, textDecoration: "none", fontSize: "0.9rem",
            }}>
              + New Universe
            </a>
          </div>

          {tickResult && (
            <div style={{ background: "#fff", borderRadius: 8, padding: "1rem", border: "1px solid #ddd", marginBottom: "1rem" }}>
              <h3 style={{ margin: "0 0 0.5rem" }}>Tick #{tickResult.tick} Result</h3>
              <div style={{ fontSize: "0.9rem", color: "#555", marginBottom: "0.5rem" }}>
                {tickResult.events_generated?.length > 0 ? (
                  <ul style={{ margin: 0, paddingLeft: "1.25rem" }}>
                    {tickResult.events_generated.map((e: string, i: number) => <li key={i}>{e}</li>)}
                  </ul>
                ) : <span>No new events</span>}
              </div>
              <p style={{ margin: 0, color: "#888", fontSize: "0.85rem" }}>
                {tickResult.characters_updated} characters updated
              </p>
            </div>
          )}

          <p style={{ color: "#888", fontSize: "0.85rem" }}>
            Backend: <strong>{health}</strong>
          </p>
        </>
      )}

      {tab === "analytics" && (
        <div>
          {analytics ? (
            <>
              <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", marginBottom: "1.5rem" }}>
                {card("Total Users", analytics.total_users ?? 0)}
                {card("Active Today", analytics.active_today ?? 0)}
                {card("Active This Week", analytics.active_this_week ?? 0)}
                {card("Actions Today", analytics.actions_today ?? 0)}
              </div>
              {analytics.action_breakdown && Object.keys(analytics.action_breakdown).length > 0 && (
                <div style={{ background: "#fff", borderRadius: 8, padding: "1rem", border: "1px solid #ddd" }}>
                  <h3 style={{ margin: "0 0 0.5rem" }}>Action Breakdown (7 days)</h3>
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
                    {Object.entries(analytics.action_breakdown).map(([action, count]: any) => (
                      <div key={action} style={{ display: "flex", justifyContent: "space-between", fontSize: "0.9rem" }}>
                        <span>{action}</span>
                        <span style={{ fontWeight: 600 }}>{count}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {analytics.top_users?.length > 0 && (
                <div style={{ background: "#fff", borderRadius: 8, padding: "1rem", border: "1px solid #ddd", marginTop: "1rem" }}>
                  <h3 style={{ margin: "0 0 0.5rem" }}>Most Active Users</h3>
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
                    {analytics.top_users.map((u: any, i: number) => (
                      <div key={i} style={{ display: "flex", justifyContent: "space-between", fontSize: "0.9rem" }}>
                        <span>{i + 1}. {u.username}</span>
                        <span style={{ fontWeight: 600 }}>{u.actions} actions</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <p style={{ color: "#888" }}>No analytics data yet.</p>
          )}
        </div>
      )}

      {tab === "activity" && (
        <div>
          {activity.length > 0 ? (
            <div style={{ background: "#fff", borderRadius: 8, border: "1px solid #ddd" }}>
              {activity.map((ev: any, i: number) => (
                <div key={ev.id} style={{
                  padding: "0.6rem 1rem", borderBottom: i < activity.length - 1 ? "1px solid #eee" : "none",
                  fontSize: "0.85rem", display: "flex", justifyContent: "space-between",
                }}>
                  <span>{ev.action}</span>
                  <span style={{ color: "#888" }}>{new Date(ev.created_at).toLocaleTimeString()}</span>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: "#888" }}>No recent activity. Run a world tick or chat with a character!</p>
          )}
        </div>
      )}

      {tab === "usage" && (
        <div>
          {usage ? (
            <>
              <div style={{ display: "flex", gap: "0.75rem", alignItems: "center", marginBottom: "1rem" }}>
                <h3 style={{ margin: 0 }}>Plan: <span style={{
                  background: usage.plan === "pro" ? "#e94560" : usage.plan === "enterprise" ? "#1a1a2e" : "#888",
                  color: "#fff", padding: "0.15rem 0.5rem", borderRadius: 4, fontSize: "0.85rem",
                }}>{usage.plan?.toUpperCase() || "FREE"}</span></h3>
                {usage.plan === "free" && (
                  <a href="/plans" style={{
                    padding: "0.35rem 0.75rem", background: "#e94560", color: "#fff",
                    textDecoration: "none", borderRadius: 4, fontSize: "0.8rem", fontWeight: 600,
                  }}>Upgrade</a>
                )}
              </div>
              {usage.daily_usage && (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                  {Object.entries(usage.daily_usage).map(([key, val]: any) => {
                    const pct = val.limit === -1 ? 0 : Math.round((val.used / val.limit) * 100);
                    return (
                      <div key={key}>
                        <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", marginBottom: 3 }}>
                          <span style={{ textTransform: "capitalize" }}>{key}</span>
                          <span>{val.used}{val.limit !== -1 ? " / " + val.limit : " (unlimited)"}</span>
                        </div>
                        {val.limit !== -1 && (
                          <div style={{ height: 6, background: "#eee", borderRadius: 3, overflow: "hidden" }}>
                            <div style={{
                              height: "100%", width: Math.min(pct, 100) + "%",
                              background: pct > 80 ? "#e94560" : pct > 50 ? "#f0a030" : "#1a1a2e",
                              borderRadius: 3, transition: "width 0.3s",
                            }} />
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
              {usage.world_size && (
                <div style={{ marginTop: "1.5rem" }}>
                  <h4 style={{ margin: "0 0 0.5rem" }}>World Size</h4>
                  <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                    {Object.entries(usage.world_size).map(([key, val]: any) => {
                      if (key === "character_limit") return null;
                      return (
                        <div key={key} style={{
                          background: "#fff", borderRadius: 8, padding: "0.5rem 0.75rem",
                          border: "1px solid #ddd", fontSize: "0.85rem",
                        }}>
                          <span style={{ color: "#888", textTransform: "capitalize" }}>{key}: </span>
                          <strong>{val}</strong>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </>
          ) : (
            <p style={{ color: "#888" }}>
              {username ? "Loading usage data..." : "Set your username from the top-right avatar to see usage stats."}
            </p>
          )}
        </div>
      )}
    </>
  );
}
