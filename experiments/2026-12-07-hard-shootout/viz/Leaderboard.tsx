type Arm = {
  arm: string; n: number; passed: number; rate: number; ci: [number, number]; clean_n: number; clean_passed: number;
  median_wall_s: number | null; median_tokens: number | null; cost_per_fix: number | null; cache_est_per_fix?: number | null;
  grid: Record<string, number[]>;
};

const C = { green: "#7fbf8e", blue: "#7fa7d9", salmon: "#e08f7f", sand: "#d4bc8a", purple: "#a993d6" };
const META: Record<string, { name: string; model: string; color: string; rgb: string; effort: string }> = {
  "ds-opencode": { name: "OpenCode", model: "DeepSeek V4.1 Flash", color: C.blue, rgb: "127,167,217", effort: "default" },
  "ds-claude": { name: "Claude Code", model: "DeepSeek V4.1 Flash", color: C.purple, rgb: "169,147,214", effort: "default" },
  "ds-hermes": { name: "Hermes", model: "DeepSeek V4.1 Flash", color: C.green, rgb: "127,191,142", effort: "high" },
  "ds-freehand": { name: "FreeHand", model: "DeepSeek V4.1 Flash", color: C.sand, rgb: "212,188,138", effort: "high (default)" },
  "opus-claude": { name: "Claude Code", model: "Claude Opus 5.5", color: C.salmon, rgb: "224,143,127", effort: "default" },
};
const FLAGGED = new Set(["pytest-15053", "tinydb-658", "sqlglot-9170"]);
const CALLOUT = "tinydb-658";
const SANS = "Geist, Inter, ui-sans-serif, system-ui, sans-serif";
const MONO = "'Geist Mono', ui-monospace, SFMono-Regular, monospace";
const mmss = (s: number | null) => (s == null ? "–" : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`);
const ktok = (t: number | null) => (t == null ? "–" : t >= 1e6 ? `${(t / 1e6).toFixed(2)}M` : `${Math.round(t / 1e3)}k`);
const usd = (x: number | null | undefined) => (x == null ? "–" : `$${x.toFixed(2)}`);
const dim = (a: number) => `rgba(255,255,255,${a})`;

export function Leaderboard({ r, wide }: { r: Record<string, Arm | null>; wide: boolean }) {
  const ids = ["ds-opencode", "ds-claude", "ds-hermes", "ds-freehand", "opus-claude"];
  const arms = ids.map((id) => ({ id, a: r[id] as Arm }));
  arms.sort((x, y) => y.a.rate - x.a.rate || x.a.cost_per_fix! - y.a.cost_per_fix!);
  const opus = r["opus-claude"] as Arm;
  const tasks = Object.keys(opus.grid);
  const W = wide ? 1280 : 1024, H = wide ? 720 : 1024;
  // sizes
  const s = wide
    ? { pad: "28px 40px", title: 30, sub: 14, rowH: 50, name: 15, model: 11.5, rate: 16, mono: 13, small: 10.5, head: 11, cell: 25, cellFs: 12, lab: 10.5, gap: 12, foot: 10.5 }
    : { pad: "40px 40px", title: 38, sub: 15.5, rowH: 70, name: 18, model: 13, rate: 20, mono: 15, small: 11.5, head: 12.5, cell: 38, cellFs: 15, lab: 10.5, gap: 22, foot: 11.5 };
  const cols = wide ? "26px 200px 116px 1fr 74px 82px 92px 100px" : "22px 172px 112px 1fr 62px 72px 70px 96px";
  const NW = wide ? 150 : 110, CW = wide ? 64 : 52, G = 5;
  const hcols = `${NW}px repeat(${tasks.length}, 1fr) ${CW}px`;
  const colLeft = (i: number) => `calc(${NW + G}px + ${i} * ((100% - ${NW + CW + (tasks.length + 1) * G}px) / ${tasks.length} + ${G}px))`;
  const colW = `calc((100% - ${NW + CW + (tasks.length + 1) * G}px) / ${tasks.length})`;
  const panel = { border: "1px solid #262628", borderRadius: 16, overflow: "hidden" as const, flexShrink: 0 };
  return (
    <div id="frame" style={{ width: W, height: H, background: "#000", color: "#fff", fontFamily: SANS, fontFeatureSettings: "'tnum' 1",
                              padding: s.pad, display: "flex", flexDirection: "column", boxSizing: "border-box" }}>
      <div style={{ fontSize: s.title, fontWeight: 600, letterSpacing: "-0.03em", lineHeight: 1.08 }}>
        DeepSeek V4.1 Flash vs Opus 5.5 on 10 real bugs</div>
      <div style={{ fontSize: s.sub, color: dim(0.55), marginTop: wide ? 8 : 12 }}>
        4 coding harnesses, same model · 150 runs · graded by the maintainers' hidden tests</div>

      {/* table */}
      <div style={{ ...panel, marginTop: wide ? 16 : 28, padding: "2px 20px" }}>
        <div className="grid items-center" style={{ gridTemplateColumns: cols, columnGap: 12, height: wide ? 32 : 42, fontSize: s.head, color: dim(0.42), borderBottom: "1px solid #1d1d1f" }}>
          <div>#</div><div>Contender</div><div className="text-right">Fix rate</div>
          <div className="relative h-full" style={{ marginLeft: 6, marginRight: 6 }}>
            {[0, 50, 100].map((t) => <span key={t} className="absolute top-1/2" style={{ left: `${t}%`, transform: `translate(${t === 0 ? "0" : t === 100 ? "-100%" : "-50%"}, -50%)`, fontFamily: MONO, fontSize: s.small }}>{t}%</span>)}
          </div>
          <div className="text-right">Median time</div><div className="text-right">Median tokens</div><div className="text-right">Effort</div><div className="text-right">$ / fix</div>
        </div>
        {arms.map(({ id, a }, i) => { const m = META[id]; const isO = id === "opus-claude"; return (
          <div key={id} className="grid items-center" style={{ gridTemplateColumns: cols, columnGap: 12, height: s.rowH,
               borderBottom: i < arms.length - 1 ? "1px solid #1d1d1f" : "none",
               ...(isO ? { background: "rgba(224,143,127,0.07)", margin: "0 -20px", padding: "0 20px", boxShadow: "inset 2px 0 0 " + C.salmon } : {}) }}>
            <div style={{ fontFamily: MONO, fontSize: s.mono - 1, color: dim(0.38) }}>{i + 1}</div>
            <div className="min-w-0">
              <div style={{ fontSize: s.name, fontWeight: 500 }}>{m.name}</div>
              <div style={{ fontSize: s.model, color: isO ? C.salmon : dim(0.45), marginTop: 2 }}>{m.model}</div>
            </div>
            <div className="text-right whitespace-nowrap">
              <span style={{ fontSize: s.rate, fontWeight: 700 }}>{Math.round(100 * a.rate)}%</span>
              <span style={{ fontSize: s.small + 1, color: dim(0.42), marginLeft: 6 }}>({a.passed}/{a.n})</span>
              <div style={{ fontFamily: MONO, fontSize: s.small, color: isO ? C.salmon : dim(0.5), marginTop: 2 }}>
                {isO ? "reference" : (() => { const d = Math.round(100 * (a.rate - opus.rate)); return d === 0 ? "= Opus" : `${d > 0 ? "+" : "−"}${Math.abs(d)} pts vs Opus`; })()}</div>
            </div>
            <div className="relative" style={{ height: 14, marginLeft: 6, marginRight: 6 }}>
              <div className="absolute left-0 right-0 top-1/2 -translate-y-1/2 rounded-full" style={{ height: 6, background: "#161618" }} />
              <div className="absolute" style={{ left: `${100 * opus.rate}%`, top: -(s.rowH / 2 - 7), bottom: -(s.rowH / 2 - 7), borderLeft: `1px solid ${C.salmon}`, opacity: 0.3 }} />
              <div className="absolute left-0 top-1/2 -translate-y-1/2 rounded-full" style={{ height: 6, width: `${100 * a.rate}%`, background: m.color }} />
              <div className="absolute top-1/2 -translate-y-1/2" style={{ left: `${100 * a.ci[0]}%`, width: `${100 * (a.ci[1] - a.ci[0])}%`, height: 10,
                        borderLeft: "1.5px solid rgba(255,255,255,0.55)", borderRight: "1.5px solid rgba(255,255,255,0.55)" }}>
                <div className="absolute left-0 right-0 top-1/2" style={{ borderTop: "1px solid rgba(255,255,255,0.45)" }} /></div>
            </div>
            <div className="text-right" style={{ fontFamily: MONO, fontSize: s.mono }}>{mmss(a.median_wall_s)}</div>
            <div className="text-right" style={{ fontFamily: MONO, fontSize: s.mono }}>{ktok(a.median_tokens)}</div>
            <div className="text-right" style={{ fontSize: s.mono - 1.5, color: dim(0.6) }}>{m.effort}</div>
            <div className="text-right whitespace-nowrap">
              <div style={{ fontFamily: MONO, fontSize: s.mono }}>{usd(a.cost_per_fix)}</div>
              {!isO && a.cache_est_per_fix != null && <div style={{ fontFamily: MONO, fontSize: s.small, color: dim(0.4), marginTop: 2 }}>≈{usd(a.cache_est_per_fix)} cached</div>}
            </div>
          </div>
        ); })}
      </div>

      {/* heatmap */}
      <div style={{ ...panel, marginTop: s.gap, padding: wide ? "10px 20px 10px" : "16px 20px 14px" }}>
        <div className="flex items-baseline justify-between" style={{ marginBottom: wide ? 6 : 10 }}>
          <div style={{ fontSize: wide ? 13 : 14.5, fontWeight: 600 }}>Bugs fixed per task <span style={{ fontWeight: 400, color: dim(0.45) }}>· passes out of 3 runs</span></div>
          <div style={{ fontFamily: MONO, fontSize: s.small, color: dim(0.45) }}>⚑ hidden tests check more than the issue asks · left out of CLEAN-7</div>
        </div>
        <div className="grid" style={{ gridTemplateColumns: hcols, columnGap: G, rowGap: wide ? 3 : 5, position: "relative" }}>
          <div />
          {tasks.map((t) => { const [repo, num] = t.split(/-(?=\d+$)/); return (
            <div key={t} className="text-center" style={{ fontFamily: MONO, fontSize: s.lab, lineHeight: 1.25, color: t === CALLOUT ? C.salmon : dim(0.55) }}>
              <div className="whitespace-nowrap">{repo}</div><div>{FLAGGED.has(t) ? "⚑ " : ""}#{num}</div></div>); })}
          <div className="text-center" style={{ fontFamily: MONO, fontSize: s.lab, lineHeight: 1.25, color: dim(0.55) }}><div>CLEAN-7</div><div>of 21</div></div>
          {arms.map(({ id, a }) => { const m = META[id]; return [
            <div key={id + "n"} className={wide ? "flex items-center whitespace-nowrap" : "flex flex-col justify-center whitespace-nowrap"} style={{ fontSize: wide ? 12.5 : 14, color: dim(0.85), height: s.cell, lineHeight: 1.15 }}>
              <span>{m.name}</span><span style={{ color: id === "opus-claude" ? C.salmon : dim(0.42), marginLeft: wide ? 6 : 0, fontSize: wide ? 11 : 11.5 }}>{id === "opus-claude" ? "Opus 5.5" : "DeepSeek"}</span></div>,
            ...tasks.map((t) => { const p = a.grid[t].reduce((x, y) => x + y, 0); return (
              <div key={id + t} className="grid place-items-center" style={{ height: s.cell, borderRadius: 5, fontFamily: MONO, fontSize: s.cellFs, fontWeight: p ? 600 : 400,
                   background: p === 0 ? "#111113" : `rgba(${m.rgb},${[0, 0.28, 0.55, 0.85][p]})`, color: p === 0 ? dim(0.28) : p === 3 ? "#0b0b0c" : "#fff" }}>{p}</div>); }),
            <div key={id + "c"} className="grid place-items-center" style={{ height: s.cell, fontFamily: MONO, fontSize: s.cellFs, fontWeight: 600, color: id === "opus-claude" ? C.salmon : "#fff" }}>{a.clean_passed}</div>,
          ]; })}
          {/* callout outline over the tinydb column */}
          {(() => { const ci = tasks.indexOf(CALLOUT); return (
            <div style={{ position: "absolute", top: -4, bottom: -4, left: `calc(${colLeft(ci)} - 3px)`, width: `calc(${colW} + 6px)`, border: `1.5px solid rgba(224,143,127,0.75)`, borderRadius: 8, pointerEvents: "none" }} />); })()}
        </div>
        <div className="grid" style={{ gridTemplateColumns: hcols, columnGap: 5, marginTop: wide ? 7 : 10 }}>
          <div />
          {(() => { const ci = tasks.indexOf(CALLOUT); return (
            <div className="whitespace-nowrap text-right" style={{ gridColumn: `2 / ${ci + 3}`, fontFamily: MONO, fontSize: s.small + 0.5, color: C.salmon }}>
              ↑ Opus's entire lead = this one bug: Opus 3/3, every DeepSeek harness 0–1/3</div>); })()}
        </div>
      </div>

      <div style={{ marginTop: "auto", fontFamily: MONO, fontSize: s.foot, color: dim(0.42), lineHeight: 1.65 }}>
        <div>Python PRs merged Jul–Dec 2026 · hidden tests · 3 runs/task · no web · git history cut at parent · Wilson 95% CI</div>
        <div>$ / fix at list price, no cache hits reported; ≈cached = prefix-cache estimate · github.com/mikestangdevs/lab</div>
      </div>
    </div>
  );
}
