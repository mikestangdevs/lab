//! Gridlock settling measurement for the default Normal-mode city.
//! Gridlock % = share of agents below 1 m/s (same metric as the HUD).
//! usage: cargo run --release --example settle
use city::sim::*;

fn run(n: usize, seed: u64, legacy: bool) -> Vec<(f64, f32, f32)> {
    let mut sim = Sim::new(seed);
    if legacy {
        // the pass-1 plan: 56 s cycle, 24 s green / 3 s yellow / 1 s all-red per axis
        sim.timing = SignalTiming { green_ew: 24.0, green_ns: 24.0, yellow: 3.0, all_red: 1.0 };
        sim.refresh_signals();
    }
    sim.set_agent_count(n);
    let mut out = vec![(0.0, sim.stopped_frac, sim.avg_speed)];
    for _ in 0..3000 {
        sim.step(0.1);
        out.push((sim.t, sim.stopped_frac, sim.avg_speed));
    }
    out
}

fn main() {
    let marks = [5.0, 10.0, 15.0, 20.0, 30.0, 60.0, 120.0, 300.0];
    for &n in &[100_000usize, 200_000] {
        for legacy in [false, true] {
            let mut rows = Vec::new();
            for seed in [1u64, 2, 3] {
                rows.push(run(n, seed, legacy));
            }
            let at = |t: f64| -> (f32, f32) {
                let k = (t * 10.0).round() as usize;
                let g = rows.iter().map(|r| r[k].1).sum::<f32>() / rows.len() as f32;
                let v = rows.iter().map(|r| r[k].2).sum::<f32>() / rows.len() as f32;
                (g * 100.0, v * 3.6)
            };
            let win = |a: f64, b: f64| -> f32 {
                let (ka, kb) = ((a * 10.0) as usize, (b * 10.0) as usize);
                let mut s = 0.0;
                for r in &rows { s += r[ka..=kb].iter().map(|x| x.1).sum::<f32>() / (kb - ka + 1) as f32; }
                s / rows.len() as f32 * 100.0
            };
            let mut line = format!("{:>6} {:<22}", n, if legacy { "legacy 56s plan" } else { "default 24s plan" });
            for &t in &marks { let (g, v) = at(t); line += &format!(" {:>4.0}s {:>4.1}%/{:>4.1}", t, g, v); }
            line += &format!(" | mean 10-20s {:.1}%  mean 60-300s {:.1}%", win(10.0, 20.0), win(60.0, 300.0));
            println!("{line}");
        }
    }
}
