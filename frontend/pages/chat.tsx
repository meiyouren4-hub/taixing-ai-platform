import Head from "next/head";
import { useState } from "react";

export default function ChatPage() {
  const [name, setName] = useState("");
  const [message, setMessage] = useState("");
  const [reply, setReply] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const send = async () => {
    if (!name.trim() || !message.trim()) return;
    setLoading(true);
    setError("");
    setReply("");

    try {
      const params = new URLSearchParams({ character_name: name, message });
      const res = await fetch("/chat/character", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: params,
      });
      const data = await res.json();
      if (data.error) {
        setError(data.error);
      } else {
        setReply(data.reply);
      }
    } catch (e: any) {
      setError(e.message);
    }
    setLoading(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
  };

  return (
    <>
      <Head><title>Chat — Taixing AI</title></Head>
      <h2 style={{ margin: 0 }}>Character Chat</h2>
      <p style={{ color: "#888", fontSize: "0.85rem", margin: "0.25rem 0 1rem" }}>
        Talk to characters from the Taixing universe.
      </p>

      <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", maxWidth: 600 }}>
        <input
          value={name} onChange={(e) => setName(e.target.value)}
          placeholder="Character name (e.g. Su Wu)"
          style={{ padding: "0.5rem 0.75rem", borderRadius: 6, border: "1px solid #ccc", fontSize: "0.9rem" }}
        />
        <textarea
          value={message} onChange={(e) => setMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Your message..."
          rows={3}
          style={{ padding: "0.5rem 0.75rem", borderRadius: 6, border: "1px solid #ccc", fontSize: "0.9rem", resize: "vertical" }}
        />
        <button onClick={send} disabled={loading} style={{
          padding: "0.5rem 1.25rem", background: loading ? "#888" : "#1a1a2e",
          color: "#fff", border: "none", borderRadius: 6, cursor: loading ? "default" : "pointer",
          fontSize: "0.9rem", alignSelf: "flex-start",
        }}>
          {loading ? "Thinking..." : "Send"}
        </button>

        {error && (
          <div style={{ background: "#fee", borderRadius: 8, padding: "0.75rem 1rem", border: "1px solid #fcc", color: "#c00" }}>
            {error}
          </div>
        )}

        {reply && (
          <div style={{ background: "#fff", borderRadius: 8, padding: "1rem", border: "1px solid #ddd" }}>
            <strong style={{ color: "#1a1a2e" }}>{name}</strong>
            <p style={{ margin: "0.5rem 0 0", lineHeight: 1.5, whiteSpace: "pre-wrap" }}>{reply}</p>
          </div>
        )}
      </div>
    </>
  );
}
