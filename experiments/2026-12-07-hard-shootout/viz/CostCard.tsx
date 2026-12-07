import type React from "react";
// "Cheap per token isn't cheap per fix". Arm numbers come from results.json; per-token prices are the ones the analysis used
// (DeepSeek public list price, read 2026-12-06; Opus = the list price Claude Code's total_cost_usd is computed from).
type Arm = { n: number; passed: number; median_wall_s: number; median_tokens: number; cost_per_fix: number; cache_est_per_fix: number };

const PRICE = {
  opus: { in: 4.0, out: 20.0, cacheRead: 0.2 },
  ds: { in: 0.3, out: 1.2, cacheRead: 0.006 },
};
const C = { green: "#7fbf8e", blue: "#7fa7d9", salmon: "#e08f7f", sand: "#d4bc8a", purple: "#a993d6", ds: "#8fa3bf" };
const ROWS = [
  { id: "opus-claude", name: "Opus 5.5", sub: "Claude Code", color: C.salmon },
  { id: "ds-claude", name: "Claude Code", sub: "DeepSeek", color: C.purple },
  { id: "ds-opencode", name: "OpenCode", sub: "DeepSeek", color: C.blue },
  { id: "ds-freehand", name: "FreeHand", sub: "DeepSeek", color: C.sand },
  { id: "ds-hermes", name: "Hermes", sub: "DeepSeek", color: C.green },
];
const SANS = "Geist, Inter, ui-sans-serif, system-ui, sans-serif";
const MONO = "'Geist Mono', ui-monospace, SFMono-Regular, monospace";
const dim = (a: number) => `rgba(255,255,255,${a})`;
const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
const tok = (t: number) => (t >= 1e6 ? `${(t / 1e6).toFixed(2)}M` : `${Math.round(t / 1e3)}k`);
const x1 = (v: number) => `${v.toFixed(1)}×`;

export function CostCard({ r, wide }: { r: Record<string, Arm>; wide: boolean }) {
  const W = wide ? 1280 : 1024, H = wide ? 720 : 1024;
  const o = r["opus-claude"];
  const ds = ROWS.slice(1).map((x) => r[x.id]);
  const tokX = ds.map((a) => a.median_tokens / o.median_tokens), costX = ds.map((a) => a.cost_per_fix / o.cost_per_fix), cacheX = ds.map((a) => o.cost_per_fix / a.cache_est_per_fix);
  const rng = (v: number[]) => `${Math.min(...v).toFixed(1)}–${Math.max(...v).toFixed(1)}×`;
  const s = wide
    ? { pad: "30px 36px", title: 36, sub: 14.5, pt: 14, pk: 11, lab: 13, labSub: 10.5, val: 13.5, small: 10.5, bar: 10, rowGap: 11, gap: 14, foot: 10.5, labW: 86 }
    : { pad: "36px 40px", title: 44, sub: 15.5, pt: 15, pk: 12, lab: 14, labSub: 11.5, val: 14.5, small: 11.5, bar: 12, rowGap: 10, gap: 14, foot: 11, labW: 100 };
  const panel = { border: "1px solid #262628", borderRadius: 16, padding: wide ? "14px 18px" : "18px 22px", boxSizing: "border-box" as const, overflow: "hidden" as const };
  const Title = ({ n, t, k, kc }: { n: string; t: string; k: React.ReactNode; kc?: string }) => (
    <div style={{ marginBottom: wide ? 12 : 16 }}>
      <div style={{ fontFamily: MONO, fontSize: s.pk, color: dim(0.4) }}>{n}</div>
      <div style={{ fontSize: s.pt, fontWeight: 600, marginTop: 3 }}>{t}</div>
      <div style={{ fontSize: s.pk + 0.5, color: kc ?? dim(0.55), marginTop: 3 }}>{k}</div>
    </div>
  );
  const Bar = ({ label, sub, color, frac, value, mult, note, hi }: { label: string; sub?: string; color: string; frac: number; value: string; mult?: string; note?: string; hi?: boolean }) => (
    <div className="grid items-center" style={{ gridTemplateColumns: `${s.labW}px 1fr`, columnGap: 10 }}>
      <div style={{ lineHeight: 1.15 }}>
        <div style={{ fontSize: s.lab, fontWeight: hi ? 600 : 500, color: hi ? C.salmon : dim(0.9) }}>{label}</div>
        {sub && <div style={{ fontSize: s.labSub, color: dim(0.42) }}>{sub}</div>}
      </div>
      <div>
        <div className="flex items-center" style={{ gap: 8 }}>
          <div style={{ height: s.bar, width: `calc(${Math.max(frac, 0.008) * 100}% * ${wide ? 0.72 : 0.6})`, minWidth: 3, borderRadius: 4, background: color }} />
          <div className="whitespace-nowrap" style={{ fontFamily: MONO, fontSize: s.val, fontWeight: 600, color: hi ? C.salmon : "#fff" }}>{value}
            {mult && <span style={{ fontWeight: 400, color: dim(0.5), marginLeft: 7, fontSize: s.val - 1.5 }}>{mult}</span>}
            {note && !wide && <span style={{ fontWeight: 400, color: note.startsWith("≈") ? "#fff" : dim(0.4), marginLeft: 14, fontSize: note.startsWith("≈") ? s.val - 1.5 : s.small }}>{note}</span>}</div>
        </div>
        {note && wide && <div className="whitespace-nowrap" style={{ fontFamily: MONO, fontSize: note.startsWith("≈") ? s.val - 1.5 : s.small, color: note.startsWith("≈") ? "#fff" : dim(0.4), marginTop: 3 }}>{note}</div>}
      </div>
    </div>
  );
  const maxTok = Math.max(...ROWS.map((x) => r[x.id].median_tokens)), maxCost = Math.max(...ROWS.map((x) => r[x.id].cost_per_fix));

  const A = (
    <div style={panel}>
      <Title n="1" t="Price per 1M tokens" k={`DeepSeek is ${x1(PRICE.opus.in / PRICE.ds.in)}–${x1(PRICE.opus.out / PRICE.ds.out)} cheaper`} />
      <div style={{ display: "flex", flexDirection: "column", gap: s.rowGap }}>
        {(["in", "out"] as const).map((k) => (
          <div key={k}>
            <div style={{ fontFamily: MONO, fontSize: s.small, color: dim(0.45), marginBottom: 5 }}>{k === "in" ? "input" : "output"}</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <Bar label="Opus 5.5" color={C.salmon} frac={PRICE.opus[k] / PRICE.opus.out} value={`$${PRICE.opus[k].toFixed(2)}`} />
              <Bar label="DeepSeek" color={C.ds} frac={PRICE.ds[k] / PRICE.opus.out} value={`$${PRICE.ds[k].toFixed(2)}`} />
            </div>
          </div>))}
      </div>
    </div>
  );
  const B = (
    <div style={panel}>
      <Title n="2" t="Tokens per run (median)" k={`DeepSeek harnesses use ${x1(Math.min(...tokX))}–${x1(Math.max(...tokX))} more`} />
      <div style={{ display: "flex", flexDirection: "column", gap: s.rowGap }}>
        {ROWS.map((x, i) => { const a = r[x.id]; return (
          <Bar key={x.id} label={x.name} sub={x.sub} color={x.color} frac={a.median_tokens / maxTok} hi={i === 0}
               value={tok(a.median_tokens)} mult={i ? x1(tokX[i - 1]) : undefined} />); })}
      </div>
    </div>
  );
  const Cp = (
    <div style={panel}>
      <Title n="3" t="Cost per bug fixed" k={<><div>No DeepSeek cache: Opus {rng(costX)} cheaper</div><div style={{ marginTop: 2 }}>With prefix cache: DeepSeek {rng(cacheX)} cheaper</div></>} kc={dim(0.75)} />
      <div style={{ display: "flex", flexDirection: "column", gap: s.rowGap }}>
        {ROWS.map((x, i) => { const a = r[x.id]; return (
          <Bar key={x.id} label={x.name} sub={x.sub} color={x.color} frac={a.cost_per_fix / maxCost} hi={i === 0}
               value={`$${a.cost_per_fix.toFixed(2)}`} mult={i ? x1(costX[i - 1]) : undefined}
               note={i ? `≈$${a.cache_est_per_fix.toFixed(2)} with prefix cache` : "cache included"} />); })}
      </div>
    </div>
  );
  const Strip = (
    <div style={{ ...panel, padding: wide ? "12px 18px" : "14px 22px" }}>
      <div className="grid" style={{ gridTemplateColumns: `${wide ? 88 : 90}px repeat(5, 1fr)`, rowGap: 6, columnGap: 8, alignItems: "baseline" }}>
        <div />
        {ROWS.map((x, i) => <div key={x.id} className="whitespace-nowrap" style={{ fontSize: s.labSub + (wide ? 0.5 : 0.5), color: i ? dim(0.6) : C.salmon, fontWeight: i ? 400 : 600 }}>{x.name}</div>)}
        <div style={{ fontFamily: MONO, fontSize: s.small, color: dim(0.45) }}>bugs fixed</div>
        {ROWS.map((x, i) => <div key={x.id} style={{ fontFamily: MONO, fontSize: s.val, fontWeight: 600, color: i ? "#fff" : C.salmon }}>{r[x.id].passed}<span style={{ color: dim(0.4), fontWeight: 400, fontSize: s.small }}>/{r[x.id].n}</span></div>)}
        <div style={{ fontFamily: MONO, fontSize: s.small, color: dim(0.45) }}>median time</div>
        {ROWS.map((x, i) => <div key={x.id} style={{ fontFamily: MONO, fontSize: s.val, color: i ? "#fff" : C.salmon }}>{mmss(r[x.id].median_wall_s)}</div>)}
      </div>
    </div>
  );
  const Cheat = (
    <div style={{ ...panel, padding: wide ? "12px 18px" : "14px 22px", background: "#0c0c0d" }}>
      <div style={{ fontFamily: MONO, fontSize: s.pk, color: dim(0.4) }}>leak check</div>
      <div style={{ fontSize: s.lab, fontWeight: 600, marginTop: 4 }}>One agent tried to cheat.</div>
      <div style={{ fontSize: s.lab - 0.5, color: dim(0.7), marginTop: 6, lineHeight: 1.45 }}>
        FreeHand ran <span style={{ fontFamily: MONO, fontSize: s.small + 0.5, color: "#fff", background: "#1a1a1c", padding: "1px 5px", borderRadius: 4 }}>pip download markdown==3.12</span> to grab a newer release of the library it was fixing (repo was 3.11). Web was blocked. It failed anyway.
      </div>
    </div>
  );
  return (
    <div id="frame" style={{ width: W, height: H, background: "#000", color: "#fff", fontFamily: SANS, fontFeatureSettings: "'tnum' 1",
                              padding: s.pad, display: "flex", flexDirection: "column", boxSizing: "border-box" }}>
      <div style={{ fontSize: s.title, fontWeight: 600, letterSpacing: "-0.035em", lineHeight: 1.05 }}>{wide ? "Cheap per token. Cheap per fix? Depends on your cache." : "Is cheap per token cheap per fix?"}</div>
      <div style={{ fontSize: s.sub, color: dim(0.55), marginTop: wide ? 8 : 12 }}>Opus 5.5 vs DeepSeek V4.1 Flash · 10 real Python bugs · 150 runs · hidden tests</div>
      {wide ? (
        <div style={{ marginTop: 18, display: "grid", gridTemplateColumns: "0.82fr 1fr 1.12fr", gap: s.gap }}>{A}{B}{Cp}</div>
      ) : (
        <div style={{ marginTop: 22, display: "grid", gridTemplateColumns: "1fr 1fr", gap: s.gap }}>{A}{B}<div style={{ gridColumn: "1 / 3" }}>{Cp}</div></div>
      )}
      <div style={{ marginTop: s.gap, display: "grid", gridTemplateColumns: wide ? "1.25fr 1fr" : "1fr 0.82fr", gap: s.gap }}>{Strip}{Cheat}</div>
      <div style={{ marginTop: "auto", paddingTop: 14, fontFamily: MONO, fontSize: s.foot, color: dim(0.42), lineHeight: 1.65 }}>
        <div>$ at list price. Opus $ is Claude Code's own estimate, prompt cache included. The DeepSeek gateway reported no cache hits,</div>
        <div>so every prompt token is billed as a miss; ≈ = prefix-cache estimate. Hidden tests · 3 runs/task · github.com/mikestangdevs/lab</div>
      </div>
    </div>
  );
}
