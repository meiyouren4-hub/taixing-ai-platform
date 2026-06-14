import Head from "next/head";
import { useEffect, useState } from "react";

export default function Characters() {
  const [chars, setChars] = useState<any[]>([]);
  const [search, setSearch] = useState("");

  const load = (q?: string) => {
    const url = q ? `/characters/search/${q}` : "/characters/";
    fetch(url).then((r) => r.json()).then(setChars).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    load(search);
  };

  return (
    <>
      <Head><title>Characters — Taixing AI</title></Head>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
        <h2 style={{ margin: 0 }}>Characters</h2>
        <form onSubmit={handleSearch} style={{ display: "flex", gap: "0.5rem" }}>
          <input
            value={search} onChange={(e) => setSearch(e.target.value)}
            placeholder="Search..."
            style={{ padding: "0.4rem 0.75rem", borderRadius: 6, border: "1px solid #ccc", fontSize: "0.9rem" }}
          />
          <button type="submit" style={{
            padding: "0.4rem 1rem", background: "#1a1a2e", color: "#fff",
            border: "none", borderRadius: 6, cursor: "pointer",
          }}>Search</button>
        </form>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {chars.map((c: any, i: number) => (
          <div key={i} style={{
            background: "#fff", borderRadius: 8, padding: "0.75rem 1rem",
            border: "1px solid #ddd", display: "flex", justifyContent: "space-between", alignItems: "center",
          }}>
            <div>
              <strong>{c.name}</strong>
              {c.faction && <span style={{ color: "#888", fontSize: "0.85rem", marginLeft: "0.5rem" }}>({c.faction})</span>}
            </div>
            <div style={{ fontSize: "0.8rem", color: "#888" }}>
              {c.importance && <span>Importance: {c.importance}</span>}
            </div>
          </div>
        ))}
        {chars.length === 0 && <p style={{ color: "#888" }}>No characters found.</p>}
      </div>
    </>
  );
}
