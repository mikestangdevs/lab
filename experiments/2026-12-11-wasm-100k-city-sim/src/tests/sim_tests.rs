use city::sim::*;
use std::time::Instant;

/// Check every lane bucket: cars sorted front-first and bumper-to-bumper
/// distance never negative (no overlap).
fn assert_no_overlap(sim: &Sim) {
    for l in 0..N_LANES {
        let a = sim.lane_start[l] as usize;
        let b = sim.lane_start[l + 1] as usize;
        for k in a + 1..b {
            let lead = sim.order[k - 1] as usize;
            let fol = sim.order[k] as usize;
            let gap = sim.ag.s[lead] - CAR_LEN - sim.ag.s[fol];
            assert!(
                gap >= -1e-3,
                "overlap in lane {l}: gap {gap} (lead s={}, follower s={}) at t={}",
                sim.ag.s[lead],
                sim.ag.s[fol],
                sim.t
            );
        }
    }
}

fn assert_sane(sim: &Sim) {
    for i in 0..sim.n {
        let v = sim.ag.v[i];
        let s = sim.ag.s[i];
        assert!(v.is_finite() && v >= 0.0 && v < 40.0, "bad speed {v}");
        let seg = sim.ag.lane[i] as usize / LANES;
        let len = sim.net.segs[seg].len;
        assert!(s.is_finite() && s >= -0.01 && s <= len + 0.01, "bad s {s} on len {len}");
        let r = &sim.render[i * 4..i * 4 + 4];
        assert!(r.iter().all(|x| x.is_finite()));
        assert!(r[0] >= 0.0 && r[0] <= WORLD_W && r[1] >= 0.0 && r[1] <= WORLD_H);
    }
}

#[test]
fn network_topology() {
    let net = Net::new();
    assert_eq!(N_ROADS, (NX - 1) * NY + NX * (NY - 1));
    // every node has between 2 (corner) and 4 out segments
    for n in 0..N_NODES {
        let c = net.node_out[n].iter().filter(|&&s| s != NONE).count();
        assert!((2..=4).contains(&c));
    }
    // segment pairs are reverse of each other
    for s in 0..N_SEGS {
        let a = net.segs[s];
        let b = net.segs[s ^ 1];
        assert_eq!(a.from, b.to);
        assert_eq!(a.to, b.from);
    }
    // road ids from grid coordinates round-trip
    assert_eq!(road_id(0, 0, 0), 0);
    assert_eq!(road_id(1, 0, 2), 0);
    assert_eq!(road_id(NX as i32 - 1, 0, 0), -1);
    let r = road_id(3, 4, 1) as usize;
    let (a, b, h) = road_nodes(r);
    assert!(!h);
    assert_eq!(a, 4 * NX + 3);
    assert_eq!(b, 5 * NX + 3);
    assert_eq!(road_id(3, 5, 3) as usize, r);
}

#[test]
fn road_picking_from_world() {
    // middle of horizontal road between node (2,3) and (3,3)
    let x = MARGIN + 2.5 * DX;
    let y = MARGIN + 3.0 * DY + 4.0;
    assert_eq!(road_at_world(x, y, 20.0), road_id(2, 3, 0));
    // middle of vertical road between (5,1) and (5,2)
    let x = MARGIN + 5.0 * DX - 6.0;
    let y = MARGIN + 1.5 * DY;
    assert_eq!(road_at_world(x, y, 20.0), road_id(5, 1, 1));
    // inside a city block -> nothing
    assert_eq!(road_at_world(MARGIN + 0.5 * DX, MARGIN + 0.5 * DY, 20.0), -1);
}

#[test]
fn agent_count_switching() {
    let mut sim = Sim::new(1);
    assert_eq!(sim.set_agent_count(10_000), 10_000);
    assert_no_overlap(&sim);
    for _ in 0..20 {
        sim.step(0.1);
    }
    for &n in &[50_000usize, 100_000, 200_000, 10_000, 100_000] {
        assert_eq!(sim.set_agent_count(n), n, "switch to {n}");
        assert_eq!(sim.order.len(), n);
        assert_no_overlap(&sim);
        assert_sane(&sim);
        for _ in 0..10 {
            sim.step(0.1);
        }
        assert_eq!(sim.n, n);
        assert_no_overlap(&sim);
    }
}

#[test]
fn cars_never_overlap_in_a_lane() {
    let mut sim = Sim::new(7);
    sim.set_agent_count(60_000);
    // add roadblocks and cycle signal modes to stress queues and merges
    for r in (0..N_ROADS).step_by(37) {
        sim.net.set_blocked(r, true);
    }
    for t in 0..1200 {
        if t == 300 {
            sim.set_mode(SignalMode::Chaos);
        }
        if t == 600 {
            sim.set_mode(SignalMode::AllRed);
        }
        if t == 800 {
            sim.set_mode(SignalMode::GreenWave);
        }
        sim.step(0.1);
        if t % 25 == 0 {
            assert_no_overlap(&sim);
            assert_sane(&sim);
        }
    }
    assert_no_overlap(&sim);
    assert!(sim.transfers > 10_000, "cars must actually move between segments");
}

#[test]
fn cars_stop_before_roadblock() {
    let mut sim = Sim::new(3);
    sim.set_agent_count(40_000);
    sim.reorder_every = 0; // keep agent indices stable so we can follow cars
    for _ in 0..50 {
        sim.step(0.1);
    }
    let road = road_id(10, 7, 0) as usize;
    sim.net.set_blocked(road, true);
    let segs = [road * 2, road * 2 + 1];
    let wall_of = |sim: &Sim, seg: usize| sim.net.segs[seg].len * 0.5 - 3.0;
    // cars upstream of the wall (with room to brake) when the block appears
    let mut before: Vec<bool> = (0..sim.n)
        .map(|i| {
            let seg = sim.ag.lane[i] as usize / LANES;
            segs.contains(&seg) && sim.ag.s[i] < wall_of(&sim, seg) - 15.0
        })
        .collect();
    let queued_initially = before.iter().filter(|&&b| b).count();
    assert!(queued_initially > 0);
    let mut uturned = 0;
    for _ in 0..900 {
        let prev_lane: Vec<u32> = sim.ag.lane[..sim.n].to_vec();
        sim.step(0.1);
        for i in 0..sim.n {
            let seg = sim.ag.lane[i] as usize / LANES;
            let on = segs.contains(&seg);
            if before[i] {
                if on && sim.ag.lane[i] / LANES as u32 == prev_lane[i] / LANES as u32 {
                    let s = sim.ag.s[i];
                    assert!(s <= wall_of(&sim, seg) + 1e-3, "car {i} passed the wall: s={s}");
                } else {
                    // left via U-turn onto the opposite direction (past its wall)
                    if on {
                        assert!(sim.ag.s[i] > sim.net.segs[seg].len * 0.5);
                    }
                    uturned += 1;
                    before[i] = false;
                }
            } else if on && sim.ag.s[i] <= wall_of(&sim, seg) {
                // anyone newly upstream of the wall is watched from now on
                before[i] = true;
            }
        }
        if sim.t as i64 % 10 == 0 {
            assert_no_overlap(&sim);
        }
    }
    assert!(uturned > 0, "stuck cars should eventually U-turn away from the wall");
    // traffic reroutes: almost nobody is still entering the blocked road
    let entering = (0..sim.n)
        .filter(|&i| {
            let seg = sim.ag.lane[i] as usize / LANES;
            segs.contains(&seg) && sim.ag.s[i] < 40.0
        })
        .count();
    assert!(entering <= 4, "{entering} cars still entering the blocked road");
}

#[test]
fn queue_forms_at_red_light() {
    let mut sim = Sim::new(11);
    sim.set_agent_count(50_000);
    sim.set_mode(SignalMode::AllRed);
    for _ in 0..900 {
        sim.step(0.1);
    }
    // under all-red, nearly everything stops and nobody sits past a stop line
    // except cars that were already inside an intersection box
    assert!(sim.stopped_frac > 0.9, "stopped frac {}", sim.stopped_frac);
    let mut in_box_front = 0;
    for i in 0..sim.n {
        let seg = sim.ag.lane[i] as usize / LANES;
        let len = sim.net.segs[seg].len;
        if sim.ag.s[i] > len - BOX_H + 0.3 && sim.ag.s[i] < len {
            in_box_front += 1;
        }
    }
    assert!(in_box_front < sim.n / 50, "{in_box_front} cars past stop lines");
    // releasing the signals gets traffic moving again
    sim.set_mode(SignalMode::Normal);
    for _ in 0..600 {
        sim.step(0.1);
    }
    assert!(sim.avg_speed > 1.0, "avg speed after release {}", sim.avg_speed);
}

#[test]
fn step_at_100k_completes() {
    let mut sim = Sim::new(42);
    assert_eq!(sim.set_agent_count(100_000), 100_000);
    let t0 = Instant::now();
    for _ in 0..50 {
        sim.step(0.1);
    }
    let ms = t0.elapsed().as_secs_f64() * 1000.0 / 50.0;
    eprintln!("native step @100k: {ms:.2} ms");
    assert_no_overlap(&sim);
    assert_sane(&sim);
    assert!(sim.avg_speed > 0.5);
}

#[test]
fn rng_is_reasonable() {
    let mut r = Rng::new(5);
    let mut hist = [0u32; 10];
    for _ in 0..100_000 {
        hist[(r.f32() * 10.0) as usize] += 1;
    }
    for h in hist {
        assert!((9_000..11_000).contains(&h));
    }
    for _ in 0..1000 {
        assert!(r.below(7) < 7);
    }
}

#[test]
fn normal_signals_never_conflict_and_cycle() {
    let mut sim = Sim::new(5);
    let cycle = sim.timing.cycle();
    assert!(cycle > 10.0 && cycle < 120.0);
    let mut seen_ew = false;
    let mut seen_ns = false;
    for _ in 0..(cycle * 10.0) as usize + 10 {
        sim.step(0.1);
        for node in 0..N_NODES {
            let (ew, ns) = (sim.sig[node * 2], sim.sig[node * 2 + 1]);
            assert!(ew == RED || ns == RED, "conflicting phases at node {node}: {ew}/{ns}");
            seen_ew |= ew == GREEN;
            seen_ns |= ns == GREEN;
        }
    }
    assert!(seen_ew && seen_ns, "both axes must get green within one cycle");
}
