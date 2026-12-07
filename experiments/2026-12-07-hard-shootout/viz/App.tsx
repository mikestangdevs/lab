import { useEffect, useState } from "react";
import { Card as SCard, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Leaderboard } from "./Leaderboard";
import { CostCard } from "./CostCard";
import { MythCard } from "./MythCard";

type Arm = {
  arm: string; label: string; n: number; passed: number; rate: number; ci: [number, number];
  clean_n: number; clean_passed: number; clean_rate: number; clean_ci: [number, number];
  median_wall_s: number; total_wall_s: number; wall_per_fix_s: number | null;
  input: number; cache_read: number; output: number; calls: number; tool_calls: number;
  cost_total: number; cost_per_fix: number | null; cost_per_run: number;
  fails: Record<string, number>; grid: Record<string, number[]>; leaks: unknown[]; retries: unknown[];
};
type GB = { n: number; passed: number; grid: Record<string, number[]> } | null;
type R = Record<string, Arm> & { grokbuild?: GB };

const ARMS = ["ds-opencode", "ds-claude", "ds-hermes", "ds-freehand", "opus-claude"];
const DS = ARMS.slice(0, 4);
const TASKS = ["tomlkit-716", "tomlkit-717", "tenacity-653", "pydsettings-1006", "black-5533", "markdown-it-439", "markdown-1648", "pytest-15053", "tinydb-658", "sqlglot-9170"];
const FLAG = new Set(["pytest-15053", "tinydb-658", "sqlglot-9170"]);
const COLORS: Record<string, string> = { "ds-opencode": "#8ab4f8", "ds-claude": "#b7a4f0", "ds-hermes": "#7dd3a8", "ds-freehand": "#f0cf7a", "opus-claude": "#e8956a" };
const NAME: Record<string, string> = { "ds-opencode": "OpenCode", "ds-claude": "Claude Code", "ds-hermes": "Hermes", "ds-freehand": "FreeHand", "opus-claude": "Opus" };
const SUB: Record<string, string> = { "ds-opencode": "DeepSeek V4.1 Flash", "ds-claude": "DeepSeek V4.1 Flash", "ds-hermes": "DeepSeek V4.1 Flash", "ds-freehand": "DeepSeek V4.1 Flash", "opus-claude": "reference · in Claude Code" };
const FAILK = ["wrong/incomplete fix", "wrong fix + broke tests", "broke existing tests", "no change", "step cap", "wall-cap timeout"];
const FAILC = ["#f2726f", "#c2554f", "#e0a050", "#8e8e93", "#6b8fd6", "#a77fd8"];
const FONT = { fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif", fontFeatureSettings: "'tnum' 1, 'cv11' 1" };
const pct = (x: number) => `${Math.round(100 * x)}%`;
const usd = (x: number | null) => (x == null ? "–" : x < 1 ? `$${x.toFixed(2)}` : `$${x.toFixed(2)}`);
const mins = (s: number | null) => (s == null ? "–" : `${(s / 60).toFixed(1)} min`);
const mtok = (x: number) => `${(x / 1e6).toFixed(1)}M`;

function Label({ children }: { children: React.ReactNode }) {
  return <div className="text-[11px] font-medium uppercase tracking-[0.08em] text-white/35">{children}</div>;
}
function Dot({ c }: { c: string }) { return <span className="h-[7px] w-[7px] rounded-full inline-block" style={{ background: c }} />; }

function Panel({ title, note, children, className = "" }: { title: string; note?: string; children: React.ReactNode; className?: string }) {
  return (
    <SCard className={"gap-0 py-0 rounded-2xl bg-white/[0.02] border-white/[0.07] shadow-none " + className}>
      <CardHeader className="px-6 pt-5 pb-4 gap-1">
        <CardTitle className="text-[13.5px] font-medium text-white/90">{title}</CardTitle>
        {note && <CardDescription className="text-[12px] text-white/35">{note}</CardDescription>}
      </CardHeader>
      <CardContent className="px-6 pb-5">{children}</CardContent>
    </SCard>
  );
}

function HBars({ r, value, fmt, max, sub }: { r: R; value: (a: Arm) => number; fmt: (a: Arm) => string; max: number; sub?: (a: Arm) => number }) {
  return (
    <div className="space-y-3.5">
      {ARMS.map((id) => { const a = r[id] as Arm; return (
        <div key={id} className="grid grid-cols-[112px_1fr_92px] items-center gap-4">
          <div className={"text-[13px] " + (id === "opus-claude" ? "text-white/45 italic" : "text-white/70")}>{NAME[id]}</div>
          <div className="relative h-[10px] rounded-full bg-white/[0.05]">
            <div className="absolute inset-y-0 left-0 rounded-full" style={{ width: `${(100 * value(a)) / max}%`, background: COLORS[id], opacity: id === "opus-claude" ? 0.55 : 1 }} />
            {sub && <div className="absolute top-[12px] left-0 h-[3px] rounded-full bg-white/25" style={{ width: `${(100 * sub(a)) / max}%` }} />}
          </div>
          <div className="text-right text-[13px] tabular-nums text-white/85">{fmt(a)}</div>
        </div>
      ); })}
    </div>
  );
}

function Sidebar({ r }: { r: R }) {
  const total = ARMS.reduce((s, id) => s + (r[id] as Arm).n, 0);
  return (
    <aside className="w-[220px] shrink-0 border-r border-white/[0.06] px-5 py-6 flex flex-col gap-7">
      <div className="flex items-center gap-2.5">
        <div className="h-[22px] w-[22px] rounded-[6px] bg-white text-[12px] font-semibold text-black grid place-items-center">L</div>
        <div className="leading-tight"><div className="text-[13.5px] font-semibold">lab</div><div className="text-[11px] text-white/35">mikestangdevs</div></div>
      </div>
      <div className="space-y-2">
        <Label>Experiment</Label>
        <div className="text-[13px] text-white/85">hard shootout · v2</div>
        <div className="text-[11.5px] text-white/35 leading-relaxed">2026-12-07 · {total} counted runs<br />pre-registered at main@4142147</div>
      </div>
      <div className="space-y-2.5">
        <Label>Harness · same model</Label>
        {DS.map((id) => <div key={id} className="flex items-center gap-2 text-[13px] text-white/75"><Dot c={COLORS[id]} />{NAME[id]}</div>)}
        <div className="pt-1"><Label>Reference</Label></div>
        <div className="flex items-center gap-2 text-[13px] text-white/60"><Dot c={COLORS["opus-claude"]} />Opus · Claude Code</div>
        <div className="flex items-center gap-2 text-[13px] text-white/35"><span className="h-[7px] w-[7px] rounded-full inline-block border border-white/30" />Grok Build · {r.grokbuild ? `${r.grokbuild.passed}/${r.grokbuild.n}` : "pending"}</div>
      </div>
      <div className="space-y-1.5">
        <Label>Tasks · real merged fixes</Label>
        {TASKS.map((t) => <div key={t} className="font-mono text-[11.5px] text-white/45">{t}{FLAG.has(t) && <span className="text-white/30"> ⚑</span>}</div>)}
      </div>
      <div className="space-y-1.5 text-[11.5px] text-white/35 leading-relaxed">
        <Label>Rules</Label>
        <div>100 steps · 30 min · no retries<br />no web: allowlist to model API only<br />git history cut at the parent commit</div>
      </div>
    </aside>
  );
}

function Dashboard({ r }: { r: R }) {
  const ds = DS.map((id) => r[id] as Arm);
  const best = ds.reduce((a, b) => (b.rate > a.rate ? b : a)), worst = ds.reduce((a, b) => (b.rate < a.rate ? b : a));
  const maxCost = Math.max(...ARMS.map((id) => (r[id] as Arm).cost_per_fix ?? 0));
  const maxWall = Math.max(...ARMS.map((id) => (r[id] as Arm).wall_per_fix_s ?? 0));
  const maxTok = Math.max(...ARMS.map((id) => ((r[id] as Arm).input + (r[id] as Arm).cache_read) / (r[id] as Arm).n));
  return (
    <div className="dark" style={{ width: 1600 }}>
      <div id="frame" className="flex bg-[#0b0b0c] text-white antialiased" style={FONT}>
        <Sidebar r={r} />
        <main className="flex-1 px-10 py-8 min-w-0">
          <div className="text-[12px] text-white/35">experiments / 2026-12-07-hard-shootout</div>
          <h1 className="mt-2 text-[26px] font-semibold tracking-[-0.02em]">Same model, four harnesses: {pct(worst.rate)} to {pct(best.rate)}</h1>
          <p className="mt-1.5 text-[13.5px] text-white/45">DeepSeek V4.1 Flash on 10 real bugs from popular Python repos · 3 runs per task per harness · graded by the maintainers' own hidden tests</p>

          <div className="mt-7 grid grid-cols-5 gap-4">
            {ARMS.map((id) => { const a = r[id] as Arm; return (
              <div key={id} className={"rounded-2xl border px-5 py-5 " + (id === "opus-claude" ? "border-dashed border-white/[0.09] bg-transparent" : "border-white/[0.07] bg-white/[0.02]")}>
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-2 text-[13px] text-white/70"><Dot c={COLORS[id]} />{NAME[id]}</span>
                  {id === "opus-claude" && <Badge variant="outline" className="rounded-full border-white/[0.09] px-2 text-[10.5px] font-normal text-white/40">reference</Badge>}
                </div>
                <div className="mt-0.5 text-[11.5px] text-white/30">{SUB[id]}</div>
                <div className="mt-4 text-[46px] font-semibold leading-none tracking-[-0.03em] tabular-nums">{Math.round(100 * a.rate)}<span className="text-[24px] text-white/40 ml-0.5">%</span></div>
                <div className="mt-2.5 text-[12.5px] text-white/45 tabular-nums">{a.passed}/{a.n} runs · clean-7 {a.clean_passed}/{a.clean_n}</div>
                <div className="mt-3 pt-3 border-t border-white/[0.06] grid grid-cols-2 gap-2 text-[12px] tabular-nums">
                  <div><div className="text-white/30 text-[10.5px] uppercase tracking-[0.07em]">$ / fix</div><div className="text-white/85 mt-0.5">{usd(a.cost_per_fix)}</div></div>
                  <div><div className="text-white/30 text-[10.5px] uppercase tracking-[0.07em]">time / fix</div><div className="text-white/85 mt-0.5">{mins(a.wall_per_fix_s)}</div></div>
                </div>
              </div>
            ); })}
          </div>

          <div className="mt-5 grid grid-cols-3 gap-5">
            <Panel title="Pass rate" note="bar = ALL-10 (30 runs) · thin line = CLEAN-7 (21 runs)">
              <HBars r={r} max={1} value={(a) => a.rate} sub={(a) => a.clean_rate} fmt={(a) => `${pct(a.rate)} · ${pct(a.clean_rate)}`} />
            </Panel>
            <Panel title="Cost per fixed bug" note="list-price tokens ÷ passing runs">
              <HBars r={r} max={maxCost || 1} value={(a) => a.cost_per_fix ?? 0} fmt={(a) => usd(a.cost_per_fix)} />
            </Panel>
            <Panel title="Wall time per fixed bug" note="total run time ÷ passing runs">
              <HBars r={r} max={maxWall || 1} value={(a) => a.wall_per_fix_s ?? 0} fmt={(a) => mins(a.wall_per_fix_s)} />
            </Panel>
          </div>

          <div className="mt-5 grid grid-cols-[1.25fr_1fr] gap-5">
            <Panel title="Every run" note="filled = pass · ring = fail · runs 1–3 · ⚑ = hidden tests ask a bit more than the issue">
              <Table className="text-[12.5px]">
                <TableHeader>
                  <TableRow className="border-white/[0.06] hover:bg-transparent">
                    <TableHead className="h-8 pl-0 text-[11px] font-medium uppercase tracking-[0.08em] text-white/30">task</TableHead>
                    {ARMS.map((id) => <TableHead key={id} className="h-8 text-[11px] font-medium uppercase tracking-[0.08em] text-white/30">{NAME[id]}</TableHead>)}
                    <TableHead className="h-8 text-[11px] font-medium uppercase tracking-[0.08em] text-white/20">Grok</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {TASKS.map((t) => (
                    <TableRow key={t} className="border-white/[0.05] hover:bg-transparent">
                      <TableCell className="pl-0 py-[7px] font-mono text-[12px] text-white/60">{t}{FLAG.has(t) ? " ⚑" : ""}</TableCell>
                      {ARMS.map((id) => (
                        <TableCell key={id} className="py-[7px]">
                          <span className="inline-flex items-center gap-[6px]">
                            {(r[id] as Arm).grid[t].map((p, i) => <span key={i} className="h-[11px] w-[11px] rounded-full" style={p ? { background: COLORS[id] } : { boxShadow: "inset 0 0 0 1.5px #f2726f" }} />)}
                          </span>
                        </TableCell>
                      ))}
                      <TableCell className="py-[7px] text-[11px] text-white/25">
                        {r.grokbuild?.grid[t]?.length ? <span className="h-[11px] w-[11px] rounded-full inline-block" style={r.grokbuild.grid[t][0] ? { background: "#e5e5e5" } : { boxShadow: "inset 0 0 0 1.5px #f2726f" }} /> : "pending"}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Panel>
            <div className="flex flex-col gap-5">
              <Panel title="How the failures break down" note="per arm, failed runs by type">
                <div className="space-y-3">
                  {ARMS.map((id) => { const a = r[id] as Arm; const nf = a.n - a.passed; return (
                    <div key={id} className="grid grid-cols-[96px_1fr_30px] items-center gap-3">
                      <div className="text-[12.5px] text-white/65">{NAME[id]}</div>
                      <div className="flex h-[10px] rounded-full overflow-hidden bg-white/[0.04]">
                        {FAILK.map((k, i) => (a.fails[k] ?? 0) > 0 && <div key={k} style={{ width: `${(100 * (a.fails[k] ?? 0)) / 30}%`, background: FAILC[i] }} />)}
                      </div>
                      <div className="text-right text-[12.5px] tabular-nums text-white/70">{nf}</div>
                    </div>
                  ); })}
                  <div className="flex flex-wrap gap-x-4 gap-y-1.5 pt-1.5 text-[11px] text-white/40">
                    {FAILK.map((k, i) => <span key={k} className="flex items-center gap-1.5"><span className="h-[7px] w-[7px] rounded-[2px]" style={{ background: FAILC[i] }} />{k}</span>)}
                  </div>
                </div>
              </Panel>
              <Panel title="Prompt tokens per run" note="the context each harness re-sends, summed over its model calls">
                <HBars r={r} max={maxTok || 1} value={(a) => (a.input + a.cache_read) / a.n} fmt={(a) => mtok((a.input + a.cache_read) / a.n)} />
              </Panel>
            </div>
          </div>

          <div className="mt-6 flex justify-between text-[11.5px] text-white/30">
            <span>Numbers rendered from results.json. DeepSeek via one shared vLLM gateway (no cache hits reported, so DeepSeek $ is an upper bound); Opus $ = Claude Code's list-price estimate.</span>
            <span>github.com/mikestangdevs/lab</span>
          </div>
        </main>
      </div>
    </div>
  );
}

export default function App() {
  const view = new URLSearchParams(location.search).get("view") ?? "dashboard";
  const [r, setR] = useState<R | null>(null);
  useEffect(() => { fetch("/results.json").then((x) => x.json()).then(setR); }, []);
  if (!r) return null;
  const body = view === "myth11" ? <MythCard r={r as never} wide={false} /> : view === "myth16" ? <MythCard r={r as never} wide={true} /> : view === "cost11" ? <CostCard r={r as never} wide={false} /> : view === "cost16" ? <CostCard r={r as never} wide={true} /> : view === "lb11" ? <Leaderboard r={r as never} wide={false} /> : view === "lb16" ? <Leaderboard r={r as never} wide={true} /> : <Dashboard r={r} />;
  return <div id="ready">{body}</div>;
}
