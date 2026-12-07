import { useEffect, useState } from "react";
import { ChartCard } from "@/components/ui/chart-card";
import { StatGrid } from "@/components/ui/stat-grid";
import { EvalResults, type EvalCase } from "@/components/ui/eval-results";
import { Card as SCard, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { TerminalOutput, type TerminalRun } from "@/components/ui/terminal-output";

type Arm = {
  id: string; label: string; total: number; passes: number; pass_rate: number;
  median_wall_s: number; total_wall_s: number; median_steps: number;
  median_tokens_in: number; median_tokens_out: number;
  outcomes: Record<string, number>; per_task: Record<string, number>; per_task_n: Record<string, number>;
  runs: { task: string; n: number; outcome: string; wall_s: number; steps: number;
          hidden: Record<string, number>; not_passed: string[] }[];
};
type Results = { tasks: string[]; arms: Arm[] };
type Term = TerminalRun & { id: string; caption: string };

const COLORS: Record<string, string> = { tinsel: "#7dd3a8", deepseek: "#8ab4f8", opus: "#e8b07a" };
const SHORT: Record<string, string> = { tinsel: "Tinsel Alpha", deepseek: "DeepSeek V4.1 Flash", opus: "Claude Opus" };
const HARNESS: Record<string, string> = { tinsel: "free · OpenCode", deepseek: "OpenCode", opus: "Claude Code" };

function Frame({ children, foot }: { children: React.ReactNode; foot: string }) {
  return (
    <div className="dark" style={{ width: 1200 }}>
      <div id="frame" className="bg-[#0b0b0c] text-white px-12 py-10 font-sans antialiased"
           style={{ fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif" }}>
        {children}
        <div className="mt-6 flex justify-between text-[12px] text-white/40">
          <span>{foot}</span>
          <span>github.com/mikestangdevs/lab · experiments/2026-12-06-free-model-shootout</span>
        </div>
      </div>
    </div>
  );
}

function Header({ kicker, title, sub }: { kicker: string; title: string; sub: string }) {
  return (
    <div className="mb-7">
      <div className="text-[13px] uppercase tracking-[0.14em] text-white/45">{kicker}</div>
      <h1 className="mt-2 text-[34px] font-semibold tracking-tight leading-tight">{title}</h1>
      <p className="mt-2 text-[16px] text-white/60">{sub}</p>
    </div>
  );
}

function Scoreboard({ r }: { r: Results }) {
  const arms = r.arms;
  const runs = arms[0]?.total ?? 0;
  return (
    <Frame foot="Rendered from runs/results.json · pass = all hidden + visible tests pass">
      <Header kicker="lab · free-model shootout · 2026-12-06"
              title="Hidden-test pass rate, same 8 Python tasks"
              sub={`${r.tasks.length} tasks × 3 runs = ${runs} runs per model · 15-min cap · no retries`} />
      <StatGrid
        className="max-w-none"
        sparklines={false}
        data={arms.map((a) => ({
          id: a.id,
          label: `${SHORT[a.id]} · ${HARNESS[a.id]}`,
          value: `${a.passes}/${a.total}`,
          goal: { ratio: a.pass_rate, label: `${(100 * a.pass_rate).toFixed(1)}% pass` },
          hint: `median ${a.median_wall_s.toFixed(1)} s per run · median ${a.median_steps} steps`,
        }))}
      />
      <div className="mt-6 grid grid-cols-2 gap-6">
        <ChartCard
          className="max-w-none"
          type="bar"
          title="Runs passed (of 24)"
          subtitle="hidden + visible tests, binary per run"
          format={(v) => `${v}`}
          data={{ labels: arms.map((a) => SHORT[a.id]), series: [{ id: "passes", label: "passed", values: arms.map((a) => a.passes), color: "#e5e5e5" }] }}
        />
        <ChartCard
          className="max-w-none"
          type="bar"
          title="Median wall time per run (s)"
          subtitle="includes provider queueing + container start"
          format={(v) => v.toFixed(1)}
          data={{ labels: arms.map((a) => SHORT[a.id]), series: [{ id: "wall", label: "median s", values: arms.map((a) => Number(a.median_wall_s.toFixed(1))), color: "#8e8e93" }] }}
        />
      </div>
    </Frame>
  );
}

function PerTask({ r }: { r: Results }) {
  return (
    <Frame foot="Rendered from runs/results.json · each bar = runs passed out of 3">
      <Header kicker="lab · free-model shootout · per task"
              title="Where each model passed and failed"
              sub="3 runs per task per model · hidden pytest suites" />
      <ChartCard
        className="max-w-none"
        type="bar"
        title="Runs passed per task (of 3)"
        format={(v) => `${v}`}
        data={{
          labels: r.tasks.map((t) => t.replace(/^t\d_/, "")),
          series: r.arms.map((a) => ({ id: a.id, label: SHORT[a.id], values: r.tasks.map((t) => a.per_task[t]), color: COLORS[a.id] })),
        }}
      />
    </Frame>
  );
}

function Grid({ r, arm }: { r: Results; arm: string }) {
  const a = r.arms.find((x) => x.id === arm)!;
  const cases: EvalCase[] = a.runs.map((run) => {
    const hp = run.hidden.passed, ht = Object.values(run.hidden).reduce((s, v) => s + v, 0);
    return {
      id: `${run.task}-${run.n}`,
      name: `${run.task.replace(/^t\d_/, "")} #${run.n}`,
      status: run.outcome === "pass" ? "pass" : "fail",
      score: ht ? hp / ht : 0,
      reason: run.outcome === "pass" ? `all ${ht} hidden tests pass · ${run.wall_s.toFixed(1)} s` :
        `${run.outcome} · hidden ${hp}/${ht} · ${run.wall_s.toFixed(1)} s`,
    };
  });
  return (
    <Frame foot="Rendered from runs/results.json · one cell per run">
      <Header kicker={`lab · free-model shootout · ${SHORT[arm]}`}
              title={`${SHORT[arm]}: ${a.passes}/${a.total} runs passed`}
              sub={`${HARNESS[arm]} · wrong ${a.outcomes.wrong} · timeout ${a.outcomes.timeout} · rate-limit ${a.outcomes.rate_limit} · crash ${a.outcomes.crash}`} />
      <EvalResults className="max-w-none" view="grid" data={{ suite: "8 tasks × 3 runs", label: SHORT[arm], cases }} />
    </Frame>
  );
}

function Term({ t }: { t: Term }) {
  return (
    <Frame foot="Render of real log lines from this run (trimmed, not edited) · not a live screenshot">
      <Header kicker="lab · free-model shootout · run log" title={t.caption} sub={t.cwd ?? ""} />
      <TerminalOutput className="max-w-none" data={t} maxHeight={760} />
    </Frame>
  );
}



const FONT = { fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif", fontFeatureSettings: "'tnum' 1, 'cv11' 1" };
const FAIL = "#f2726f";

function Label({ children }: { children: React.ReactNode }) {
  return <div className="text-[11px] font-medium uppercase tracking-[0.08em] text-white/35">{children}</div>;
}

function Sidebar({ r }: { r: Results }) {
  return (
    <aside className="w-[208px] shrink-0 border-r border-white/[0.06] px-5 py-6 flex flex-col gap-7">
      <div className="flex items-center gap-2.5">
        <div className="h-[22px] w-[22px] rounded-[6px] bg-white text-[12px] font-semibold text-black grid place-items-center">L</div>
        <div className="leading-tight">
          <div className="text-[13.5px] font-semibold">lab</div>
          <div className="text-[11px] text-white/35">mikestangdevs</div>
        </div>
      </div>
      <div className="space-y-2">
        <Label>Experiment</Label>
        <div className="text-[13px] text-white/85">free-model shootout</div>
        <div className="text-[11.5px] text-white/35">2026-12-06 · {r.arms.reduce((s, a) => s + a.total, 0)} graded runs</div>
      </div>
      <div className="space-y-2.5">
        <Label>Arms</Label>
        {r.arms.map((a) => (
          <div key={a.id} className="flex items-center justify-between text-[13px]">
            <span className="flex items-center gap-2 text-white/75"><span className="h-[7px] w-[7px] rounded-full" style={{ background: COLORS[a.id] }} />{SHORT[a.id]}</span>
          </div>
        ))}
      </div>
      <div className="space-y-2">
        <Label>Tasks</Label>
        {r.tasks.map((t) => (
          <div key={t} className="font-mono text-[11.5px] text-white/45">{t.replace(/^t(\d)_/, "$1 · ")}</div>
        ))}
      </div>
    </aside>
  );
}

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

function HBars({ r, value, fmt, max, color }: { r: Results; value: (a: Arm) => number; fmt: (a: Arm) => string; max: number; color?: string }) {
  return (
    <div className="space-y-3.5">
      {r.arms.map((a) => (
        <div key={a.id} className="grid grid-cols-[150px_1fr_86px] items-center gap-4">
          <div className="text-[13px] text-white/70">{SHORT[a.id]}</div>
          <div className="h-[10px] rounded-full bg-white/[0.05]">
            <div className="h-full rounded-full" style={{ width: `${(100 * value(a)) / max}%`, background: color ?? COLORS[a.id] }} />
          </div>
          <div className="text-right text-[13px] tabular-nums text-white/85">{fmt(a)}</div>
        </div>
      ))}
    </div>
  );
}

function Dashboard({ r, terms }: { r: Results; terms: Term[] }) {
  const log = terms.find((t) => t.id === (new URLSearchParams(location.search).get("log") ?? "fail"));
  const maxWall = Math.max(...r.arms.map((a) => a.median_wall_s));
  return (
    <div className="dark" style={{ width: 1600 }}>
      <div id="frame" className="flex bg-[#0b0b0c] text-white antialiased" style={FONT}>
        <Sidebar r={r} />
        <main className="flex-1 px-10 py-8 min-w-0">
          <div className="text-[12px] text-white/35">experiments / 2026-12-06-free-model-shootout</div>
          <h1 className="mt-2 text-[26px] font-semibold tracking-[-0.02em]">Same 8 coding tasks, hidden tests: who passes?</h1>
          <p className="mt-1.5 text-[13.5px] text-white/45">3 runs per task per model · binary pass per run · 15-min cap · no retries · every run in a fresh container</p>

          <div className="mt-8 grid grid-cols-3 gap-5">
            {r.arms.map((a) => (
              <div key={a.id} className="rounded-2xl border border-white/[0.07] bg-white/[0.02] px-6 py-5">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-2 text-[13px] text-white/60"><span className="h-[7px] w-[7px] rounded-full" style={{ background: COLORS[a.id] }} />{SHORT[a.id]}</span>
                  <Badge variant="outline" className="rounded-full border-white/[0.09] px-2 text-[11px] font-normal text-white/40">{HARNESS[a.id]}</Badge>
                </div>
                <div className="mt-4 text-[52px] font-semibold leading-none tracking-[-0.03em] tabular-nums">
                  {(100 * a.pass_rate).toFixed(1)}<span className="text-[28px] text-white/40 ml-0.5">%</span>
                </div>
                <div className="mt-3 text-[13px] text-white/45 tabular-nums">{a.passes} of {a.total} runs passed · median {a.median_wall_s.toFixed(1)} s</div>
              </div>
            ))}
          </div>

          <div className="mt-5 grid grid-cols-[1fr_1.1fr] gap-5">
            <div className="flex flex-col gap-5">
              <Panel title="Pass rate" note="all hidden + visible tests pass">
                <HBars r={r} max={1} value={(a) => a.pass_rate} fmt={(a) => `${a.passes}/${a.total}`} />
              </Panel>
              <Panel title="Median wall time per run" note="includes provider queueing and container start">
                <HBars r={r} max={maxWall} value={(a) => a.median_wall_s} fmt={(a) => `${a.median_wall_s.toFixed(1)} s`} color="rgba(255,255,255,0.28)" />
              </Panel>
            </div>
            <Panel title="Every run" note="filled = pass · ring = fail · runs 1–3 left to right">
              <Table className="text-[12.5px]">
                <TableHeader>
                  <TableRow className="border-white/[0.06] hover:bg-transparent">
                    <TableHead className="h-8 pl-0 text-[11px] font-medium uppercase tracking-[0.08em] text-white/30">task</TableHead>
                    {r.arms.map((a) => <TableHead key={a.id} className="h-8 text-[11px] font-medium uppercase tracking-[0.08em] text-white/30">{SHORT[a.id].split(" ")[0]}</TableHead>)}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {r.tasks.map((t) => (
                    <TableRow key={t} className="border-white/[0.05] hover:bg-transparent">
                      <TableCell className="pl-0 py-[9px] font-mono text-[12px] text-white/60">{t.replace(/^t\d_/, "")}</TableCell>
                      {r.arms.map((a) => {
                        const rs = a.runs.filter((x) => x.task === t).sort((x, y) => x.n - y.n);
                        return (
                          <TableCell key={a.id} className="py-[9px]">
                            <span className="inline-flex items-center gap-[6px]">
                              {rs.map((x) => (
                                <span key={x.n} className="h-[11px] w-[11px] rounded-full"
                                      style={x.outcome === "pass" ? { background: COLORS[a.id] } : { boxShadow: `inset 0 0 0 1.5px ${FAIL}` }} />
                              ))}
                            </span>
                          </TableCell>
                        );
                      })}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Panel>
          </div>

          {log && (
            <div className="mt-5">
              <div className="mb-2.5 flex items-baseline justify-between">
                <div className="text-[13.5px] font-medium text-white/90">Run log · {log.caption}</div>
                <div className="text-[11.5px] text-white/30">render of real log lines, trimmed</div>
              </div>
              <TerminalOutput className="max-w-none" data={log} maxHeight={280} />
            </div>
          )}

          <div className="mt-6 flex justify-between text-[11.5px] text-white/30">
            <span>Numbers rendered from data/results.json. Opus runs in Claude Code; Tinsel and DeepSeek run in OpenCode 1.19.6.</span>
            <span>github.com/mikestangdevs/lab</span>
          </div>
        </main>
      </div>
    </div>
  );
}

function PostCard({ r }: { r: Results }) {
  return (
    <div className="dark" style={{ width: 1200 }}>
      <div id="frame" className="bg-[#0b0b0c] text-white antialiased px-16 py-14 flex flex-col justify-between" style={{ ...FONT, height: 675 }}>
        <div>
        <div className="text-[13px] text-white/35">lab · 2026-12-06 · 8 Python tasks × 3 runs · hidden tests</div>
        <h1 className="mt-3 text-[40px] font-semibold tracking-[-0.025em] leading-[1.1]">Hidden-test pass rate</h1>
        </div>
        <div className="space-y-9">
          {r.arms.map((a) => (
            <div key={a.id}>
              <div className="flex items-baseline justify-between">
                <div className="text-[19px] text-white/85">{SHORT[a.id]} <span className="text-white/35 text-[15px] ml-2">{HARNESS[a.id]}</span></div>
                <div className="text-[19px] tabular-nums"><span className="font-semibold">{a.passes}/{a.total}</span><span className="text-white/35 text-[15px] ml-3">median {a.median_wall_s.toFixed(1)} s/run</span></div>
              </div>
              <div className="mt-3 h-[14px] rounded-full bg-white/[0.05]">
                <div className="h-full rounded-full" style={{ width: `${100 * a.pass_rate}%`, background: COLORS[a.id] }} />
              </div>
            </div>
          ))}
        </div>
        <div className="flex justify-between text-[12.5px] text-white/30">
          <span>pass = every hidden + visible test passes · no retries · 15-min cap · 3 of DeepSeek's 4 fails are one task with ambiguous wording</span>
          <span>github.com/mikestangdevs/lab</span>
        </div>
      </div>
    </div>
  );
}

function TermView({ t }: { t: Term }) {
  return (
    <div className="dark" style={{ width: 1200 }}>
      <div id="frame" className="bg-[#0b0b0c] text-white antialiased px-12 py-10" style={FONT}>
        <div className="text-[12px] text-white/35">lab · free-model shootout · run log</div>
        <div className="mt-2 text-[22px] font-semibold tracking-[-0.02em]">{t.caption}</div>
        <div className="mt-1 mb-5 text-[12.5px] text-white/40">{t.cwd}</div>
        <TerminalOutput className="max-w-none" data={t} maxHeight={900} />
        <div className="mt-4 text-[11.5px] text-white/30">Render of real log lines from this run (long outputs cut, marked “… more lines”). Not a live screenshot.</div>
      </div>
    </div>
  );
}

export default function App() {
  const view = new URLSearchParams(location.search).get("view") ?? "scoreboard";
  const [r, setR] = useState<Results | null>(null);
  const [terms, setTerms] = useState<Term[]>([]);
  useEffect(() => {
    fetch("/results.json").then((x) => x.json()).then(setR);
    fetch("/terms.json").then((x) => (x.ok ? x.json() : [])).then(setTerms).catch(() => setTerms([]));
  }, []);
  if (!r) return null;
  let body: React.ReactNode = null;
  if (view === "scoreboard") body = <Scoreboard r={r} />;
  else if (view === "dashboard") body = <Dashboard r={r} terms={terms} />;
  else if (view === "card") body = <PostCard r={r} />;
  else if (view === "pertask") body = <PerTask r={r} />;
  else if (view.startsWith("grid-")) body = <Grid r={r} arm={view.slice(5)} />;
  else if (view.startsWith("term-")) { const t = terms.find((x) => x.id === view.slice(5)); body = t ? <TermView t={t} /> : null; }
  return <div data-ready={body ? "1" : "0"} id="ready">{body}</div>;
}
