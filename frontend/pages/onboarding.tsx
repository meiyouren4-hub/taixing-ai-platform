import Head from "next/head";
import { useState, useEffect } from "react";

const STARTERS: Record<string, { title: string; description: string; emoji: string }> = {
  medieval_fantasy: { title: "Medieval Fantasy", description: "Kingdoms, magic, and ancient prophecies", emoji: "🏰" },
  sci_fi_empire: { title: "Sci-Fi Empire", description: "Interstellar politics, AI rebellions, and space warfare", emoji: "🚀" },
  wuxia_world: { title: "Wuxia World", description: "Martial arts, cultivation, and clan rivalries", emoji: "⚔️" },
};

export default function OnboardingPage() {
  const [step, setStep] = useState(1);
  const [username, setUsername] = useState("");
  const [universeTitle, setUniverseTitle] = useState("");
  const [selected, setSelected] = useState("medieval_fantasy");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");

  const setup = async () => {
    if (!username.trim()) { setError("Please enter a username"); return; }
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({
        username,
        universe_title: universeTitle || undefined as any,
        starter_world: selected,
      });
      const res = await fetch("/onboarding/setup?" + params.toString(), { method: "POST" });
      const data = await res.json();
      if (data.error) { setError(data.error); setLoading(false); return; }
      setResult(data);
      setStep(3);
    } catch (e: any) {
      setError("Failed to connect: " + e.message);
    }
    setLoading(false);
  };

  if (step === 1) {
    return (
      <>
        <Head><title>Welcome - Taixing AI</title></Head>
        <div style={{ maxWidth: 520, margin: "4rem auto", textAlign: "center" }}>
          <h1 style={{ fontSize: "2.5rem", margin: 0 }}>🌌</h1>
          <h2 style={{ margin: "1rem 0 0.5rem" }}>Welcome to Taixing AI</h2>
          <p style={{ color: "#666", marginBottom: "2rem" }}>
            Create your own AI-powered novel universe. Characters remember, worlds evolve, stories unfold.
          </p>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", maxWidth: 320, margin: "0 auto" }}>
            <input
              placeholder="Pick a username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              style={{ padding: "0.6rem 1rem", borderRadius: 6, border: "1px solid #ccc", fontSize: "1rem" }}
            />
            <input
              placeholder="Universe name (optional)"
              value={universeTitle}
              onChange={(e) => setUniverseTitle(e.target.value)}
              style={{ padding: "0.6rem 1rem", borderRadius: 6, border: "1px solid #ccc", fontSize: "1rem" }}
            />
            <button
              onClick={() => setStep(2)}
              disabled={!username.trim()}
              style={{
                padding: "0.7rem", background: username.trim() ? "#1a1a2e" : "#ccc", color: "#fff",
                border: "none", borderRadius: 6, cursor: username.trim() ? "pointer" : "not-allowed",
                fontSize: "1rem", fontWeight: 600,
              }}
            >
              Choose Your World →
            </button>
          </div>
        </div>
      </>
    );
  }

  if (step === 2) {
    return (
      <>
        <Head><title>Choose Your World - Taixing AI</title></Head>
        <div style={{ maxWidth: 640, margin: "2rem auto" }}>
          <h2 style={{ textAlign: "center", marginBottom: "0.25rem" }}>Choose Your Starter World</h2>
          <p style={{ textAlign: "center", color: "#666", marginBottom: "1.5rem" }}>
            Pick a pre-built world to begin your journey
          </p>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            {Object.entries(STARTERS).map(([key, w]) => (
              <div
                key={key}
                onClick={() => setSelected(key)}
                style={{
                  padding: "1rem 1.25rem", borderRadius: 10, cursor: "pointer",
                  border: selected === key ? "2px solid #1a1a2e" : "2px solid #e0e0e0",
                  background: selected === key ? "#f0f0ff" : "#fff",
                  display: "flex", alignItems: "center", gap: "1rem",
                }}
              >
                <span style={{ fontSize: "2rem" }}>{w.emoji}</span>
                <div>
                  <div style={{ fontWeight: 600, marginBottom: 2 }}>{w.title}</div>
                  <div style={{ fontSize: "0.85rem", color: "#666" }}>{w.description}</div>
                </div>
              </div>
            ))}
          </div>
          <div style={{ display: "flex", gap: "0.75rem", marginTop: "1.5rem", justifyContent: "center" }}>
            <button onClick={() => setStep(1)} style={{
              padding: "0.6rem 1.25rem", background: "#fff", color: "#333",
              border: "1px solid #ccc", borderRadius: 6, cursor: "pointer", fontSize: "0.9rem",
            }}>← Back</button>
            <button onClick={setup} disabled={loading} style={{
              padding: "0.6rem 1.5rem", background: loading ? "#ccc" : "#1a1a2e",
              color: "#fff", border: "none", borderRadius: 6, cursor: loading ? "not-allowed" : "pointer",
              fontSize: "0.9rem", fontWeight: 600,
            }}>{loading ? "Creating..." : "Create Universe →"}</button>
          </div>
          {error && <p style={{ color: "#e94560", textAlign: "center", marginTop: "1rem" }}>{error}</p>}
        </div>
      </>
    );
  }

  return (
    <>
      <Head><title>Universe Created! - Taixing AI</title></Head>
      <div style={{ maxWidth: 520, margin: "3rem auto", textAlign: "center" }}>
        <h1 style={{ fontSize: "3rem", margin: 0 }}>🎉</h1>
        <h2>Universe Created!</h2>
        <p style={{ color: "#666" }}>Welcome, <strong>{username}</strong>!</p>
        <div style={{
          background: "#f0f0ff", borderRadius: 10, padding: "1.25rem",
          border: "1px solid #d0d0ff", margin: "1.5rem 0",
        }}>
          <div style={{ fontWeight: 600, fontSize: "1.1rem", marginBottom: "0.5rem" }}>
            {result?.universe?.title || universeTitle || "My Universe"}
          </div>
          <div style={{ fontSize: "0.85rem", color: "#666", marginBottom: "0.75rem" }}>
            {result?.world_state?.characters} characters · {result?.world_state?.factions} factions · {result?.world_state?.events} events
          </div>
          <div style={{ display: "flex", gap: "0.5rem", justifyContent: "center", flexWrap: "wrap" }}>
            <a href="/" style={{
              padding: "0.5rem 1.25rem", background: "#1a1a2e", color: "#fff",
              borderRadius: 6, textDecoration: "none", fontSize: "0.9rem",
            }}>Go to Dashboard</a>
            <a href="/characters" style={{
              padding: "0.5rem 1.25rem", background: "#fff", color: "#1a1a2e",
              border: "1px solid #1a1a2e", borderRadius: 6, textDecoration: "none", fontSize: "0.9rem",
            }}>View Characters</a>
          </div>
        </div>
        <div style={{ fontSize: "0.85rem", color: "#888" }}>
          <strong>Next steps:</strong> Chat with your characters, run the world tick, and watch the story unfold!
        </div>
      </div>
    </>
  );
}
