//! Native diagnostic: long run to check that the network never locks up.
use city::sim::*;
fn main() {
    for &n in &[100_000usize, 200_000] {
        let mut sim = Sim::new(9);
        sim.set_agent_count(n);
        let mut line = format!("n={n}:");
        for k in 1..=10 {
            for _ in 0..600 { sim.step(0.1); }
            line += &format!(" {:.0}s:{:.1}km/h/{:.0}%", sim.t, sim.avg_speed * 3.6, sim.stopped_frac * 100.0);
            let _ = k;
        }
        println!("{line}");
    }
}
