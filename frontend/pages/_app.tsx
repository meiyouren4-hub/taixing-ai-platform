import type { AppProps } from "next/app";
import Link from "next/link";
import { useRouter } from "next/router";
import { useState, useEffect } from "react";

const nav = [
  { href: "/", label: "Dashboard" },
  { href: "/characters", label: "Characters" },
  { href: "/graph", label: "Explorer" },
  { href: "/chat", label: "Chat" },
];

export default function App({ Component, pageProps }: AppProps) {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [shareUrl, setShareUrl] = useState("");
  const [showShare, setShowShare] = useState(false);
  const [shareLoading, setShareLoading] = useState(false);
  const [shareError, setShareError] = useState("");
  const [shareResult, setShareResult] = useState<any>(null);

  // Check if we're on onboarding or shared page - skip navbar checks
  const isOnboarding = router.pathname === "/onboarding";
  const isShared = router.pathname.startsWith("/shared/");
  const hideNav = isOnboarding || isShared;

  useEffect(() => {
    const stored = localStorage.getItem("taixing_username");
    if (stored) setUsername(stored);
  }, []);

  const handleLogin = () => {
    const u = prompt("Enter your username:");
    if (u && u.trim()) {
      setUsername(u.trim());
      localStorage.setItem("taixing_username", u.trim());
    }
  };

  // Share modal
  const openShare = async () => {
    if (!username) { alert("Please set your username first (click the user icon)."); return; }
    setShareLoading(true);
    setShareError("");
    setShareResult(null);
    try {
      const res = await fetch("/universe/share?username=" + encodeURIComponent(username), { method: "POST" });
      const data = await res.json();
      if (data.error) setShareError(data.error);
      else setShareResult(data);
    } catch (e: any) {
      setShareError("Failed to create share link: " + e.message);
    }
    setShareLoading(false);
    setShowShare(true);
  };

  return (
    <div style={{ fontFamily: "system-ui, sans-serif", minHeight: "100vh", background: "#f5f5f5" }}>
      {!hideNav && (
        <nav style={{
          background: "#1a1a2e", padding: "0.75rem 2rem",
          display: "flex", gap: "1.5rem", alignItems: "center",
        }}>
          <Link href="/" style={{ color: "#e94560", fontWeight: "bold", fontSize: "1.1rem", textDecoration: "none" }}>
            Taixing AI
          </Link>
          {nav.map((n) => (
            <Link
              key={n.href}
              href={n.href}
              style={{
                color: router.pathname === n.href ? "#e94560" : "#ccc",
                textDecoration: "none",
                fontSize: "0.9rem",
                fontWeight: router.pathname === n.href ? 600 : 400,
              }}
            >
              {n.label}
            </Link>
          ))}
          <div style={{ marginLeft: "auto", display: "flex", gap: "0.75rem", alignItems: "center" }}>
            <button onClick={openShare} style={{
              background: "transparent", border: "1px solid #555", color: "#ccc",
              padding: "0.3rem 0.75rem", borderRadius: 4, cursor: "pointer", fontSize: "0.8rem",
            }} title="Share your universe">
              馃敆 Share
            </button>
            <span
              onClick={handleLogin}
              style={{
                background: username ? "#e94560" : "#333", color: "#fff",
                borderRadius: "50%", width: 30, height: 30,
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: "0.8rem", fontWeight: 600, cursor: "pointer",
              }}
              title={username || "Click to set username"}
            >
              {username ? username[0].toUpperCase() : "?"}
            </span>
          </div>
        </nav>
      )}

      {isOnboarding && (
        <div style={{ position: "fixed", top: 12, left: 12, zIndex: 100 }}>
          <Link href="/" style={{ color: "#1a1a2e", fontSize: "0.85rem", textDecoration: "underline" }}>
            鈫?Skip to Dashboard
          </Link>
        </div>
      )}

      <main style={{ padding: hideNav ? "0" : "1.5rem 2rem" }}>
        <Component {...pageProps} username={username} />
      </main>

      {/* Share Modal */}
      {showShare && (
        <div style={{
          position: "fixed", top: 0, left: 0, width: "100vw", height: "100vh",
          background: "rgba(0,0,0,0.4)", display: "flex", alignItems: "center",
          justifyContent: "center", zIndex: 1000,
        }} onClick={() => setShowShare(false)}>
          <div style={{
            background: "#fff", borderRadius: 12, padding: "1.5rem 2rem",
            maxWidth: 400, width: "90%", boxShadow: "0 4px 24px rgba(0,0,0,0.15)",
          }} onClick={(e) => e.stopPropagation()}>
            <h3 style={{ margin: "0 0 0.5rem" }}>馃敆 Share Your Universe</h3>
            {shareLoading && <p style={{ color: "#888" }}>Generating link...</p>}
            {shareError && <p style={{ color: "#e94560", fontSize: "0.9rem" }}>{shareError}</p>}
            {shareResult && (
              <div>
                <p style={{ fontSize: "0.9rem", color: "#666", marginBottom: "0.75rem" }}>
                  Anyone with this link can view your universe:
                </p>
                <div style={{
                  background: "#f5f5f5", border: "1px solid #ddd", borderRadius: 6,
                  padding: "0.6rem 0.75rem", fontSize: "0.85rem", wordBreak: "break-all",
                  marginBottom: "0.25rem", fontFamily: "monospace",
                }}>
                  {window.location.origin + shareResult.url}
                </div>
                <button
                  onClick={() => {
                    navigator.clipboard.writeText(window.location.origin + shareResult.url);
                    alert("Link copied!");
                  }}
                  style={{
                    padding: "0.4rem 1rem", background: "#1a1a2e", color: "#fff",
                    border: "none", borderRadius: 4, cursor: "pointer", fontSize: "0.85rem",
                    marginTop: "0.5rem",
                  }}
                >
                  Copy Link
                </button>
              </div>
            )}
            <button onClick={() => setShowShare(false)} style={{
              display: "block", marginTop: "1rem", background: "transparent",
              border: "none", color: "#888", cursor: "pointer", fontSize: "0.85rem",
            }}>Close</button>
          </div>
        </div>
      )}
    </div>
  );
}

