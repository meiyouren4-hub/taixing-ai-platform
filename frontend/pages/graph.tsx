import Head from "next/head";
import { useEffect, useRef, useState, useCallback } from "react";

/* ===================================================================
   Taixing Graph Explorer — 4 views: Character, Faction, Event, Timeline
   Supports: search, filter by type, click-to-expand, timeline exploration
   =================================================================== */

type ViewMode = "characters" | "factions" | "events" | "timeline";

interface NodeData {
  id: string; label: string; type: string; color: string; radius: number;
  x?: number; y?: number; vx?: number; vy?: number;
  extra?: any; is_center?: boolean;
}
interface EdgeData {
  source: string; target: string; type: string; color: string; context?: string;
}
interface NetworkData { nodes: NodeData[]; edges: EdgeData[]; total_nodes: number; total_edges: number; }
interface TimelineEntry { tick: number; events: any[]; }
interface TimelineData { timeline: TimelineEntry[]; untimed_events: any[]; }

/* ---- Color scheme ---- */
const TYPE_COLORS: Record<string, string> = {
  Character: "#3b82f6", Faction: "#a855f7", Event: "#22c55e",
  Location: "#f59e0b", Lore: "#ec4899", Timeline: "#64748b",
};
const EDGE_COLORS: Record<string, string> = {
  BELONGS_TO: "#a855f7", FIGHTS: "#ef4444", APPEARS_IN: "#22c55e",
  LOCATED_AT: "#f59e0b", MENTIONS: "#64748b",
};

/* ---- Force simulation ---- */
function simulate(nodes: NodeData[], edges: EdgeData[], steps = 120): NodeData[] {
  const sim = nodes.map((n) => ({ ...n, x: n.x ?? 400 + (Math.random() - 0.5) * 200, y: n.y ?? 250 + (Math.random() - 0.5) * 200, vx: 0, vy: 0 }));
  const W = 800, H = 500;
  for (let iter = 0; iter < steps; iter++) {
    // Repulsion
    for (let i = 0; i < sim.length; i++) {
      for (let j = i + 1; j < sim.length; j++) {
        const dx = sim[j].x! - sim[i].x!;
        const dy = sim[j].y! - sim[i].y!;
        const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 1);
        const force = 2000 / (dist * dist);
        sim[i].vx! -= (force * dx) / dist;
        sim[i].vy! -= (force * dy) / dist;
        sim[j].vx! += (force * dx) / dist;
        sim[j].vy! += (force * dy) / dist;
      }
    }
    // Attraction along edges
    for (const e of edges) {
      const s = sim.find((n2) => n2.id === e.source);
      const t = sim.find((n2) => n2.id === e.target);
      if (!s || !t) continue;
      const dx = t.x! - s.x!;
      const dy = t.y! - s.y!;
      const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 1);
      const force = dist / 50;
      s.vx! += (force * dx) / dist;
      s.vy! += (force * dy) / dist;
      t.vx! -= (force * dx) / dist;
      t.vy! -= (force * dy) / dist;
    }
    // Center gravity
    for (const n of sim) {
      n.vx! += (W / 2 - n.x!) * 0.005;
      n.vy! += (H / 2 - n.y!) * 0.005;
      n.x! += n.vx!;
      n.y! += n.vy!;
      n.vx! *= 0.85;
      n.vy! *= 0.85;
      n.x! = Math.max(10, Math.min(W - 10, n.x!));
      n.y! = Math.max(10, Math.min(H - 10, n.y!));
    }
  }
  return sim;
}

/* ---- Canvas renderer ---- */
function renderGraph(
  ctx: CanvasRenderingContext2D,
  nodes: NodeData[],
  edges: EdgeData[],
  selectedId: string | null,
  hoveredId: string | null,
) {
  const W = ctx.canvas.width, H = ctx.canvas.height;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = "#f8f9fa";
  ctx.fillRect(0, 0, W, H);

  // Edges
  for (const e of edges) {
    const s = nodes.find((n) => n.id === e.source);
    const t = nodes.find((n) => n.id === e.target);
    if (!s || !t || s.x === undefined || t.x === undefined) continue;
    const isHighlighted = selectedId && (e.source === selectedId || e.target === selectedId);
    ctx.strokeStyle = isHighlighted ? e.color : e.color + "66";
    ctx.lineWidth = isHighlighted ? 2.5 : 1;
    ctx.globalAlpha = isHighlighted ? 1 : 0.5;
    ctx.beginPath();
    ctx.moveTo(s.x, s.y);
    ctx.lineTo(t.x, t.y);
    ctx.stroke();
    ctx.globalAlpha = 1;
  }

  // Nodes
  for (const n of nodes) {
    if (n.x === undefined) continue;
    const isSelected = n.id === selectedId;
    const isHovered = n.id === hoveredId;
    const rad = isSelected ? n.radius + 4 : isHovered ? n.radius + 2 : n.radius;

    // Glow for selected
    if (isSelected) {
      ctx.beginPath();
      ctx.arc(n.x, n.y, rad + 6, 0, 2 * Math.PI);
      ctx.fillStyle = n.color + "33";
      ctx.fill();
    }

    ctx.beginPath();
    ctx.arc(n.x, n.y, rad, 0, 2 * Math.PI);
    ctx.fillStyle = n.color;
    ctx.fill();
    ctx.strokeStyle = isSelected ? "#1a1a2e" : "#fff";
    ctx.lineWidth = isSelected ? 3 : 1.5;
    ctx.stroke();

    // Label
    ctx.fillStyle = "#333";
    ctx.font = isHovered ? "bold 11px system-ui" : "10px system-ui";
    ctx.textAlign = "center";
    const label = n.label.length > 14 ? n.label.slice(0, 13) + "…" : n.label;
    ctx.fillText(label, n.x, n.y + rad + 13);
  }
}

/* ===================================================================
   Main Component
   =================================================================== */
export default function GraphExplorerPage() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [view, setView] = useState<ViewMode>("characters");
  const [network, setNetwork] = useState<NetworkData | null>(null);
  const [timelineData, setTimelineData] = useState<TimelineData | null>(null);
  const [simNodes, setSimNodes] = useState<NodeData[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const [expandedNode, setExpandedNode] = useState<any>(null);
  const [typeFilter, setTypeFilter] = useState("");

  /* ---- Data loading ---- */
  const loadNetwork = useCallback(async (v: ViewMode, q: string, filter: string) => {
    setLoading(true);
    setSelectedId(null);
    setExpandedNode(null);
    try {
      const typeParam = filter ? `&type_filter=${filter}` : "";
      const searchParam = q ? `&q=${encodeURIComponent(q)}` : "";
      // Map view modes to type filters for the API
      let apiFilter = "";
      if (v === "characters") apiFilter = "Character";
      else if (v === "factions") apiFilter = "Faction";
      else if (v === "events") apiFilter = "Event";

      const res = await fetch(`/graph/explorer/network?type_filter=${apiFilter}${searchParam}`);
      const data: NetworkData = await res.json();
      setNetwork(data);
      setSimNodes(simulate(data.nodes, data.edges));
    } catch (e) { console.error("Failed to load network", e); }
    setLoading(false);
  }, []);

  const loadTimeline = useCallback(async (q: string) => {
    setLoading(true);
    try {
      const qp = q ? `?q=${encodeURIComponent(q)}` : "";
      const res = await fetch(`/graph/explorer/timeline${qp}`);
      const data: TimelineData = await res.json();
      setTimelineData(data);
    } catch (e) { console.error("Failed to load timeline", e); }
    setLoading(false);
  }, []);

  useEffect(() => {
    if (view === "timeline") loadTimeline(search);
    else loadNetwork(view, search, typeFilter);
  }, [view]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (view === "timeline") loadTimeline(search);
    else loadNetwork(view, search, typeFilter);
  };

  const handleFilter = (type: string) => {
    setTypeFilter(type);
    if (view !== "timeline") loadNetwork(view, search, type);
  };

  /* ---- Click to expand ---- */
  const handleCanvasClick = async (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!network || !canvasRef.current) return;
    const rect = canvasRef.current.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    // Find closest node
    let closest: NodeData | null = null;
    let minDist = 30;
    for (const n of simNodes) {
      if (n.x === undefined) continue;
      const dx = mx - n.x, dy = my - n.y;
      const dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < minDist) { minDist = dist; closest = n; }
    }
    if (closest) {
      setSelectedId(closest.id === selectedId ? null : closest.id);
      // Expand
      try {
        const res = await fetch(`/graph/explorer/expand/${encodeURIComponent(closest.id)}`);
        const data = await res.json();
        setExpandedNode(data);
      } catch (e) { console.error("Expand failed", e); }
    } else {
      setSelectedId(null);
      setExpandedNode(null);
    }
  };

  const handleCanvasMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!canvasRef.current) return;
    const rect = canvasRef.current.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    let found: string | null = null;
    for (const n of simNodes) {
      if (n.x === undefined) continue;
      const dx = mx - n.x, dy = my - n.y;
      if (Math.sqrt(dx * dx + dy * dy) < n.radius + 8) { found = n.id; break; }
    }
    setHoveredId(found);
  };

  /* ---- Canvas render loop ---- */
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || network === null) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    renderGraph(ctx, simNodes, network.edges, selectedId, hoveredId);
  }, [simNodes, network, selectedId, hoveredId]);

  /* ---- Detail panel ---- */
  const selectedNode = network ? simNodes.find((n) => n.id === selectedId) : null;

  return (
    <>
      <Head><title>Graph Explorer — Taixing AI</title></Head>

      <div style={{ marginBottom: "1rem" }}>
        <h2 style={{ margin: "0 0 0.75rem" }}>Graph Explorer</h2>

        {/* View tabs */}
        <div style={{ display: "flex", gap: "0.5rem", marginBottom: "0.75rem" }}>
          {([
            ["characters", "Character Network"],
            ["factions", "Faction Network"],
            ["events", "Event Network"],
            ["timeline", "Timeline Explorer"],
          ] as [ViewMode, string][]).map(([v, label]) => (
            <button key={v} onClick={() => setView(v)} style={{
              padding: "0.4rem 1rem", border: "none", borderRadius: 6, cursor: "pointer",
              background: view === v ? "#1a1a2e" : "#e0e0e0",
              color: view === v ? "#fff" : "#333", fontWeight: view === v ? 600 : 400,
              fontSize: "0.85rem",
            }}>{label}</button>
          ))}
        </div>

        {/* Search bar + filter */}
        <form onSubmit={handleSearch} style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
          <input value={search} onChange={(e) => setSearch(e.target.value)}
            placeholder={view === "timeline" ? "Search timeline events..." : "Search nodes..."}
            style={{ padding: "0.4rem 0.75rem", borderRadius: 6, border: "1px solid #ccc", fontSize: "0.9rem", flex: 1, minWidth: 200 }}
          />
          <button type="submit" style={{
            padding: "0.4rem 1rem", background: "#1a1a2e", color: "#fff",
            border: "none", borderRadius: 6, cursor: "pointer", fontSize: "0.85rem",
          }}>Search</button>
          {view !== "timeline" && (
            <select value={typeFilter} onChange={(e) => handleFilter(e.target.value)}
              style={{ padding: "0.35rem 0.5rem", borderRadius: 6, border: "1px solid #ccc", fontSize: "0.85rem" }}>
              <option value="">All types</option>
              <option value="Character">Characters</option>
              <option value="Faction">Factions</option>
              <option value="Event">Events</option>
              <option value="Location">Locations</option>
              <option value="Lore">Lore</option>
            </select>
          )}
        </form>
      </div>

      {loading && <p style={{ color: "#888" }}>Loading...</p>}

      {!loading && view !== "timeline" && network && (
        <div style={{ display: "flex", gap: "1rem" }}>
          {/* Graph canvas */}
          <div style={{ flex: expandedNode ? "0 0 800px" : "1 1 auto" }}>
            <div style={{ border: "1px solid #ddd", borderRadius: 8, overflow: "hidden", display: "inline-block" }}>
              <canvas
                ref={canvasRef} width={800} height={500}
                style={{ cursor: "pointer", display: "block" }}
                onClick={handleCanvasClick}
                onMouseMove={handleCanvasMouseMove}
              />
            </div>
            <div style={{ marginTop: "0.5rem", fontSize: "0.8rem", color: "#888", display: "flex", gap: "1rem" }}>
              <span>{network.total_nodes} nodes</span>
              <span>{network.total_edges} edges</span>
              <span style={{ color: "#3b82f6" }}>● Character</span>
              <span style={{ color: "#a855f7" }}>● Faction</span>
              <span style={{ color: "#22c55e" }}>● Event</span>
              <span style={{ color: "#f59e0b" }}>● Location</span>
              <span style={{ color: "#ec4899" }}>● Lore</span>
              <span style={{ color: "#888", fontStyle: "italic" }}>Click a node to expand</span>
            </div>
          </div>

          {/* Detail panel */}
          {expandedNode && (
            <div style={{
              flex: "0 0 320px", background: "#fff", borderRadius: 8, border: "1px solid #ddd",
              padding: "1rem", maxHeight: 540, overflowY: "auto", fontSize: "0.85rem",
            }}>
              <h3 style={{ margin: "0 0 0.75rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <span style={{
                  display: "inline-block", width: 12, height: 12, borderRadius: "50%",
                  background: (TYPE_COLORS[expandedNode.center_type] || "#888"),
                }} />
                {expandedNode.center}
                <span style={{ fontSize: "0.75rem", color: "#888", fontWeight: 400 }}>
                  ({expandedNode.center_type})
                </span>
              </h3>

              {selectedNode?.extra && (
                <div style={{ marginBottom: "0.75rem" }}>
                  {selectedNode.extra.faction && <p style={{ margin: "0.25rem 0" }}>Faction: {selectedNode.extra.faction}</p>}
                  {selectedNode.extra.power_level != null && <p style={{ margin: "0.25rem 0" }}>Power: {selectedNode.extra.power_level}/100</p>}
                  {selectedNode.extra.morale != null && <p style={{ margin: "0.25rem 0" }}>Morale: {selectedNode.extra.morale}/100</p>}
                  {selectedNode.extra.chapter && <p style={{ margin: "0.25rem 0" }}>Chapter: {selectedNode.extra.chapter}</p>}
                  {selectedNode.extra.leader && <p style={{ margin: "0.25rem 0" }}>Leader: {selectedNode.extra.leader}</p>}
                </div>
              )}

              <h4 style={{ margin: "0.75rem 0 0.5rem", fontSize: "0.85rem" }}>Connected Nodes ({expandedNode.nodes.length})</h4>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                {expandedNode.nodes.filter((n: any) => n.id !== expandedNode.center).map((n: any) => (
                  <div key={n.id} style={{
                    display: "flex", alignItems: "center", gap: "0.4rem",
                    padding: "0.25rem 0.5rem", borderRadius: 4, background: "#f5f5f5",
                  }}>
                    <span style={{
                      width: 8, height: 8, borderRadius: "50%", display: "inline-block",
                      background: n.color || "#888", flexShrink: 0,
                    }} />
                    <span style={{ flex: 1 }}>{n.label}</span>
                    <span style={{ fontSize: "0.75rem", color: "#888" }}>{n.type}</span>
                  </div>
                ))}
              </div>

              <h4 style={{ margin: "0.75rem 0 0.5rem", fontSize: "0.85rem" }}>Relationships ({expandedNode.edges.length})</h4>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                {expandedNode.edges.map((e: any, i: number) => (
                  <div key={i} style={{
                    padding: "0.25rem 0.5rem", borderRadius: 4, background: "#f5f5f5", fontSize: "0.8rem",
                  }}>
                    <span style={{ color: EDGE_COLORS[e.type] || "#888", fontWeight: 600 }}>{e.type}</span>
                    <span> {e.source} → {e.target}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Timeline view */}
      {!loading && view === "timeline" && timelineData && (
        <div>
          <div style={{ display: "flex", gap: "0.75rem", marginBottom: "1rem", fontSize: "0.85rem", color: "#888" }}>
            <span>{timelineData.total_entries} timeline entries</span>
            <span>{timelineData.total_untimed} untimed events</span>
          </div>

          {/* Timeline entries */}
          {timelineData.timeline.length > 0 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              {timelineData.timeline.map((entry) => (
                <div key={entry.tick} style={{
                  background: "#fff", borderRadius: 8, border: "1px solid #ddd", padding: "0.75rem 1rem",
                }}>
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
                    <span style={{
                      background: "#1a1a2e", color: "#fff", borderRadius: "50%", width: 28, height: 28,
                      display: "flex", alignItems: "center", justifyContent: "center", fontSize: "0.8rem", fontWeight: 600,
                    }}>{entry.tick}</span>
                    <span style={{ fontWeight: 600, fontSize: "0.9rem" }}>Tick #{entry.tick}</span>
                    <span style={{ color: "#888", fontSize: "0.8rem" }}>{entry.events.length} event(s)</span>
                  </div>
                  {entry.events.map((ev: any, i: number) => (
                    <div key={i} style={{
                      marginLeft: "2rem", padding: "0.5rem 0.75rem", marginBottom: "0.25rem",
                      background: "#f0fdf4", borderRadius: 6, borderLeft: "3px solid #22c55e",
                    }}>
                      <div style={{ fontWeight: 600, fontSize: "0.85rem" }}>{ev.name}</div>
                      {ev.description && <div style={{ fontSize: "0.8rem", color: "#555" }}>{ev.description}</div>}
                      {ev.chapter && <div style={{ fontSize: "0.75rem", color: "#888" }}>Chapter {ev.chapter}</div>}
                      {ev.participants && ev.participants.length > 0 && (
                        <div style={{ fontSize: "0.75rem", color: "#3b82f6", marginTop: "0.25rem" }}>
                          Participants: {ev.participants.join(", ")}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: "#888" }}>No timeline entries. Run a world tick to generate events!</p>
          )}

          {/* Untimed events */}
          {timelineData.untimed_events.length > 0 && (
            <div style={{ marginTop: "1.5rem" }}>
              <h3 style={{ fontSize: "1rem", margin: "0 0 0.5rem" }}>Untimed Events</h3>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                {timelineData.untimed_events.map((ev: any, i: number) => (
                  <div key={i} style={{
                    background: "#fff", borderRadius: 6, border: "1px solid #ddd", padding: "0.4rem 0.75rem",
                    fontSize: "0.85rem",
                  }}>
                    <strong>{ev.name}</strong>
                    {ev.chapter && <span style={{ color: "#888", marginLeft: "0.5rem" }}>Ch.{ev.chapter}</span>}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {!loading && !network && view !== "timeline" && (
        <p style={{ color: "#888" }}>No data. Add characters and events first!</p>
      )}
    </>
  );
}
