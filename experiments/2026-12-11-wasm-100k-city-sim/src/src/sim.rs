//! Core traffic simulation: Manhattan grid network, signals, roadblocks and
//! IDM car-following agents bucketed per lane (sorted every tick, O(n)).
//!
//! Coordinate system: world metres, x to the right, y DOWN (screen-like).
//! Node (i, j) sits at (MARGIN + i*DX, MARGIN + j*DY).  i = avenue index
//! (vertical roads), j = street index (horizontal roads).
//!
//! A *road* is the undirected link between two adjacent nodes.  Each road has
//! two directed *segments* (seg = road*2 + d; d = 0 runs from the lower-index
//! node towards +x / +y, d = 1 is the reverse).  Each segment has LANES lanes,
//! global lane id = seg*LANES + lane.  Lane 0 is next to the median, lane
//! LANES-1 is at the curb; traffic drives on the right.
//!
//! Agent position `s` is the FRONT bumper distance from the segment's start
//! node centre.  The stop line is at `len - BOX_H`.  Cars traverse the
//! intersection box as the tail [len-BOX_H, len) of one segment followed by the
//! head [0, BOX_H) of the next; the renderer draws that as a Bezier curve.

pub const NX: usize = 24; // avenues (vertical roads, spread along x)
pub const NY: usize = 16; // streets (horizontal roads, spread along y)
pub const DX: f32 = 480.0; // avenue spacing (m)
pub const DY: f32 = 320.0; // street spacing (m)
pub const MARGIN: f32 = 200.0;
pub const LANES: usize = 4; // lanes per direction
pub const LANE_W: f32 = 3.2;
pub const MEDIAN: f32 = 0.6; // half median width
pub const ROAD_HALF: f32 = MEDIAN + LANES as f32 * LANE_W; // 13.4 m
pub const BOX_H: f32 = ROAD_HALF + 1.6; // half intersection box incl. crosswalk

pub const CAR_LEN: f32 = 4.4;
pub const S0: f32 = 2.0; // jam distance
pub const T_HEAD: f32 = 1.2; // safe time headway
pub const A_MAX: f32 = 1.6; // max acceleration
pub const B_COMF: f32 = 2.2; // comfortable braking
pub const B_MAX: f32 = 9.0; // physical braking limit
pub const B_YELLOW: f32 = 3.5; // max decel a driver accepts to stop for yellow
pub const V_NORM: f32 = 17.0; // speed normalisation for render buffer
pub const STOPPED_V: f32 = 1.0; // "near-stopped" threshold for gridlock %
pub const EPS_GAP: f32 = 0.05;

pub const MAX_AGENTS: usize = 262_144;
pub const N_NODES: usize = NX * NY;
pub const N_HROADS: usize = (NX - 1) * NY;
pub const N_VROADS: usize = NX * (NY - 1);
pub const N_ROADS: usize = N_HROADS + N_VROADS;
pub const N_SEGS: usize = N_ROADS * 2;
pub const N_LANES: usize = N_SEGS * LANES;
pub const NONE: u16 = u16::MAX;
const BIG: f32 = 1.0e9;

pub const WORLD_W: f32 = 2.0 * MARGIN + (NX - 1) as f32 * DX;
pub const WORLD_H: f32 = 2.0 * MARGIN + (NY - 1) as f32 * DY;

// signal light states
pub const RED: u8 = 0;
pub const YELLOW: u8 = 1;
pub const GREEN: u8 = 2;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum SignalMode {
    Normal = 0,
    GreenWave = 1,
    AllRed = 2,
    Chaos = 3,
}

impl SignalMode {
    pub fn from_u32(m: u32) -> SignalMode {
        match m {
            1 => SignalMode::GreenWave,
            2 => SignalMode::AllRed,
            3 => SignalMode::Chaos,
            _ => SignalMode::Normal,
        }
    }
}

#[inline]
pub fn node_xy(node: usize) -> (f32, f32) {
    let i = node % NX;
    let j = node / NX;
    (MARGIN + i as f32 * DX, MARGIN + j as f32 * DY)
}

/// Road id from grid coordinates. dir 0 = east (to (gx+1,gy)), 1 = south (to (gx,gy+1)),
/// 2 = west (to (gx-1,gy)), 3 = north (to (gx,gy-1)).  Returns -1 if off-grid.
pub fn road_id(gx: i32, gy: i32, dir: u32) -> i32 {
    let (gx, gy, horiz) = match dir {
        0 => (gx, gy, true),
        1 => (gx, gy, false),
        2 => (gx - 1, gy, true),
        3 => (gx, gy - 1, false),
        _ => return -1,
    };
    if gx < 0 || gy < 0 {
        return -1;
    }
    let (gx, gy) = (gx as usize, gy as usize);
    if horiz {
        if gx + 1 >= NX || gy >= NY {
            return -1;
        }
        (gy * (NX - 1) + gx) as i32
    } else {
        if gx >= NX || gy + 1 >= NY {
            return -1;
        }
        (N_HROADS + gy * NX + gx) as i32
    }
}

/// (node_a, node_b, horizontal) for a road; node_a is the lower-index end.
pub fn road_nodes(r: usize) -> (usize, usize, bool) {
    if r < N_HROADS {
        let j = r / (NX - 1);
        let i = r % (NX - 1);
        (j * NX + i, j * NX + i + 1, true)
    } else {
        let rv = r - N_HROADS;
        let j = rv / NX;
        let i = rv % NX;
        (j * NX + i, (j + 1) * NX + i, false)
    }
}

/// Nearest road to a world point within `tol` metres of its centre line, or -1.
pub fn road_at_world(x: f32, y: f32, tol: f32) -> i32 {
    let fi = (x - MARGIN) / DX;
    let fj = (y - MARGIN) / DY;
    let ni = fi.round().clamp(0.0, (NX - 1) as f32) as i32;
    let nj = fj.round().clamp(0.0, (NY - 1) as f32) as i32;
    let xn = MARGIN + ni as f32 * DX;
    let yn = MARGIN + nj as f32 * DY;
    let dh = (y - yn).abs(); // distance to nearest horizontal road line
    let dv = (x - xn).abs(); // distance to nearest vertical road line
    let x_ok = x >= MARGIN - tol && x <= MARGIN + (NX - 1) as f32 * DX + tol;
    let y_ok = y >= MARGIN - tol && y <= MARGIN + (NY - 1) as f32 * DY + tol;
    let horiz_cand = dh <= tol && x_ok;
    let vert_cand = dv <= tol && y_ok;
    let pick_h = match (horiz_cand, vert_cand) {
        (false, false) => return -1,
        (true, false) => true,
        (false, true) => false,
        // near an intersection: the axis along which we are further from the node wins
        (true, true) => dv >= dh,
    };
    if pick_h {
        let i = fi.floor().clamp(0.0, (NX - 2) as f32) as i32;
        road_id(i, nj, 0)
    } else {
        let j = fj.floor().clamp(0.0, (NY - 2) as f32) as i32;
        road_id(ni, j, 1)
    }
}

#[derive(Clone, Copy, Default)]
pub struct Seg {
    pub from: u16,
    pub to: u16,
    pub x0: f32,
    pub y0: f32,
    pub dx: f32,
    pub dy: f32,
    pub len: f32,
    pub horiz: bool,
}

impl Seg {
    /// World point of lane `lane` at arc length `s`.
    #[inline]
    pub fn point(&self, lane: usize, s: f32) -> (f32, f32) {
        // right-hand normal for y-down coordinates: (-dy, dx)
        let off = MEDIAN + LANE_W * (lane as f32 + 0.5);
        (
            self.x0 + self.dx * s - self.dy * off,
            self.y0 + self.dy * s + self.dx * off,
        )
    }
}

/// xorshift64* PRNG (no crates).
#[derive(Clone)]
pub struct Rng(pub u64);
impl Rng {
    pub fn new(seed: u64) -> Rng {
        let mut z = seed.wrapping_add(0x9E37_79B9_7F4A_7C15);
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^= z >> 31;
        Rng(if z == 0 { 0x1234_5678 } else { z })
    }
    #[inline]
    pub fn next_u32(&mut self) -> u32 {
        let mut x = self.0;
        x ^= x >> 12;
        x ^= x << 25;
        x ^= x >> 27;
        self.0 = x;
        (x.wrapping_mul(0x2545_F491_4F6C_DD1D) >> 32) as u32
    }
    #[inline]
    pub fn f32(&mut self) -> f32 {
        (self.next_u32() >> 8) as f32 * (1.0 / 16_777_216.0)
    }
    #[inline]
    pub fn below(&mut self, n: u32) -> u32 {
        ((self.next_u32() as u64 * n as u64) >> 32) as u32
    }
}

/// Static network + mutable roadblock state.
pub struct Net {
    pub segs: Vec<Seg>,
    pub node_out: Vec<[u16; 4]>,
    pub blocked: Vec<u8>, // per road
    pub n_blocked: u32,
}

impl Net {
    pub fn new() -> Net {
        let mut segs = vec![Seg::default(); N_SEGS];
        let mut node_out = vec![[NONE; 4]; N_NODES];
        for r in 0..N_ROADS {
            let (a, b, horiz) = road_nodes(r);
            for d in 0..2 {
                let (from, to) = if d == 0 { (a, b) } else { (b, a) };
                let (x0, y0) = node_xy(from);
                let (x1, y1) = node_xy(to);
                let len = ((x1 - x0).powi(2) + (y1 - y0).powi(2)).sqrt();
                let seg = r * 2 + d;
                segs[seg] = Seg {
                    from: from as u16,
                    to: to as u16,
                    x0,
                    y0,
                    dx: (x1 - x0) / len,
                    dy: (y1 - y0) / len,
                    len,
                    horiz,
                };
                let slot = node_out[from].iter().position(|&s| s == NONE).unwrap();
                node_out[from][slot] = seg as u16;
            }
        }
        Net { segs, node_out, blocked: vec![0; N_ROADS], n_blocked: 0 }
    }

    #[inline]
    pub fn seg_blocked(&self, seg: u16) -> bool {
        self.blocked[(seg >> 1) as usize] != 0
    }

    pub fn set_blocked(&mut self, road: usize, on: bool) {
        if road >= N_ROADS {
            return;
        }
        let v = on as u8;
        if self.blocked[road] != v {
            self.blocked[road] = v;
            if on {
                self.n_blocked += 1
            } else {
                self.n_blocked -= 1
            }
        }
    }

    /// Pick the next segment at the end of `seg` heading for `dest`
    /// (biased random walk: usually a move that reduces Manhattan distance).
    /// Avoids U-turns and blocked roads; U-turn only as a last resort.
    pub fn choose_next(&self, rng: &mut Rng, seg: u16, dest: &mut u16) -> u16 {
        let sg = &self.segs[seg as usize];
        let node = sg.to as usize;
        if node == *dest as usize {
            *dest = rng.below(N_NODES as u32) as u16;
        }
        let (ni, nj) = ((node % NX) as i32, (node / NX) as i32);
        let (di, dj) = ((*dest as usize % NX) as i32, (*dest as usize / NX) as i32);
        let rev = seg ^ 1;
        let mut all = [NONE; 4];
        let mut good = [NONE; 4];
        let (mut na, mut ng) = (0, 0);
        for &o in &self.node_out[node] {
            if o == NONE || o == rev || self.seg_blocked(o) {
                continue;
            }
            all[na] = o;
            na += 1;
            let t = self.segs[o as usize].to as usize;
            let (ti, tj) = ((t % NX) as i32, (t / NX) as i32);
            if (ti - di).abs() + (tj - dj).abs() < (ni - di).abs() + (nj - dj).abs() {
                good[ng] = o;
                ng += 1;
            }
        }
        if na == 0 {
            return if self.seg_blocked(rev) { NONE } else { rev };
        }
        if ng > 0 && rng.f32() < 0.85 {
            good[rng.below(ng as u32) as usize]
        } else {
            all[rng.below(na as u32) as usize]
        }
    }
}

impl Default for Net {
    fn default() -> Self {
        Net::new()
    }
}

/// Agent state, structure-of-arrays, preallocated to MAX_AGENTS.
pub struct Agents {
    pub s: Vec<f32>,
    pub v: Vec<f32>,
    pub v0: Vec<f32>,
    pub wait: Vec<f32>,
    pub lane: Vec<u32>, // global lane id
    pub next_seg: Vec<u16>,
    pub next_lane: Vec<u8>,
    pub prev_seg: Vec<u16>,
    pub prev_lane: Vec<u8>,
    pub dest: Vec<u16>,
}

impl Agents {
    fn new() -> Agents {
        Agents {
            s: vec![0.0; MAX_AGENTS],
            v: vec![0.0; MAX_AGENTS],
            v0: vec![0.0; MAX_AGENTS],
            wait: vec![0.0; MAX_AGENTS],
            lane: vec![0; MAX_AGENTS],
            next_seg: vec![NONE; MAX_AGENTS],
            next_lane: vec![0; MAX_AGENTS],
            prev_seg: vec![NONE; MAX_AGENTS],
            prev_lane: vec![0; MAX_AGENTS],
            dest: vec![0; MAX_AGENTS],
        }
    }
    fn swap(&mut self, a: usize, b: usize) {
        self.s.swap(a, b);
        self.v.swap(a, b);
        self.v0.swap(a, b);
        self.wait.swap(a, b);
        self.lane.swap(a, b);
        self.next_seg.swap(a, b);
        self.next_lane.swap(a, b);
        self.prev_seg.swap(a, b);
        self.prev_lane.swap(a, b);
        self.dest.swap(a, b);
    }
}

/// Intelligent Driver Model acceleration.
#[inline(always)]
pub fn idm(v: f32, v0: f32, gap: f32, dv: f32) -> f32 {
    let ss = S0 + (v * T_HEAD + v * dv * (1.0 / (2.0 * 1.876_166))).max(0.0); // sqrt(A_MAX*B_COMF)=1.876
    let g = gap.max(0.1);
    let r = v / v0;
    let r2 = r * r;
    let q = ss / g;
    A_MAX * (1.0 - r2 * r2 - q * q)
}

#[inline(always)]
fn idm_free(v: f32, v0: f32) -> f32 {
    let r = v / v0;
    let r2 = r * r;
    A_MAX * (1.0 - r2 * r2)
}

/// Best lane of `next` to merge into: most room at the entry, with a bonus for
/// lanes matching the turn (right turn -> curb lanes, left turn -> median lanes).
#[inline]
fn pick_lane(net: &Net, tail_s: &[f32], cur: u16, next: u16) -> u8 {
    if next == NONE {
        return 0;
    }
    let a = &net.segs[cur as usize];
    let b = &net.segs[next as usize];
    let cross = a.dx * b.dy - a.dy * b.dx; // >0 right turn (y-down), <0 left
    let base = next as usize * LANES;
    let mut best = 0u8;
    let mut best_score = f32::MIN;
    for l in 0..LANES {
        let t = tail_s[base + l].min(200.0);
        let bonus = if cross > 0.5 {
            if l >= LANES / 2 { 25.0 } else { 0.0 }
        } else if cross < -0.5 {
            if l < LANES / 2 { 25.0 } else { 0.0 }
        } else {
            0.0
        };
        // small deterministic jitter to spread ties
        let score = t + bonus + (l as f32) * 0.01;
        if score > best_score {
            best_score = score;
            best = l as u8;
        }
    }
    best
}

pub struct Sim {
    pub n: usize,
    pub net: Net,
    pub ag: Agents,
    pub order: Vec<u32>,
    order_tmp: Vec<u32>,
    pub lane_start: Vec<u32>, // N_LANES + 1
    pub tail_s: Vec<f32>,
    pub tail_v: Vec<f32>,
    counts: Vec<u32>,
    pub mode: SignalMode,
    pub sig: Vec<u8>, // per node: [ew, ns]
    /// Per-intersection signal offset (s) for Normal mode.
    pub offsets: Vec<f32>,
    /// Normal-mode signal plan.
    pub timing: SignalTiming,
    chaos_timer: Vec<f32>,
    chaos_state: Vec<u8>,
    pub t: f64,
    pub rng: Rng,
    pub render: Vec<f32>,
    pub avg_speed: f32,
    pub stopped_frac: f32,
    pub uturns: u64,
    pub transfers: u64,
    pub ticks: u64,
    /// Re-sort agent memory into lane order every N ticks (0 = never).
    /// Note: this permutes agent indices; per-agent identity is not stable.
    pub reorder_every: u64,
    scratch32: Vec<u32>,
    scratch16: Vec<u16>,
    scratch8: Vec<u8>,
}

#[inline]
fn permute_f32(v: &mut [f32], order: &[u32], scratch: &mut [u32]) {
    for (k, &i) in order.iter().enumerate() {
        scratch[k] = v[i as usize].to_bits();
    }
    for k in 0..order.len() {
        v[k] = f32::from_bits(scratch[k]);
    }
}
#[inline]
fn permute<T: Copy>(v: &mut [T], order: &[u32], scratch: &mut [T]) {
    for (k, &i) in order.iter().enumerate() {
        scratch[k] = v[i as usize];
    }
    v[..order.len()].copy_from_slice(&scratch[..order.len()]);
}

impl Sim {
    pub fn new(seed: u64) -> Sim {
        let mut rng = Rng::new(seed);
        let offsets = (0..N_NODES).map(|_| rng.f32() * 60.0).collect();
        let mut sim = Sim {
            n: 0,
            net: Net::new(),
            ag: Agents::new(),
            order: Vec::with_capacity(MAX_AGENTS),
            order_tmp: vec![0; MAX_AGENTS],
            lane_start: vec![0; N_LANES + 1],
            tail_s: vec![BIG; N_LANES],
            tail_v: vec![0.0; N_LANES],
            counts: vec![0; N_LANES + 1],
            mode: SignalMode::Normal,
            sig: vec![0; N_NODES * 2],
            offsets,
            timing: SignalTiming::default(),
            chaos_timer: vec![0.0; N_NODES],
            chaos_state: vec![0; N_NODES],
            t: 0.0,
            rng,
            render: vec![0.0; MAX_AGENTS * 4],
            avg_speed: 0.0,
            stopped_frac: 0.0,
            uturns: 0,
            transfers: 0,
            ticks: 0,
            reorder_every: 16,
            scratch32: vec![0; MAX_AGENTS],
            scratch16: vec![0; MAX_AGENTS],
            scratch8: vec![0; MAX_AGENTS],
        };
        sim.update_signals(0.0);
        sim
    }

    /// Re-evaluate signal states now (after changing `timing` / `offsets`).
    pub fn refresh_signals(&mut self) {
        self.update_signals(0.0);
    }

    pub fn set_mode(&mut self, m: SignalMode) {
        self.mode = m;
        if m == SignalMode::Chaos {
            for t in self.chaos_timer.iter_mut() {
                *t = 0.0;
            }
        }
        self.update_signals(0.0);
    }

    fn update_signals(&mut self, dt: f32) {
        let t = self.t as f32;
        for node in 0..N_NODES {
            let (ew, ns) = match self.mode {
                SignalMode::Normal => {
                    let tm = &self.timing;
                    let c = (t + self.offsets[node]).rem_euclid(tm.cycle());
                    phase_pair_t(c, tm.green_ew, tm.green_ns, tm.yellow, tm.all_red)
                }
                SignalMode::GreenWave => {
                    // Avenues (N-S) get long, progressively offset greens so a
                    // northbound platoon at ~12 m/s meets green after green.
                    let j = node / NX;
                    let tau = DY / 12.0;
                    let c = (t - tau * (NY - 1 - j) as f32).rem_euclid(60.0);
                    // NS first in this cycle
                    let (ns, ew) = phase_pair(c, 34.0, 18.0);
                    (ew, ns)
                }
                SignalMode::AllRed => (RED, RED),
                SignalMode::Chaos => {
                    self.chaos_timer[node] -= dt;
                    if self.chaos_timer[node] <= 0.0 {
                        self.chaos_state[node] = self.rng.below(4) as u8;
                        self.chaos_timer[node] = 1.0 + self.rng.f32() * 11.0;
                    }
                    match self.chaos_state[node] {
                        0 => (GREEN, RED),
                        1 => (RED, GREEN),
                        2 => (YELLOW, YELLOW),
                        _ => (RED, RED),
                    }
                }
            };
            self.sig[node * 2] = ew;
            self.sig[node * 2 + 1] = ns;
        }
    }

    /// Rebuild per-lane buckets (counting sort by lane, then insertion sort by
    /// position descending; nearly sorted from last tick, so ~O(n)).
    pub fn rebuild_buckets(&mut self, from_scratch: bool) {
        let n = self.n;
        if from_scratch || self.order.len() != n {
            self.order.clear();
            self.order.extend(0..n as u32);
        }
        let counts = &mut self.counts;
        for c in counts.iter_mut() {
            *c = 0;
        }
        let lane = &self.ag.lane;
        for &i in &self.order {
            counts[lane[i as usize] as usize + 1] += 1;
        }
        for l in 0..N_LANES {
            counts[l + 1] += counts[l];
        }
        self.lane_start.copy_from_slice(&counts[..]);
        // scatter (stable)
        let tmp = &mut self.order_tmp;
        for &i in &self.order {
            let l = lane[i as usize] as usize;
            tmp[counts[l] as usize] = i;
            counts[l] += 1;
        }
        self.order.copy_from_slice(&tmp[..n]);
        let s = &self.ag.s;
        let v = &self.ag.v;
        for l in 0..N_LANES {
            let a = self.lane_start[l] as usize;
            let b = self.lane_start[l + 1] as usize;
            let bucket = &mut self.order[a..b];
            // insertion sort by s descending (front first)
            for k in 1..bucket.len() {
                let x = bucket[k];
                let xs = s[x as usize];
                let mut m = k;
                while m > 0 && s[bucket[m - 1] as usize] < xs {
                    bucket[m] = bucket[m - 1];
                    m -= 1;
                }
                bucket[m] = x;
            }
            if b > a {
                let last = self.order[b - 1] as usize;
                self.tail_s[l] = s[last];
                self.tail_v[l] = v[last];
            } else {
                self.tail_s[l] = BIG;
                self.tail_v[l] = 0.0;
            }
        }
    }

    /// Physically reorder agent arrays into bucket (lane, position) order so the
    /// per-lane sweep walks memory sequentially (big cache win at 100k+).
    pub fn reorder_agents(&mut self) {
        let n = self.n;
        let order = &self.order[..n];
        let ag = &mut self.ag;
        let s32 = &mut self.scratch32;
        permute_f32(&mut ag.s, order, s32);
        permute_f32(&mut ag.v, order, s32);
        permute_f32(&mut ag.v0, order, s32);
        permute_f32(&mut ag.wait, order, s32);
        permute(&mut ag.lane, order, s32);
        permute(&mut ag.next_seg, order, &mut self.scratch16);
        permute(&mut ag.prev_seg, order, &mut self.scratch16);
        permute(&mut ag.dest, order, &mut self.scratch16);
        permute(&mut ag.next_lane, order, &mut self.scratch8);
        permute(&mut ag.prev_lane, order, &mut self.scratch8);
        for (k, o) in self.order.iter_mut().enumerate() {
            *o = k as u32;
        }
    }

    /// Change the agent count live: adds cars into the largest free gaps of
    /// lanes (never overlapping), or removes random cars.  Returns new count.
    pub fn set_agent_count(&mut self, target: usize) -> usize {
        let target = target.min(MAX_AGENTS);
        if target < self.n {
            let mut k = self.n - target;
            while k > 0 {
                let i = self.rng.below(self.n as u32) as usize;
                let last = self.n - 1;
                self.ag.swap(i, last);
                self.n -= 1;
                k -= 1;
            }
            self.rebuild_buckets(true);
        } else if target > self.n {
            self.add_agents(target - self.n);
        }
        self.reorder_agents();
        self.fill_render();
        self.compute_stats();
        self.n
    }

    fn add_agents(&mut self, k: usize) {
        self.rebuild_buckets(true);
        let mut remaining = k;
        let min_spacing = 2.0 * (CAR_LEN + S0 + 0.5); // front-to-front needed to split a gap
        let mut pos: Vec<(f32, f32)> = Vec::with_capacity(256); // (front s, v) ascending
        for pass in 0..6 {
            if remaining == 0 {
                break;
            }
            let total_usable: f32 = (0..N_LANES)
                .map(|l| self.net.segs[l / LANES].len - 2.0 * BOX_H)
                .sum();
            let want = remaining as f32;
            let start = self.rng.below(N_LANES as u32) as usize;
            for li in 0..N_LANES {
                if remaining == 0 {
                    break;
                }
                let l = (start + li) % N_LANES;
                let seg = (l / LANES) as u16;
                let sg = self.net.segs[seg as usize];
                let usable = sg.len - 2.0 * BOX_H;
                let mut quota = if pass < 2 {
                    // fractional quota with random rounding
                    let q = want * usable / total_usable;
                    let base = q.floor();
                    (base as usize) + (self.rng.f32() < (q - base)) as usize
                } else {
                    remaining
                };
                quota = quota.min(remaining);
                if quota == 0 {
                    continue;
                }
                // existing cars in lane, ascending by s (buckets are front-first)
                pos.clear();
                let a = self.lane_start[l] as usize;
                let b = self.lane_start[l + 1] as usize;
                for k2 in (a..b).rev() {
                    let i = self.order[k2] as usize;
                    pos.push((self.ag.s[i], self.ag.v[i]));
                }
                let mut placed = 0;
                while placed < quota {
                    // boundaries: virtual car fronts
                    let lo = BOX_H + CAR_LEN - (CAR_LEN + S0 + 0.5); // so first car's rear >= BOX_H
                    let hi = sg.len - BOX_H + (CAR_LEN + S0 + 0.5) - 0.5; // front <= stop line - 0.5
                    let mut best_gap = 0.0;
                    let mut best_k = usize::MAX;
                    let mut prev = lo;
                    for k2 in 0..=pos.len() {
                        let next = if k2 < pos.len() { pos[k2].0 } else { hi };
                        // clamp to the usable stretch (cars inside boxes stay out)
                        let g = next.min(hi) - prev.max(lo);
                        if g > best_gap {
                            best_gap = g;
                            best_k = k2;
                        }
                        prev = next;
                    }
                    if best_gap < min_spacing || best_k == usize::MAX {
                        break;
                    }
                    let p_lo = if best_k == 0 { lo } else { pos[best_k - 1].0.max(lo) };
                    let (p_hi, v_hi) = if best_k < pos.len() { pos[best_k] } else { (hi, 8.0) };
                    let p_hi = p_hi.min(hi);
                    let x = 0.5 * (p_lo + p_hi);
                    // spawn at the IDM equilibrium speed for the gap to the car
                    // ahead (free-flowing start), capped so the car can still stop
                    // comfortably at the stop line.
                    let gap = p_hi - CAR_LEN - x;
                    let v_eq = ((gap - S0) / T_HEAD).clamp(0.0, 13.0);
                    let v_stop = (2.0 * B_COMF * (sg.len - BOX_H - x).max(0.0)).sqrt();
                    let v = v_eq.min(v_stop).min(v_hi.max(4.0) + 4.0).max(0.0);
                    pos.insert(best_k, (x, v));
                    let i = self.n;
                    self.spawn(i, l as u32, x, v);
                    self.n += 1;
                    placed += 1;
                }
                remaining -= placed;
            }
            // refresh buckets so the next pass sees the newly added cars
            self.rebuild_buckets(true);
        }
    }

    fn spawn(&mut self, i: usize, lane: u32, s: f32, v: f32) {
        let seg = (lane as usize / LANES) as u16;
        let ag = &mut self.ag;
        ag.s[i] = s;
        ag.v[i] = v;
        ag.v0[i] = 12.0 + self.rng.f32() * 4.5;
        ag.wait[i] = 0.0;
        ag.lane[i] = lane;
        ag.prev_seg[i] = NONE;
        ag.prev_lane[i] = 0;
        let mut dest = self.rng.below(N_NODES as u32) as u16;
        let nx = self.net.choose_next(&mut self.rng, seg, &mut dest);
        ag.dest[i] = dest;
        ag.next_seg[i] = nx;
        ag.next_lane[i] = (self.rng.below(LANES as u32)) as u8;
    }

    /// Advance the simulation by dt seconds.
    pub fn step(&mut self, dt: f32) {
        self.t += dt as f64;
        self.update_signals(dt);
        let Sim { net, ag, order, lane_start, tail_s, tail_v, sig, rng, .. } = self;
        let mut uturns = 0u64;
        let mut transfers = 0u64;
        // U-turn insertions made this tick (not yet in any bucket)
        let mut inserted: Vec<(u32, f32)> = Vec::new();

        for l in 0..N_LANES {
            let a = lane_start[l] as usize;
            let b = lane_start[l + 1] as usize;
            if a == b {
                continue;
            }
            let seg = (l / LANES) as u16;
            let lane_idx = l % LANES;
            let sg = net.segs[seg as usize];
            let len = sg.len;
            let stop_s = len - BOX_H;
            let light = sig[sg.to as usize * 2 + if sg.horiz { 0 } else { 1 }];
            let seg_blocked = net.seg_blocked(seg);
            let wall = len * 0.5 - 3.0; // front bumpers stop here on a blocked segment

            // leader state (old values) and leader's new position
            let mut lead_s_old = 0.0f32;
            let mut lead_v_old = 0.0f32;
            let mut lead_s_new = BIG;
            let mut have_leader = false;

            for k in a..b {
                let i = order[k] as usize;
                let s = ag.s[i];
                let v = ag.v[i];
                let v0 = ag.v0[i];

                // ---- reroute if the segment ahead is blocked / dead end ----
                let ns_ = ag.next_seg[i];
                if ns_ == NONE || net.seg_blocked(ns_) {
                    if s < stop_s {
                        let mut d = ag.dest[i];
                        // re-roll destination so we don't keep choosing into the wall
                        if rng.f32() < 0.5 {
                            d = rng.below(N_NODES as u32) as u16;
                        }
                        let nn = net.choose_next(rng, seg, &mut d);
                        ag.dest[i] = d;
                        ag.next_seg[i] = nn;
                        ag.next_lane[i] = pick_lane(net, tail_s, seg, nn);
                    }
                } else if !have_leader {
                    if s < stop_s && s > len - 150.0 {
                        // approaching: keep aiming at the lane with the most room
                        ag.next_lane[i] = pick_lane(net, tail_s, seg, ns_);
                    } else if ag.wait[i] > 3.0 && v < 0.3 {
                        // stuck at the head of the queue because the target lane is
                        // full: switch lane, and if the whole exit is jammed, sometimes
                        // pick a different exit (dissolves grid deadlock cycles)
                        let nl = ns_ as usize * LANES + ag.next_lane[i] as usize;
                        if tail_s[nl] < CAR_LEN + S0 + 1.0 {
                            let alt = pick_lane(net, tail_s, seg, ns_);
                            let al = ns_ as usize * LANES + alt as usize;
                            if tail_s[al] > tail_s[nl] + CAR_LEN + S0 {
                                ag.next_lane[i] = alt;
                            } else if ag.wait[i] > 6.0 && rng.f32() < 0.03 {
                                let mut d = rng.below(N_NODES as u32) as u16;
                                let nn = net.choose_next(rng, seg, &mut d);
                                ag.dest[i] = d;
                                ag.next_seg[i] = nn;
                                ag.next_lane[i] = pick_lane(net, tail_s, seg, nn);
                                ag.wait[i] = 3.0;
                            }
                        }
                    }
                }
                let next = ag.next_seg[i];

                // ---- accelerations ----
                let mut acc = idm_free(v, v0);
                if have_leader {
                    let gap = lead_s_old - CAR_LEN - s;
                    acc = acc.min(idm(v, v0, gap, v - lead_v_old));
                } else if next != NONE {
                    let nl = next as usize * LANES + ag.next_lane[i] as usize;
                    let ts = tail_s[nl];
                    if ts < 400.0 {
                        let gap = (len - s) + ts - CAR_LEN;
                        acc = acc.min(idm(v, v0, gap, v - tail_v[nl]));
                    }
                }
                // traffic light / dead end / blocked road ahead -> stop line
                if s <= stop_s + 0.3 && len - s < 220.0 {
                    let dist = stop_s - s;
                    let must_stop = light == RED
                        || (light == YELLOW && dist > v * v / (2.0 * B_YELLOW))
                        || next == NONE
                        || net.seg_blocked(next);
                    if must_stop {
                        acc = acc.min(idm(v, v0, dist + 1.2, v));
                    }
                }
                // roadblock wall on this segment
                let before_wall = seg_blocked && s <= wall + 0.01;
                if before_wall {
                    acc = acc.min(idm(v, v0, wall - s + S0, v));
                }
                if acc < -B_MAX {
                    acc = -B_MAX;
                }

                // ---- integrate (ballistic) ----
                let mut nv = v + acc * dt;
                let mut ns = if nv < 0.0 {
                    nv = 0.0;
                    s - 0.5 * v * v / acc
                } else {
                    s + 0.5 * (v + nv) * dt
                };
                if ns < s {
                    ns = s;
                }
                // hard constraints (never overlap, never pass a wall)
                if have_leader {
                    let lim = lead_s_new - CAR_LEN - EPS_GAP;
                    if ns > lim {
                        ns = lim.max(s);
                        nv = nv.min(((ns - s) / dt).max(0.0));
                    }
                }
                if before_wall && ns > wall {
                    ns = wall.max(s);
                    nv = 0.0;
                }

                // remember this car's old state for its follower
                lead_s_old = s;
                lead_v_old = v;
                have_leader = true;

                ag.wait[i] = if nv < 0.3 { ag.wait[i] + dt } else { 0.0 };

                // ---- U-turn when stuck at a roadblock wall ----
                if before_wall && ns > wall - 10.0 && ag.wait[i] > 5.0 {
                    let opp = seg ^ 1;
                    let ms = len - ns + CAR_LEN; // mirrored front bumper
                    let ob = opp as usize * LANES;
                    let mut done = false;
                    for ol in (0..LANES).rev() {
                        let gl = ob + ol;
                        let (oa, obb) = (lane_start[gl] as usize, lane_start[gl + 1] as usize);
                        let mut ok = inserted
                            .iter()
                            .all(|&(il, is)| il as usize != gl || (is - ms).abs() >= CAR_LEN + 12.0);
                        for k3 in oa..obb {
                            let os = ag.s[order[k3] as usize];
                            if (os - ms).abs() < CAR_LEN + 12.0 {
                                ok = false;
                                break;
                            }
                        }
                        if ok {
                            inserted.push((gl as u32, ms));
                            ag.lane[i] = gl as u32;
                            ag.s[i] = ms;
                            ag.v[i] = 0.0;
                            ag.prev_seg[i] = NONE;
                            ag.wait[i] = 0.0;
                            let mut d = rng.below(N_NODES as u32) as u16;
                            let nn = net.choose_next(rng, opp, &mut d);
                            ag.dest[i] = d;
                            ag.next_seg[i] = nn;
                            ag.next_lane[i] = pick_lane(net, tail_s, opp, nn);
                            if ms < tail_s[gl] {
                                tail_s[gl] = ms;
                                tail_v[gl] = 0.0;
                            }
                            done = true;
                            break;
                        }
                    }
                    if done {
                        uturns += 1;
                        // the follower no longer has this car ahead
                        have_leader = false;
                        lead_s_new = BIG;
                        continue;
                    }
                }

                // ---- segment transfer ----
                if ns >= len {
                    if next == NONE {
                        ns = (len - 0.01).max(s);
                        nv = 0.0;
                    } else {
                        let nl = next as usize * LANES + ag.next_lane[i] as usize;
                        let mut sp = ns - len;
                        let lim = tail_s[nl] - CAR_LEN - EPS_GAP;
                        if sp > lim {
                            sp = lim;
                            nv = nv.min(tail_v[nl]);
                        }
                        if sp >= 0.0 {
                            // enter the next segment
                            ag.prev_seg[i] = seg;
                            ag.prev_lane[i] = lane_idx as u8;
                            ag.lane[i] = nl as u32;
                            ag.s[i] = sp;
                            ag.v[i] = nv;
                            tail_s[nl] = sp;
                            tail_v[nl] = nv;
                            let mut d = ag.dest[i];
                            let nn = net.choose_next(rng, next, &mut d);
                            ag.dest[i] = d;
                            ag.next_seg[i] = nn;
                            ag.next_lane[i] = pick_lane(net, tail_s, next, nn);
                            transfers += 1;
                            lead_s_new = ns; // in this segment's coordinates
                            continue;
                        } else {
                            ns = (len + sp).max(s);
                            nv = nv.min(((ns - s) / dt).max(0.0));
                        }
                    }
                }
                ag.s[i] = ns;
                ag.v[i] = nv;
                lead_s_new = ns;
            }
        }
        self.uturns += uturns;
        self.transfers += transfers;
        self.rebuild_buckets(false);
        self.ticks += 1;
        if self.reorder_every > 0 && self.ticks % self.reorder_every == 0 {
            self.reorder_agents();
        }
        self.fill_render();
        self.compute_stats();
    }

    pub fn compute_stats(&mut self) {
        let n = self.n;
        if n == 0 {
            self.avg_speed = 0.0;
            self.stopped_frac = 0.0;
            return;
        }
        let mut sum = 0.0f64;
        let mut stopped = 0usize;
        for &v in &self.ag.v[..n] {
            sum += v as f64;
            stopped += (v < STOPPED_V) as usize;
        }
        self.avg_speed = (sum / n as f64) as f32;
        self.stopped_frac = stopped as f32 / n as f32;
    }

    /// Fill the packed render buffer [x, y, speed_norm, heading] per agent.
    pub fn fill_render(&mut self) {
        let n = self.n;
        let segs = &self.net.segs;
        let ag = &self.ag;
        let out = &mut self.render;
        let half = 0.5 * CAR_LEN;
        for i in 0..n {
            let l = ag.lane[i] as usize;
            let seg = l / LANES;
            let lane = l % LANES;
            let sg = &segs[seg];
            let c = ag.s[i] - half; // car centre
            let (x, y, h);
            if c > sg.len - BOX_H && ag.next_seg[i] != NONE {
                let t = (c - (sg.len - BOX_H)) / (2.0 * BOX_H);
                let r = box_curve(
                    sg,
                    lane,
                    &segs[ag.next_seg[i] as usize],
                    ag.next_lane[i] as usize,
                    t.min(0.5),
                );
                x = r.0;
                y = r.1;
                h = r.2;
            } else if c < BOX_H && ag.prev_seg[i] != NONE {
                let t = 0.5 + c / (2.0 * BOX_H);
                let r = box_curve(
                    &segs[ag.prev_seg[i] as usize],
                    ag.prev_lane[i] as usize,
                    sg,
                    lane,
                    t.clamp(0.0, 1.0),
                );
                x = r.0;
                y = r.1;
                h = r.2;
            } else {
                let p = sg.point(lane, c);
                x = p.0;
                y = p.1;
                h = heading(sg.dx, sg.dy);
            }
            let o = i * 4;
            out[o] = x;
            out[o + 1] = y;
            out[o + 2] = (ag.v[i] * (1.0 / V_NORM)).min(1.0);
            out[o + 3] = h;
        }
    }
}

/// Normal-mode two-phase signal plan (seconds).
#[derive(Clone, Copy, Debug)]
pub struct SignalTiming {
    pub green_ew: f32,
    pub green_ns: f32,
    pub yellow: f32,
    pub all_red: f32,
}

impl Default for SignalTiming {
    fn default() -> Self {
        // Short, equal-split cycle (24 s): measured to give the least gridlock at
        // 100k agents among the plans swept with `examples/tune.rs`.
        SignalTiming { green_ew: 9.0, green_ns: 9.0, yellow: 2.5, all_red: 0.5 }
    }
}

impl SignalTiming {
    pub fn cycle(&self) -> f32 {
        self.green_ew + self.green_ns + 2.0 * (self.yellow + self.all_red)
    }
}

/// (ew, ns) states for a two-phase cycle position `c`: first phase green for
/// g1, 3 s yellow, 1 s all-red, second phase green g2, 3 s yellow, 1 s all-red.
fn phase_pair(c: f32, g1: f32, g2: f32) -> (u8, u8) {
    phase_pair_t(c, g1, g2, 3.0, 1.0)
}

fn phase_pair_t(c: f32, g1: f32, g2: f32, y: f32, ar: f32) -> (u8, u8) {
    let p1_end = g1 + y + ar;
    if c < g1 {
        (GREEN, RED)
    } else if c < g1 + y {
        (YELLOW, RED)
    } else if c < p1_end {
        (RED, RED)
    } else if c < p1_end + g2 {
        (RED, GREEN)
    } else if c < p1_end + g2 + y {
        (RED, YELLOW)
    } else {
        (RED, RED)
    }
}

#[inline]
fn heading(dx: f32, dy: f32) -> f32 {
    // cheap exact for axis-aligned segments
    if dx > 0.5 {
        0.0
    } else if dx < -0.5 {
        core::f32::consts::PI
    } else if dy > 0.0 {
        core::f32::consts::FRAC_PI_2
    } else {
        -core::f32::consts::FRAC_PI_2
    }
}

/// Quadratic Bezier through the intersection box from lane (a, la) at its stop
/// line (t=0) to lane (b, lb) at BOX_H into b (t=1).  Returns (x, y, heading).
fn box_curve(a: &Seg, la: usize, b: &Seg, lb: usize, t: f32) -> (f32, f32, f32) {
    let e = a.point(la, a.len - BOX_H);
    let x = b.point(lb, BOX_H);
    let cross = a.dx * b.dy - a.dy * b.dx;
    let c = if cross.abs() > 0.5 {
        // intersection of the two lane lines
        let wx = x.0 - e.0;
        let wy = x.1 - e.1;
        let u = (wx * b.dy - wy * b.dx) / cross;
        (e.0 + a.dx * u, e.1 + a.dy * u)
    } else if a.dx * b.dx + a.dy * b.dy < 0.0 {
        // U-turn: bulge forward into the box
        let (nx, ny) = node_xy(a.to as usize);
        (nx + a.dx * BOX_H * 0.5, ny + a.dy * BOX_H * 0.5)
    } else {
        (0.5 * (e.0 + x.0), 0.5 * (e.1 + x.1))
    };
    let mt = 1.0 - t;
    let px = mt * mt * e.0 + 2.0 * mt * t * c.0 + t * t * x.0;
    let py = mt * mt * e.1 + 2.0 * mt * t * c.1 + t * t * x.1;
    let tx = mt * (c.0 - e.0) + t * (x.0 - c.0);
    let ty = mt * (c.1 - e.1) + t * (x.1 - c.1);
    (px, py, ty.atan2(tx))
}
