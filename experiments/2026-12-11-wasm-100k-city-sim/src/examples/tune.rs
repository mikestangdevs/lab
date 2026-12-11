//! Signal-plan / offset sweep for the Normal mode at a given agent count.
//! usage: tune N g_ew g_ns yellow allred offsetmode [secs]
use city::sim::*;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let n: usize = a[1].parse().unwrap();
    let g1: f32 = a[2].parse().unwrap();
    let g2: f32 = a[3].parse().unwrap();
    let y: f32 = a[4].parse().unwrap();
    let ar: f32 = a[5].parse().unwrap();
    let om = a[6].clone();
    let secs: usize = a.get(7).map(|x| x.parse().unwrap()).unwrap_or(120);
    let mut sim = Sim::new(1);
    sim.timing = SignalTiming { green_ew: g1, green_ns: g2, yellow: y, all_red: ar };
    let c = sim.timing.cycle();
    for node in 0..N_NODES {
        let (i, j) = ((node % NX) as f32, (node / NX) as f32);
        sim.offsets[node] = match om.as_str() {
            "sync" => 0.0,
            "checker" => if (i as i32 + j as i32) % 2 == 0 { 0.0 } else { c * 0.5 },
            "diag" => (i * DX + j * DY) / 12.0,
            "rand" => sim.offsets[node] * c / 60.0,
            _ => sim.offsets[node],
        };
    }
    sim.refresh_signals();
    sim.set_agent_count(n);
    if let Ok(v) = std::env::var("V0") {
        let p: Vec<f32> = v.split(',').map(|x| x.parse().unwrap()).collect();
        for i in 0..sim.n { sim.ag.v0[i] = p[0] + sim.rng.f32() * p[1]; }
    }
    let mut line = format!("n={n} g={g1}/{g2} y={y} ar={ar} C={c} off={om}:");
    let mut acc = 0.0; let mut cnt = 0;
    for k in 1..=(secs / 5) {
        for _ in 0..50 { sim.step(0.1); }
        if k % 2 == 0 || k <= 4 { line += &format!(" {:.0}:{:.0}%/{:.0}", sim.t, sim.stopped_frac * 100.0, sim.avg_speed * 3.6); }
        if sim.t > 40.0 { acc += sim.stopped_frac; cnt += 1; }
    }
    // where are the stopped cars?
    let (mut red, mut green, mut head_wait, mut far) = (0, 0, 0, 0);
    let mut lanehist = [0usize; 6];
    for l in 0..N_LANES {
        let a = sim.lane_start[l] as usize; let b = sim.lane_start[l+1] as usize;
        let seg = l / LANES; let sg = sim.net.segs[seg];
        let light = sim.sig[sg.to as usize * 2 + if sg.horiz {0} else {1}];
        let st = (a..b).filter(|&k| sim.ag.v[sim.order[k] as usize] < 1.0).count();
        let frac = if b > a { st as f32 / (b - a) as f32 } else { 0.0 };
        lanehist[((frac * 5.0) as usize).min(5)] += 1;
        for k in a..b { let i = sim.order[k] as usize; if sim.ag.v[i] < 1.0 {
            if light == GREEN { green += 1 } else { red += 1 }
            if k == a { head_wait += 1 }
            if sg.len - sim.ag.s[i] > 150.0 { far += 1 }
        }}
    }
    println!("stopped: red/yellow-lane {red} green-lane {green} queue-heads {head_wait} >150m-from-stopline {far}; lanes by stopped frac (0-20..100%) {lanehist:?}");
    println!("{line}  | mean>40s {:.1}%", acc / cnt as f32 * 100.0);
}
