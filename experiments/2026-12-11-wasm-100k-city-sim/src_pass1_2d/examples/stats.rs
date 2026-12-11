//! Native diagnostic: macroscopic stats over time per agent count / signal mode.
use city::sim::*;
use std::time::Instant;
fn main() {
    for &n in &[10_000usize, 50_000, 100_000, 200_000] {
        let mut sim = Sim::new(1);
        let got = sim.set_agent_count(n);
        let t0 = Instant::now();
        let mut line = format!("n={got:>6}:");
        for k in 0..12 {
            for _ in 0..100 { sim.step(0.1); }
            if k % 2 == 1 {
                line += &format!(" [{:>4.0}s {:>4.1}km/h {:>4.1}%]", sim.t, sim.avg_speed * 3.6, sim.stopped_frac * 100.0);
            }
        }
        let ms = t0.elapsed().as_secs_f64() * 1000.0 / 1200.0;
        println!("{line}  step {ms:.2} ms  uturns {}", sim.uturns);
    }
    for mode in [SignalMode::GreenWave, SignalMode::Chaos, SignalMode::AllRed] {
        let mut sim = Sim::new(1);
        sim.set_agent_count(100_000);
        sim.set_mode(mode);
        for _ in 0..1200 { sim.step(0.1); }
        println!("{mode:?} @100k after 120s: {:.1} km/h, {:.1}% stopped", sim.avg_speed * 3.6, sim.stopped_frac * 100.0);
    }
}
