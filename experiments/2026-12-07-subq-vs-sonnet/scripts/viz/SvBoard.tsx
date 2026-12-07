type Arm = {
  n: number; passes: number; ci: [number, number]; clean_passes: number; clean_n: number;
  median_wall_s: number | null; median_first_edit_s: number | null; median_out_tokens: number | null; median_input_total: number | null;
  total_cost_usd: number; cost_per_fix: number | null; agg_out_tok_per_model_s: number | null;
};
type R = {
  summary: Record<string, Arm>; grid: Record<string, Record<string, string>>; flags: Record<string, string | null>;
  card: { title: string; sub: string; callout: string; calloutTask?: string | null; foot1: string; foot2: string; speedNote: Record<string, string> };
};
const META: Record<string, { name: string; model: string; color: string; rgb: string }> = {
  subq: { name: "OpenCode", model: "SubQ Savant 1.4 · free", color: "#7fa7d9", rgb: "127,167,217" },
  sonnet: { name: "Claude Code", model: "Sonnet 5.5 · paid plan", color: "#e08f7f", rgb: "224,143,127" },
};
const SANS = "Geist, Inter, ui-sans-serif, system-ui, sans-serif";
const MONO = "'Geist Mono', ui-monospace, SFMono-Regular, monospace";
const mmss = (s: number | null) => (s == null ? "–" : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`);
const ktok = (t: number | null) => (t == null ? "–" : t >= 1e6 ? `${(t / 1e6).toFixed(2)}M` : `${Math.round(t / 1e3)}k`);
const usd = (x: number | null | undefined) => (x == null ? "–" : `$${x.toFixed(2)}`);
const dim = (a: number) => `rgba(255,255,255,${a})`;
const LABEL: Record<string, [string, string]> = {
  "django-37436": ["django", "#37436"], "django-37474": ["django", "#37474"], "django-37438": ["django", "#37438"],
  "sympy-31087": ["sympy", "#31087"], "sympy-31500": ["sympy", "#31500"], "sympy-31248": ["sympy", "#31248"], "sympy-31181": ["sympy", "#31181"],
  "pandas-72030": ["pandas", "#72030"], "pandas-72220": ["pandas", "#72220"], "pylint-11527": ["pylint", "#11527"],
};

export function SvBoard({ r, wide }: { r: R; wide: boolean }) {
  const ids = ["subq", "sonnet"].sort((x, y) => r.summary[y].passes - r.summary[x].passes || (r.summary[x].median_wall_s ?? 0) - (r.summary[y].median_wall_s ?? 0));
  const tasks = Object.keys(r.grid);
  const W = wide ? 1280 : 1024, H = wide ? 720 : 1024;
  const s = wide
    ? { pad: "30px 42px", title: 31, sub: 14.5, rowH: 64, name: 16, model: 12, rate: 18, mono: 14.5, small: 11, head: 11.5, cell: 30, cellFs: 13, lab: 10.5, gap: 14, foot: 10.5 }
    : { pad: "44px 42px", title: 36, sub: 16, rowH: 86, name: 19, model: 13.5, rate: 22, mono: 17, small: 12, head: 12.5, cell: 46, cellFs: 16, lab: 11, gap: 22, foot: 11.5 };
  const cols = wide ? "26px 196px 118px 1fr 92px 112px 90px 84px" : "22px 170px 108px 1fr 78px 100px 76px 70px";
  const NW = wide ? 150 : 118, CW = wide ? 64 : 56, G = 6;
  const hcols = `${NW}px repeat(${tasks.length}, 1fr) ${CW}px`;
  const panel = { border: "1px solid #262628", borderRadius: 16, overflow: "hidden" as const, flexShrink: 0 };
  const callTask = r.card.calloutTask ?? null;
  return (
    <div id="frame" style={{ width: W, height: H, background: "#000", color: "#fff", fontFamily: SANS, fontFeatureSettings: "'tnum' 1",
                              padding: s.pad, display: "flex", flexDirection: "column", boxSizing: "border-box" }}>
      <div style={{ fontSize: s.title, fontWeight: 600, letterSpacing: "-0.03em", lineHeight: 1.08 }}>{r.card.title}</div>
      <div style={{ fontSize: s.sub, color: dim(0.55), marginTop: wide ? 8 : 12 }}>{r.card.sub}</div>

      <div style={{ ...panel, marginTop: wide ? 18 : 30, padding: "2px 20px" }}>
        <div className="grid items-center" style={{ gridTemplateColumns: cols, columnGap: 12, height: wide ? 32 : 42, fontSize: s.head, color: dim(0.42), borderBottom: "1px solid #1d1d1f" }}>
          <div>#</div><div>Contender</div><div className="text-right">Bugs fixed</div>
          <div className="relative h-full" style={{ marginLeft: 6, marginRight: 6 }}>
            {[0, 50, 100].map((t) => <span key={t} className="absolute top-1/2" style={{ left: `${t}%`, transform: `translate(${t === 0 ? "0" : t === 100 ? "-100%" : "-50%"}, -50%)`, fontFamily: MONO, fontSize: s.small }}>{t}%</span>)}
          </div>
          <div className="text-right">Median run</div><div className="text-right">Speed</div><div className="text-right">Out tokens</div><div className="text-right">$ / fix</div>
        </div>
        {ids.map((id, i) => { const a = r.summary[id], m = META[id]; const rate = a.passes / a.n; return (
          <div key={id} className="grid items-center" style={{ gridTemplateColumns: cols, columnGap: 12, height: s.rowH, borderBottom: i < ids.length - 1 ? "1px solid #1d1d1f" : "none" }}>
            <div style={{ fontFamily: MONO, fontSize: s.mono - 2, color: dim(0.38) }}>{i + 1}</div>
            <div className="min-w-0">
              <div style={{ fontSize: s.name, fontWeight: 500 }}>{m.name}</div>
              <div style={{ fontSize: s.model, color: m.color, marginTop: 3 }}>{m.model}</div>
            </div>
            <div className="text-right whitespace-nowrap">
              <span style={{ fontSize: s.rate, fontWeight: 700 }}>{a.passes}/{a.n}</span>
              <div style={{ fontFamily: MONO, fontSize: s.small, color: dim(0.5), marginTop: 3 }}>{Math.round(100 * rate)}% · CI {Math.round(100 * a.ci[0])}–{Math.round(100 * a.ci[1])}</div>
            </div>
            <div className="relative" style={{ height: 14, marginLeft: 6, marginRight: 6 }}>
              <div className="absolute left-0 right-0 top-1/2 -translate-y-1/2 rounded-full" style={{ height: 7, background: "#161618" }} />
              <div className="absolute left-0 top-1/2 -translate-y-1/2 rounded-full" style={{ height: 7, width: `${100 * rate}%`, background: m.color }} />
              <div className="absolute top-1/2 -translate-y-1/2" style={{ left: `${100 * a.ci[0]}%`, width: `${100 * (a.ci[1] - a.ci[0])}%`, height: 12,
                        borderLeft: "1.5px solid rgba(255,255,255,0.6)", borderRight: "1.5px solid rgba(255,255,255,0.6)" }}>
                <div className="absolute left-0 right-0 top-1/2" style={{ borderTop: "1px solid rgba(255,255,255,0.5)" }} /></div>
            </div>
            <div className="text-right" style={{ fontFamily: MONO, fontSize: s.mono }}>{mmss(a.median_wall_s)}</div>
            <div className="text-right whitespace-nowrap" style={{ fontFamily: MONO, fontSize: s.mono - 1, color: r.card.speedNote[id].startsWith("1.0") || r.card.speedNote[id] === "baseline" ? dim(0.55) : "#fff" }}>{r.card.speedNote[id]}</div>
            <div className="text-right" style={{ fontFamily: MONO, fontSize: s.mono }}>{ktok(a.median_out_tokens)}</div>
            <div className="text-right" style={{ fontFamily: MONO, fontSize: s.mono }}>{id === "subq" ? "$0" : usd(a.cost_per_fix)}</div>
          </div>); })}
      </div>

      <div style={{ ...panel, marginTop: s.gap, padding: wide ? "12px 20px 12px" : "18px 20px 16px" }}>
        <div className="flex items-baseline justify-between" style={{ marginBottom: wide ? 8 : 12 }}>
          <div style={{ fontSize: wide ? 13 : 14.5, fontWeight: 600 }}>Per bug <span style={{ fontWeight: 400, color: dim(0.45) }}>· passes out of 3 runs</span></div>
          <div style={{ fontFamily: MONO, fontSize: s.small - 0.5, color: dim(0.45) }}>⚑ hidden tests check more than the issue asks</div>
        </div>
        <div className="grid" style={{ gridTemplateColumns: hcols, columnGap: G, rowGap: wide ? 4 : 6 }}>
          <div />
          {tasks.map((t) => { const [repo, num] = LABEL[t] ?? t.split("-"); return (
            <div key={t} className="text-center" style={{ fontFamily: MONO, fontSize: s.lab, lineHeight: 1.25, color: t === callTask ? "#fff" : dim(0.55) }}>
              <div className="whitespace-nowrap">{repo}</div><div className="whitespace-nowrap">{r.flags[t] ? "⚑" : ""}{num}</div></div>); })}
          <div className="text-center" style={{ fontFamily: MONO, fontSize: s.lab, lineHeight: 1.25, color: dim(0.55) }}><div>CLEAN</div><div>of {r.summary.subq.clean_n}</div></div>
          {ids.map((id) => { const m = META[id]; return [
            <div key={id + "n"} className="flex flex-col justify-center whitespace-nowrap" style={{ fontSize: wide ? 12.5 : 14, color: dim(0.85), height: s.cell, lineHeight: 1.2 }}>
              <span>{id === "subq" ? "SubQ Savant" : "Sonnet 5.5"}</span><span style={{ color: m.color, fontSize: wide ? 10.5 : 11.5 }}>{m.name}</span></div>,
            ...tasks.map((t) => { const p = (r.grid[t][id].match(/P/g) || []).length; return (
              <div key={id + t} className="grid place-items-center" style={{ height: s.cell, borderRadius: 6, fontFamily: MONO, fontSize: s.cellFs, fontWeight: p ? 600 : 400,
                   background: p === 0 ? "#111113" : `rgba(${m.rgb},${[0, 0.28, 0.55, 0.88][p]})`, color: p === 0 ? dim(0.28) : p === 3 ? "#0b0b0c" : "#fff" }}>{p}</div>); }),
            <div key={id + "c"} className="grid place-items-center" style={{ height: s.cell, fontFamily: MONO, fontSize: s.cellFs, fontWeight: 600, color: m.color }}>{r.summary[id].clean_passes}</div>,
          ]; })}
        </div>
      </div>

      {/* speed panel: the claim, measured three ways */}
      <div style={{ ...panel, marginTop: s.gap, padding: wide ? "12px 20px 12px" : "18px 20px 18px" }}>
        <div className="flex items-baseline justify-between" style={{ marginBottom: wide ? 8 : 14 }}>
          <div style={{ fontSize: wide ? 13 : 14.5, fontWeight: 600 }}>Speed <span style={{ fontWeight: 400, color: dim(0.45) }}>· medians per run</span></div>
          <div style={{ fontFamily: MONO, fontSize: s.small - 0.5, color: dim(0.45) }}>shorter = faster · longer = faster for tok/s</div>
        </div>
        {([["Whole run (wall clock)", "median_wall_s", (v: number) => mmss(v), false],
           ["Time to first file edit", "median_first_edit_s", (v: number) => mmss(v), false],
           ["Output tokens / s of model time", "agg_out_tok_per_model_s", (v: number) => `${Math.round(v)}`, true]] as const).map(([lab, key, fmt, hi]) => {
          const v = ids.map((id) => (r.summary[id] as unknown as Record<string, number>)[key]); const mx = Math.max(...v);
          return (
            <div key={key} className="grid items-center" style={{ gridTemplateColumns: wide ? "230px 1fr" : "250px 1fr", columnGap: 16, marginTop: wide ? 4 : 8 }}>
              <div style={{ fontSize: wide ? 12.5 : 14, color: dim(0.8) }}>{lab}</div>
              <div className="flex flex-col" style={{ gap: wide ? 3 : 5 }}>
                {ids.map((id, j) => (
                  <div key={id} className="flex items-center" style={{ gap: 10 }}>
                    <div className="rounded-full" style={{ height: wide ? 7 : 9, width: `calc(${(88 * v[j]) / mx}% )`, minWidth: 3, background: META[id].color, opacity: hi ? 0.9 : 0.9 }} />
                    <div style={{ fontFamily: MONO, fontSize: wide ? 11.5 : 13, color: dim(0.85), whiteSpace: "nowrap" }}>{fmt(v[j])}</div>
                  </div>))}
              </div>
            </div>); })}
      </div>

      {r.card.callout && <div style={{ marginTop: s.gap, fontSize: wide ? 15 : 18, lineHeight: 1.35, color: dim(0.9), letterSpacing: "-0.01em" }}>{r.card.callout}</div>}

      <div style={{ marginTop: "auto", fontFamily: MONO, fontSize: s.foot, color: dim(0.42), lineHeight: 1.65 }}>
        <div>{r.card.foot1}</div><div>{r.card.foot2}</div>
      </div>
    </div>
  );
}
