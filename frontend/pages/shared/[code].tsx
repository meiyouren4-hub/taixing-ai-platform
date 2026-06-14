import Head from "next/head";
import { useRouter } from "next/router";
import { useEffect, useState } from "react";

export default function SharedUniversePage() {
  const router = useRouter();
  const { code } = router.query;
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!code) return;
    setLoading(true);
    fetch("/universe/shared/" + code)
      .then((r) => r.json())
      .then((d) => {
        if (d.error) setError(d.error);
        else setData(d);
      })
      .catch(() => setError("Failed to load shared universe"))
      .finally(() => setLoading(false));
  }, [code]);

  return (
    <>
      <Head><title>Shared Universe - Taixing AI</title></Head>
      <div style={{ maxWidth: 600, margin: "2rem auto" }}>
        {loading && <p style={{ textAlign: "center", color: "#888" }}>Loading shared universe...</p>}
        {error && (
          <div style={{ textAlign: "center", padding: "3rem 1rem" }}>
            <h2 style={{ fontSize: "3rem", margin: 0 }}>🔗</h2>
            <h3 style={{ margin: "0.5rem 0" }}>Link Not Found</h3>
            <p style={{ color: "#888" }}>{error}</p>
            <a href="/" style={{ color: "#1a1a2e", textDecoration: "underline" }}>Go Home</a>
          </div>
        )}
        {data && (
          <div>
            <div style={{ textAlign: "center", marginBottom: "1.5rem" }}>
              <h2 style={{ fontSize: "2rem", margin: 0 }}>🌍</h2>
              <h2 style={{ margin: "0.5rem 0 0.25rem" }}>{data.universe?.title || "Shared Universe"}</h2>
              <p style={{ color: "#666", fontSize: "0.9rem" }}>{data.universe?.description}</p>
            </div>
            <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", justifyContent: "center", marginBottom: "1.5rem" }}>
              {[
                ["Characters", data.world_state?.characters ?? 0],
                ["Factions", data.world_state?.factions ?? 0],
                ["Events", data.world_state?.events ?? 0],
                ["Relations", data.world_state?.relationships ?? 0],
              ].map(([label, val]) => (
                <div key={label as string} style={{
                  background: "#fff", borderRadius: 8, padding: "0.75rem 1.25rem",
                  border: "1px solid #ddd", textAlign: "center", minWidth: 100,
                }}>
                  <div style={{ fontSize: "0.75rem", color: "#888", textTransform: "uppercase" }}>{label}</div>
                  <div style={{ fontSize: "1.5rem", fontWeight: 700 }}>{val}</div>
                </div>
              ))}
            </div>
            <p style={{ textAlign: "center", fontSize: "0.85rem", color: "#888" }}>
              {data.views} view{data.views !== 1 ? "s" : ""} · Version {data.world_state?.version}
            </p>
            <div style={{ textAlign: "center" }}>
              <a href="/onboarding" style={{
                display: "inline-block", padding: "0.6rem 1.5rem", background: "#1a1a2e",
                color: "#fff", borderRadius: 6, textDecoration: "none", fontSize: "0.9rem", fontWeight: 600,
              }}>Create Your Own Universe</a>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
