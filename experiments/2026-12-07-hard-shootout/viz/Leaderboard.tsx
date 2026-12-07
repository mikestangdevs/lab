type Arm = {
  arm: string; n: number; passed: number; rate: number; ci: [number, number];
  median_wall_s: number | null; median_tokens: number | null; cost_per_fix: number | null; cache_est_per_fix?: number | null; models?: string[];
};
type GB = { n: number; passed: number; ci: [number, number] } | null;

const C = { green: "#7fbf8e", blue: "#7fa7d9", salmon: "#e08f7f", sand: "#d4bc8a", purple: "#a993d6", grey: "#8e8e93" };
const META: Record<string, { name: string; model: string; color: string; effort: string }> = {
  "ds-opencode": { name: "OpenCode", model: "DeepSeek V4.1 Flash", color: C.blue, effort: "default" },
  "ds-claude": { name: "Claude Code", model: "DeepSeek V4.1 Flash", color: C.purple, effort: "default" },
  "ds-hermes": { name: "Hermes", model: "DeepSeek V4.1 Flash", color: C.green, effort: "high" },
  "ds-freehand": { name: "FreeHand", model: "DeepSeek V4.1 Flash", color: C.sand, effort: "high (default)" },
  "opus-claude": { name: "Claude Code", model: "Claude Opus 5.5", color: C.salmon, effort: "default" },
  grokbuild: { name: "Grok Build", model: "cloud agent", color: C.grey, effort: "default" },
};
const SANS = "Geist, Inter, ui-sans-serif, system-ui, sans-serif";
const MONO = "'Geist Mono', ui-monospace, SFMono-Regular, monospace";
const mmss = (s: number | null) => (s == null ? "–" : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`);
const ktok = (t: number | null) => (t == null ? "–" : t >= 1e6 ? `${(t / 1e6).toFixed(2)}M` : `${(t / 1e3).toFixed(1)}k`);
const usd = (x: number | null | undefined) => (x == null ? "–" : `$${x.toFixed(2)}`);

type Row = { id: string; rate: number | null; ci: [number, number] | null; n: number; passed: number | null; wall: number | null; tok: number | null; cost: number | null; cached: number | null; dagger?: boolean };

export function Leaderboard({ r, wide }: { r: Record<string, Arm | GB>; wide: boolean }) {
  const rows: Row[] = ["ds-opencode", "ds-claude", "ds-hermes", "ds-freehand", "opus-claude"].map((id) => {
    const a = r[id] as Arm;
    return { id, rate: a.rate, ci: a.ci, n: a.n, passed: a.passed, wall: a.median_wall_s, tok: a.median_tokens, cost: a.cost_per_fix,
             cached: id.startsWith("ds-") ? a.cache_est_per_fix ?? null : null };
  });
  rows.sort((a, b) => (b.rate ?? -1) - (a.rate ?? -1));
  const opusRate = (r["opus-claude"] as Arm).rate; const opusCost = (r["opus-claude"] as Arm).cost_per_fix;
  const gb = r.grokbuild as GB;
  rows.push({ id: "grokbuild", rate: gb ? gb.passed / gb.n : null, ci: gb ? gb.ci : null, n: gb ? gb.n : 10, passed: gb ? gb.passed : null,
              wall: null, tok: null, cost: null, cached: null, dagger: true });
  const W = wide ? 1280 : 1024, H = wide ? 720 : 1024;
  const cols = wide ? "34px 230px 112px 1fr 84px 90px 104px 104px" : "26px 196px 104px 1fr 68px 78px 92px 100px";
  const rowH = wide ? 62 : 88;
  return (
    <div id="frame" style={{ width: W, height: H, background: "#000", color: "#fff", fontFamily: SANS, fontFeatureSettings: "'tnum' 1",
                              padding: wide ? "34px 44px" : "48px 44px", display: "flex", flexDirection: "column", boxSizing: "border-box" }}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div style={{ width: 22, height: 22, borderRadius: 6, background: "#fff", color: "#000", fontSize: 13, fontWeight: 700, display: "grid", placeItems: "center" }}>L</div>
          <div style={{ fontSize: 16, fontWeight: 600, letterSpacing: "-0.01em" }}>lab</div>
        </div>
        <div style={{ fontFamily: MONO, fontSize: 13, color: "rgba(255,255,255,0.55)" }}>how close to Opus? · same model, 4 harnesses</div>
      </div>
      <div style={{ fontSize: wide ? 40 : 44, fontWeight: 600, letterSpacing: "-0.035em", marginTop: wide ? 22 : 64, lineHeight: 1 }}>Leaderboard</div>
      <div style={{ fontSize: wide ? 14 : 15, color: "rgba(255,255,255,0.5)", marginTop: 10 }}>Real bugs fixed, graded by maintainers' hidden tests. DeepSeek V4.1 Flash in 4 harnesses vs Opus 5.5.</div>
      <div style={{ marginTop: wide ? 20 : 36, border: "1px solid #262628", borderRadius: 16, overflow: "hidden", padding: wide ? "4px 22px" : "6px 22px" }}>
        <div className="grid items-center" style={{ gridTemplateColumns: cols, columnGap: 14, height: wide ? 40 : 50, fontSize: 12, color: "rgba(255,255,255,0.42)", borderBottom: "1px solid #1d1d1f" }}>
          <div>#</div><div>Contender</div><div className="text-right">Fix rate</div>
          <div className="relative h-full" style={{ marginLeft: 6, marginRight: 6 }}>
            {[0, 50, 100].map((t) => <span key={t} className="absolute top-1/2 -translate-y-1/2" style={{ left: `${t}%`, transform: `translate(${t === 0 ? "0" : t === 100 ? "-100%" : "-50%"}, -50%)`, fontFamily: MONO, fontSize: 11 }}>{t}%</span>)}
          </div>
          <div className="text-right">Median time</div><div className="text-right">Median tokens</div><div className="text-right">Effort</div><div className="text-right">$ / fix</div>
        </div>
        {rows.map((x, i) => { const m = META[x.id]; return (
          <div key={x.id} className="grid items-center" style={{ gridTemplateColumns: cols, columnGap: 14, height: x.id === "grokbuild" ? rowH * 0.8 : rowH,
               borderBottom: i < rows.length - 1 ? "1px solid #1d1d1f" : "none",
               ...(x.id === "opus-claude" ? { background: "rgba(224,143,127,0.06)", margin: "0 -22px", padding: "0 22px", boxShadow: "inset 2px 0 0 " + C.salmon } : {}) }}>
            <div style={{ fontFamily: MONO, fontSize: 13, color: "rgba(255,255,255,0.38)" }}>{i + 1}</div>
            <div className="min-w-0">
              <div style={{ fontSize: wide ? 16 : 17, fontWeight: 500 }}>{m.name}{x.dagger && <span style={{ color: "rgba(255,255,255,0.45)", marginLeft: 3 }}>†</span>}</div>
              <div style={{ fontSize: 12.5, color: "rgba(255,255,255,0.42)", marginTop: 3 }}>{m.model}</div>
            </div>
            <div className="text-right whitespace-nowrap">
              {x.rate == null ? <span style={{ fontSize: 14, color: "rgba(255,255,255,0.4)" }}>pending</span> :
                <><span style={{ fontSize: wide ? 17 : 19, fontWeight: 700 }}>{Math.round(100 * x.rate)}%</span>
                <span style={{ fontSize: 12, color: "rgba(255,255,255,0.4)", marginLeft: 6 }}>({x.passed}/{x.n})</span>
                {x.id !== "opus-claude" && <div style={{ fontFamily: MONO, fontSize: 11, color: "rgba(255,255,255,0.42)", marginTop: 3 }}>
                  {(() => { const d = Math.round(100 * (x.rate - opusRate)); return d === 0 ? "= Opus" : `${d > 0 ? "+" : "−"}${Math.abs(d)} pts vs Opus`; })()}</div>}
                {x.id === "opus-claude" && <div style={{ fontFamily: MONO, fontSize: 11, color: C.salmon, marginTop: 3, opacity: 0.85 }}>reference</div>}</>}
            </div>
            <div className="relative" style={{ height: 14, marginLeft: 6, marginRight: 6 }}>
              <div className="absolute left-0 right-0 top-1/2 -translate-y-1/2 rounded-full" style={{ height: 6, background: "#161618" }} />
              <div className="absolute" style={{ left: `${100 * opusRate}%`, top: -(rowH / 2 - 7), bottom: -(rowH / 2 - 7), borderLeft: `1px solid ${C.salmon}`, opacity: 0.28 }} />
              {x.rate != null && <div className="absolute left-0 top-1/2 -translate-y-1/2 rounded-full" style={{ height: 6, width: `${100 * x.rate}%`, background: m.color }} />}
              {x.ci && <div className="absolute top-1/2 -translate-y-1/2" style={{ left: `${100 * x.ci[0]}%`, width: `${100 * (x.ci[1] - x.ci[0])}%`, height: 10,
                        borderLeft: "1.5px solid rgba(255,255,255,0.55)", borderRight: "1.5px solid rgba(255,255,255,0.55)" }}>
                <div className="absolute left-0 right-0 top-1/2" style={{ borderTop: "1px solid rgba(255,255,255,0.45)" }} /></div>}
            </div>
            <div className="text-right" style={{ fontFamily: MONO, fontSize: 14 }}>{mmss(x.wall)}</div>
            <div className="text-right" style={{ fontFamily: MONO, fontSize: 14 }}>{ktok(x.tok)}</div>
            <div className="text-right" style={{ fontSize: 13, color: "rgba(255,255,255,0.6)" }}>{x.id === "grokbuild" ? "–" : m.effort}</div>
            <div className="text-right">
              <div style={{ fontFamily: MONO, fontSize: 14 }}>{usd(x.cost)}</div>
              {x.cost != null && x.id !== "opus-claude" && opusCost && <div className="whitespace-nowrap" style={{ fontFamily: MONO, fontSize: 10.5, color: "rgba(255,255,255,0.42)", marginTop: 2 }}>{(x.cost / opusCost).toFixed(1)}× Opus</div>}
              {x.cached != null && <div className="whitespace-nowrap" style={{ fontFamily: MONO, fontSize: 10.5, color: "rgba(255,255,255,0.38)", marginTop: 2 }}>≈{usd(x.cached)} cached*</div>}
            </div>
          </div>
        ); })}
      </div>
      <div style={{ marginTop: "auto", fontFamily: MONO, fontSize: wide ? 10.5 : 11.5, color: "rgba(255,255,255,0.42)", lineHeight: 1.7 }}>
        <div>10 real bugs from PRs merged Jul–Dec 2026 · hidden tests · 3 runs per task (Grok Build: 1) · github.com/mikestangdevs/lab</div>
        <div>† Grok Build{gb ? "" : " (pending)"}: 1 run per task as cloud agents with full repo history and web access (not leak-proof); same hidden tests. Whiskers: Wilson 95% CI.</div>
        <div>* $ / fix at list price. The DeepSeek gateway reports no cache hits, so every prompt token is billed as a miss; ≈ = estimate with DeepSeek's prefix cache.</div>
      </div>
    </div>
  );
}
