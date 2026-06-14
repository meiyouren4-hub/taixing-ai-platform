import Head from "next/head";
import { useState, useEffect } from "react";

export default function PlansPage({ username }: any) {
  const [plans, setPlans] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [upgrading, setUpgrading] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    fetch("/plans").then(r => r.json()).then(d => { setPlans(d); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  const upgrade = async (target: string) => {
    if (!username) { alert("Please set your username from the top-right avatar first."); return; }
    setUpgrading(target);
    setMessage("");
    try {
      const res = await fetch("/plans/upgrade?username=" + encodeURIComponent(username) + "&target_plan=" + target, { method: "POST" });
      const data = await res.json();
      setMessage(data.message || (data.status === "upgraded" ? "Upgraded successfully!" : data.error || "Unknown error"));
    } catch (e: any) {
      setMessage("Error: " + e.message);
    }
    setUpgrading("");
  };

  if (loading) return <p style={{ textAlign: "center", color: "#888" }}>Loading plans...</p>;
  if (!plans) return <p style={{ textAlign: "center", color: "#888" }}>Failed to load plans.</p>;

  return (
    <>
      <Head><title>Plans - Taixing AI</title></Head>
      <div style={{ maxWidth: 800, margin: "0 auto" }}>
        <h2 style={{ textAlign: "center", marginBottom: "0.25rem" }}>Choose Your Plan</h2>
        <p style={{ textAlign: "center", color: "#666", marginBottom: "2rem" }}>
          Unlock more characters, chats, and features.
        </p>
        <div style={{ display: "flex", gap: "1.5rem", justifyContent: "center", flexWrap: "wrap" }}>
          {Object.entries(plans.plans || {}).map(([key, plan]: any) => (
            <div key={key} style={{
              background: "#fff", borderRadius: 12, padding: "1.5rem", width: 240,
              border: plan.recommended ? "2px solid #e94560" : "1px solid #ddd",
              position: "relative",
            }}>
              {plan.recommended && (
                <div style={{
                  position: "absolute", top: -10, left: "50%", transform: "translateX(-50%)",
                  background: "#e94560", color: "#fff", fontSize: "0.7rem", fontWeight: 600,
                  padding: "0.2rem 0.75rem", borderRadius: 10, textTransform: "uppercase",
                }}>Recommended</div>
              )}
              <h3 style={{ margin: "0 0 0.25rem", textTransform: "capitalize" }}>{plan.name}</h3>
              <div style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "1rem", color: "#1a1a2e" }}>{plan.price}</div>
              <ul style={{ padding: 0, listStyle: "none", margin: "0 0 1.5rem", fontSize: "0.85rem" }}>
                {plan.features.map((f: string, i: number) => (
                  <li key={i} style={{ padding: "0.3rem 0", borderBottom: "1px solid #f0f0f0" }}>✓ {f}</li>
                ))}
              </ul>
              <button
                onClick={() => upgrade(key)}
                disabled={upgrading === key}
                style={{
                  width: "100%", padding: "0.6rem", border: "none", borderRadius: 6,
                  background: key === "free" ? "#eee" : "#1a1a2e",
                  color: key === "free" ? "#666" : "#fff",
                  cursor: upgrading === key ? "not-allowed" : "pointer",
                  fontWeight: 600, fontSize: "0.9rem",
                }}
              >
                {upgrading === key ? "Processing..." : key === "free" ? "Current Plan" : "Upgrade"}
              </button>
            </div>
          ))}
        </div>
        {message && (
          <div style={{
            marginTop: "1.5rem", textAlign: "center", padding: "0.75rem",
            background: message.includes("success") ? "#e8f5e9" : "#fff3e0",
            borderRadius: 8, fontSize: "0.9rem",
          }}>
            {message}
          </div>
        )}
        <p style={{ textAlign: "center", color: "#888", fontSize: "0.85rem", marginTop: "2rem" }}>
          ⚠️ This is a demo. No actual payment is processed.
        </p>
      </div>
    </>
  );
}
