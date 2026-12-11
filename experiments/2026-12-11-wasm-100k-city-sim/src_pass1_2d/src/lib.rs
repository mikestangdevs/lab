//! Zero-crate Rust -> wasm32 city traffic simulator.
//!
//! All exports are plain `extern "C"` functions operating on one global
//! simulation instance; JS reads the render buffer straight out of linear
//! memory via `render_ptr()` / `render_len()` (zero-copy Float32Array view).

pub mod sim;

use core::cell::UnsafeCell;
use sim::*;

struct Global(UnsafeCell<Option<Sim>>);
// wasm32-unknown-unknown is single-threaded; exports are never called concurrently.
unsafe impl Sync for Global {}
static SIM: Global = Global(UnsafeCell::new(None));

#[allow(clippy::mut_from_ref)]
fn sim() -> &'static mut Sim {
    unsafe {
        let slot = &mut *SIM.0.get();
        if slot.is_none() {
            *slot = Some(Sim::new(0xC17E));
        }
        slot.as_mut().unwrap()
    }
}

/// (Re)create the simulation with a seed and agent count.
#[no_mangle]
pub extern "C" fn init(seed: u32, agents: u32) -> u32 {
    unsafe {
        *SIM.0.get() = Some(Sim::new(seed as u64));
    }
    sim().set_agent_count(agents as usize) as u32
}

#[no_mangle]
pub extern "C" fn step(dt: f32) {
    sim().step(dt.clamp(0.0, 0.25));
}

/// Run `n` ticks of `dt` (render buffer reflects the last one).
#[no_mangle]
pub extern "C" fn step_n(n: u32, dt: f32) {
    let s = sim();
    for _ in 0..n {
        s.step(dt.clamp(0.0, 0.25));
    }
}

#[no_mangle]
pub extern "C" fn set_agent_count(n: u32) -> u32 {
    sim().set_agent_count(n as usize) as u32
}
#[no_mangle]
pub extern "C" fn agent_count() -> u32 {
    sim().n as u32
}
#[no_mangle]
pub extern "C" fn max_agents() -> u32 {
    MAX_AGENTS as u32
}

/// Pointer to packed f32 [x, y, speed_norm, heading] * agent_count.
#[no_mangle]
pub extern "C" fn render_ptr() -> *const f32 {
    sim().render.as_ptr()
}
/// Number of f32 values in the render buffer that are valid (4 per agent).
#[no_mangle]
pub extern "C" fn render_len() -> u32 {
    (sim().n * 4) as u32
}

/// 0 normal, 1 green wave, 2 all red, 3 chaos
#[no_mangle]
pub extern "C" fn set_signal_mode(m: u32) {
    sim().set_mode(SignalMode::from_u32(m));
}
#[no_mangle]
pub extern "C" fn signal_mode() -> u32 {
    sim().mode as u32
}
/// Pointer to u8 [ew_state, ns_state] per node (0 red, 1 yellow, 2 green).
#[no_mangle]
pub extern "C" fn signal_ptr() -> *const u8 {
    sim().sig.as_ptr()
}

// ---- roadblocks ----
#[no_mangle]
pub extern "C" fn road_blocked_ptr() -> *const u8 {
    sim().net.blocked.as_ptr()
}
#[no_mangle]
pub extern "C" fn set_road_blocked(road: u32, on: u32) {
    sim().net.set_blocked(road as usize, on != 0);
}
#[no_mangle]
pub extern "C" fn toggle_road(road: u32) -> u32 {
    let s = sim();
    if (road as usize) < N_ROADS {
        let on = s.net.blocked[road as usize] == 0;
        s.net.set_blocked(road as usize, on);
        on as u32
    } else {
        0
    }
}
#[no_mangle]
pub extern "C" fn is_road_blocked(road: u32) -> u32 {
    let s = sim();
    if (road as usize) < N_ROADS {
        s.net.blocked[road as usize] as u32
    } else {
        0
    }
}
#[no_mangle]
pub extern "C" fn clear_roadblocks() {
    let s = sim();
    for r in 0..N_ROADS {
        s.net.set_blocked(r, false);
    }
}
#[no_mangle]
pub extern "C" fn roadblock_count() -> u32 {
    sim().net.n_blocked
}
/// Road id for grid node (gx, gy) and direction 0=E,1=S,2=W,3=N; -1 if none.
#[no_mangle]
pub extern "C" fn road_id_at(gx: i32, gy: i32, dir: u32) -> i32 {
    road_id(gx, gy, dir)
}
/// Nearest road whose centre line is within `tol` metres of (x, y); -1 if none.
#[no_mangle]
pub extern "C" fn road_at(x: f32, y: f32, tol: f32) -> i32 {
    road_at_world(x, y, tol)
}

// ---- stats ----
#[no_mangle]
pub extern "C" fn stat_avg_speed() -> f32 {
    sim().avg_speed
}
#[no_mangle]
pub extern "C" fn stat_stopped_frac() -> f32 {
    sim().stopped_frac
}
#[no_mangle]
pub extern "C" fn sim_time() -> f64 {
    sim().t
}
#[no_mangle]
pub extern "C" fn stat_uturns() -> f64 {
    sim().uturns as f64
}

// ---- geometry constants for the renderer ----
#[no_mangle]
pub extern "C" fn grid_nx() -> u32 {
    NX as u32
}
#[no_mangle]
pub extern "C" fn grid_ny() -> u32 {
    NY as u32
}
#[no_mangle]
pub extern "C" fn grid_dx() -> f32 {
    DX
}
#[no_mangle]
pub extern "C" fn grid_dy() -> f32 {
    DY
}
#[no_mangle]
pub extern "C" fn grid_margin() -> f32 {
    MARGIN
}
#[no_mangle]
pub extern "C" fn world_w() -> f32 {
    WORLD_W
}
#[no_mangle]
pub extern "C" fn world_h() -> f32 {
    WORLD_H
}
#[no_mangle]
pub extern "C" fn lanes_per_dir() -> u32 {
    LANES as u32
}
#[no_mangle]
pub extern "C" fn lane_w() -> f32 {
    LANE_W
}
#[no_mangle]
pub extern "C" fn median_half() -> f32 {
    MEDIAN
}
#[no_mangle]
pub extern "C" fn road_half() -> f32 {
    ROAD_HALF
}
#[no_mangle]
pub extern "C" fn box_half() -> f32 {
    BOX_H
}
#[no_mangle]
pub extern "C" fn num_roads() -> u32 {
    N_ROADS as u32
}
#[no_mangle]
pub extern "C" fn num_hroads() -> u32 {
    N_HROADS as u32
}
#[no_mangle]
pub extern "C" fn car_len() -> f32 {
    CAR_LEN
}
