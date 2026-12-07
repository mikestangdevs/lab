// "The harness myth, tested". Claim numbers quoted from x.com/LatentOperatorX/status/2128981653091705027 (posted 2026-12-04);
// everything on the right and in the strip is computed from results.json.
type Arm = { n: number; passed: number; grid: Record<string, number[]> };

const C = { green: "#7fbf8e", blue: "#7fa7d9", salmon: "#e08f7f", sand: "#d4bc8a", purple: "#a993d6" };
const DS = [
  { id: "ds-freehand", name: "FreeHand", color: C.sand },
  { id: "ds-hermes", name: "Hermes", color: C.green },
  { id: "ds-opencode", name: "OpenCode", color: C.blue },
  { id: "ds-claude", name: "Claude Code", color: C.purple },
];
const SANS = "Geist, Inter, ui-sans-serif, system-ui, sans-serif";
const MONO = "'Geist Mono', ui-monospace, SFMono-Regular, monospace";
const dim = (a: number) => `rgba(255,255,255,${a})`;

export function MythCard({ r, wide }: { r: Record<string, Arm>; wide: boolean }) {
  const W = wide ? 1280 : 1024, H = wide ? 720 : 1024;
  const o = r["opus-claude"];
  const tasks = Object.keys(o.grid);
  const arms = ["opus-claude", ...DS.map((d) => d.id)];
  const fixedBy = (t: string) => arms.reduce((k, a) => k + r[a].grid[t].reduce((x, y) => x + y, 0), 0);
  const dead = tasks.filter((t) => fixedBy(t) === 0);
  const dsVals = DS.map((d) => r[d.id].passed), lo = Math.min(...dsVals), hi = Math.max(...dsVals), N = o.n;
  const s = wide
    ? { pad: "30px 40px", title: 40, kick: 11.5, cardT: 15, cardS: 12.5, big: 88, bigU: 20, lab: 15, val: 16, bar: 18, rowH: 36, gap: 16, cardPad: "18px 22px", sq: 40, sqLab: 10, foot: 10.5, labW: 124 }
    : { pad: "44px 40px", title: 52, kick: 12, cardT: 16, cardS: 14, big: 96, bigU: 26, lab: 17, val: 18, bar: 22, rowH: 42, gap: 18, cardPad: "22px 24px", sq: 52, sqLab: 10.5, foot: 11.5, labW: 130 };
  const card = { border: "1px solid #262628", borderRadius: 18, padding: s.cardPad, boxSizing: "border-box" as const, overflow: "hidden" as const, display: "flex", flexDirection: "column" as const };
  const Track = ({ frac, color, label, value, labColor }: { frac: number; color: string; label: string; value: string; labColor?: string }) => (
    <div className="grid items-center" style={{ gridTemplateColumns: `${s.labW}px 1fr 54px`, columnGap: 10, height: s.rowH }}>
      <div className="whitespace-nowrap" style={{ fontSize: s.lab, color: labColor ?? dim(0.8) }}>{label}</div>
      <div className="relative" style={{ height: s.bar }}>
        <div className="absolute inset-0 rounded-full" style={{ background: "#161618" }} />
        <div className="absolute left-0 top-0 bottom-0 rounded-full" style={{ width: `${frac * 100}%`, background: color }} />
      </div>
      <div className="text-right" style={{ fontFamily: MONO, fontSize: s.val, fontWeight: 600, color: labColor ?? "#fff" }}>{value}</div>
    </div>
  );
  const Axis = ({ ticks, max, unit }: { ticks: number[]; max: number; unit: string }) => (
    <div className="grid" style={{ gridTemplateColumns: `${s.labW}px 1fr 54px`, columnGap: 10, marginTop: 6 }}>
      <div style={{ fontFamily: MONO, fontSize: s.kick - 1, color: dim(0.38) }}>{unit}</div>
      <div className="relative" style={{ height: 14 }}>
        {ticks.map((t) => <span key={t} className="absolute" style={{ left: `${(100 * t) / max}%`, transform: `translateX(${t === 0 ? "0" : t === max ? "-100%" : "-50%"})`, fontFamily: MONO, fontSize: s.kick - 1, color: dim(0.38) }}>{t}</span>)}
      </div>
      <div />
    </div>
  );
  const Kicker = ({ t }: { t: string }) => <div style={{ fontFamily: MONO, fontSize: s.kick, letterSpacing: "0.08em", textTransform: "uppercase", color: dim(0.45) }}>{t}</div>;

  const Claim = (
    <div style={{ ...card, flexDirection: "row", alignItems: "center", gap: wide ? 18 : 16, padding: wide ? "12px 22px" : "16px 24px", background: "#0b0b0c" }}>
      <div style={{ fontFamily: MONO, fontSize: s.kick, letterSpacing: "0.08em", textTransform: "uppercase", color: dim(0.45) }}>The claim</div>
      <div className="whitespace-nowrap" style={{ fontSize: wide ? 26 : 28, fontWeight: 600, letterSpacing: "-0.03em", color: dim(0.85) }}>2.8 → 8.8<span style={{ fontFamily: MONO, fontSize: wide ? 14 : 15, fontWeight: 400, color: dim(0.45), marginLeft: 6 }}>/ 10</span></div>
      <div style={{ fontSize: wide ? 14 : 14.5, color: dim(0.6), lineHeight: 1.35 }}>from a harness swap, same model<br /><span style={{ color: dim(0.42) }}>1 Three.js demo · @LatentOperatorX</span></div>
    </div>
  );
  const lx = (v: number) => `calc(${s.labW + 10}px + (100% - ${s.labW + 10 + 64}px) * ${v / N})`;
  const Real = (
    <div style={{ ...card, flex: 1, ...(wide ? { flexDirection: "row", gap: 36, alignItems: "stretch" } : {}) }}>
      <div style={wide ? { width: 340, flexShrink: 0, display: "flex", flexDirection: "column" } : {}}>
      <Kicker t="On real bugs" />
      <div style={{ fontSize: s.cardT, fontWeight: 600, marginTop: 6 }}>10 real Python bugs · hidden tests · 150 runs</div>
      <div style={{ fontSize: s.cardS, color: dim(0.5), marginTop: 3 }}>4 harnesses, same model (DeepSeek V4.1 Flash)</div>
      <div className={wide ? "whitespace-nowrap" : "flex items-baseline whitespace-nowrap"} style={{ marginTop: wide ? 18 : 22, gap: 10 }}>
        <span style={{ fontSize: s.big, fontWeight: 600, letterSpacing: "-0.04em", lineHeight: 1 }}>{lo}–{hi}</span>
        <span style={{ fontFamily: MONO, fontSize: s.bigU, color: dim(0.45), ...(wide ? { display: "block", marginTop: 6 } : {}) }}>/ {N} fixed</span>
      </div>
      {wide && <div style={{ marginTop: "auto", fontFamily: MONO, fontSize: s.kick - 0.5, color: dim(0.4), lineHeight: 1.5 }}>3 runs per bug per contender<br />fixed = maintainers' hidden tests pass</div>}
      </div>
      <div className="relative" style={{ marginTop: wide ? 0 : 20, paddingTop: wide ? 26 : 30, ...(wide ? { flex: 1, alignSelf: "center" } : {}) }}>
        {/* bracket over the DeepSeek spread */}
        <div className="absolute" style={{ top: 0, left: lx(lo), width: `calc((100% - ${s.labW + 10 + 64}px) * ${(hi - lo) / N})`, height: wide ? 26 : 30 }}>
          <div className="absolute whitespace-nowrap" style={{ bottom: 10, left: "50%", transform: "translateX(-50%)", fontFamily: MONO, fontSize: s.kick + 1.5, color: "#fff", fontWeight: 600 }}>harness: {hi - lo} bugs</div>
          <div className="absolute left-0 right-0" style={{ bottom: 2, height: 6, borderTop: "1.5px solid rgba(255,255,255,0.8)", borderLeft: "1.5px solid rgba(255,255,255,0.8)", borderRight: "1.5px solid rgba(255,255,255,0.8)" }} />
        </div>
        <div className="absolute" style={{ top: wide ? 26 : 30, height: DS.length * s.rowH + (DS.length - 1) * (wide ? 3 : 4), left: lx(lo), width: `calc((100% - ${s.labW + 10 + 64}px) * ${(hi - lo) / N})`,
             background: "rgba(255,255,255,0.07)", borderLeft: "1px dashed rgba(255,255,255,0.45)", borderRight: "1px dashed rgba(255,255,255,0.45)", zIndex: 1 }} />
        {DS.map((d, i) => <div key={d.id} style={{ marginTop: i ? (wide ? 3 : 4) : 0 }}><Track label={d.name} frac={r[d.id].passed / N} color={d.color} value={`${r[d.id].passed}`} /></div>)}
        <div style={{ height: wide ? 8 : 10 }} />
        <Track label="Opus 5.5" frac={o.passed / N} color={C.salmon} value={`${o.passed}`} labColor={C.salmon} />
        <Axis ticks={[0, 10, 20, 30]} max={N} unit="bugs fixed" />
      </div>
      {!wide && <div style={{ marginTop: "auto", paddingTop: 12, fontFamily: MONO, fontSize: s.kick, color: dim(0.4) }}>3 runs per bug per contender · fixed = maintainers' hidden tests pass</div>}
    </div>
  );
  const Strip = (
    <div style={{ ...card, flexDirection: "row", alignItems: "center", gap: wide ? 24 : 20, padding: wide ? "14px 22px" : "18px 24px" }}>
      <div style={{ flex: wide ? "0 0 300px" : "0 0 230px" }}>
        <div style={{ fontSize: wide ? 20 : 22, fontWeight: 600, letterSpacing: "-0.02em", lineHeight: 1.15 }}>{dead.length} of {tasks.length} bugs: nobody fixed them.</div>
        <div style={{ fontSize: wide ? 14 : 15, color: C.salmon, marginTop: 4 }}>Opus included.</div>
        <div style={{ fontFamily: MONO, fontSize: s.sqLab, color: dim(0.4), marginTop: 6 }}>✓ = fixed at least once</div>
      </div>
      <div className="grid" style={{ flex: 1, gridTemplateColumns: `repeat(${tasks.length}, 1fr)`, columnGap: wide ? 8 : 6 }}>
        {tasks.map((t) => { const d = dead.includes(t); const [repo, num] = t.split(/-(?=\d+$)/); return (
          <div key={t} className="flex flex-col items-center">
            <div className="grid place-items-center" style={{ width: s.sq, height: s.sq, borderRadius: 8, boxSizing: "border-box",
                 ...(d ? { border: "1.5px dashed rgba(255,255,255,0.3)", color: dim(0.45) } : { background: "#2a2a2e", color: dim(0.9) }),
                 fontFamily: MONO, fontSize: s.sq * 0.36 }}>{d ? "✕" : "✓"}</div>
            <div className="text-center" style={{ fontFamily: MONO, fontSize: s.sqLab, lineHeight: 1.2, marginTop: 5, color: d ? dim(0.75) : dim(0.38) }}>
              <div className="whitespace-nowrap">{repo.replace("markdown-it", "md-it")}</div><div>#{num}</div></div>
          </div>); })}
      </div>
    </div>
  );
  return (
    <div id="frame" style={{ width: W, height: H, background: "#000", color: "#fff", fontFamily: SANS, fontFeatureSettings: "'tnum' 1",
                              padding: s.pad, display: "flex", flexDirection: "column", boxSizing: "border-box" }}>
      <div style={{ fontSize: s.title, fontWeight: 600, letterSpacing: "-0.035em", lineHeight: 1.05 }}>The harness myth, tested</div>
      <div style={{ marginTop: wide ? 16 : 24 }}>{Claim}</div>
      <div style={{ flex: 1, minHeight: 0, marginTop: s.gap, display: "flex" }}><div style={{ flex: 1, display: "flex" }}>{Real}</div></div>
      <div style={{ marginTop: s.gap }}>{Strip}</div>
      <div style={{ paddingTop: 14, fontFamily: MONO, fontSize: s.foot, color: dim(0.42) }}>DeepSeek V4.1 Flash, self-hosted · 3 runs/bug · no web · github.com/mikestangdevs/lab</div>
    </div>
  );
}
