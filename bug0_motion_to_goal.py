"""
Minimal "Motion to Goal" behavior for HamBot with hardened PD wall-follow.

This version incorporates:
  ? Safer wall-follow exit that checks goal centering and line-of-sight before handing control back.
  ? Shared LIDAR scans per main-loop iteration so distance decisions are consistent.
  ? Proportional spin commands when aligning to the goal instead of bang-bang ?RPM turns.
"""

import time
from dataclasses import dataclass
from robot_systems.robot import HamBot

# === CONFIG ===
TARGET_RGB = (255, 0, 143)       # <-- replace with your picked (R, G, B)
COLOR_TOL = 0.14                 # fractional tol in [0..1]
MIN_BOX_AREA = 100               # ignore tiny specks
CENTER_TOL_PX = 80               # how close (in px) the landmark cx must be to image center
SEARCH_TURN_RPM = 12             # slow spin while searching
ALIGN_TURN_RPM = 15              # gentle nudge to center target

BASE_RPM = 35                    # simple constant forward speed
TURN_BIAS_MAX = 10
ERR_ARC_HALF_PX = 400

STOP_DISTANCE_M = 0.25           # success distance to goal/obstacle (meters)

# LIDAR indices around 180? = front (see lidar.py)
FRONT_SECTOR = range(170, 190)

# Left side sectors (front ? 180?, left ? 90?, left diagonal ? 135?)
LEFT_SECTOR = range(78, 103)
LEFT_DIAG = 135

LIDAR_MM_TO_M = 1.0 / 1000.0     # convert mm ? m

OBSTACLE_TRIGGER_M = 0.50
LOS_CLEAR_M = 0.45

# Left-wall PD follow (tuned)
WF_TARGET_DIST_M = 0.35          # desired gap to left wall (tune to your maze)
# PD gains are set inside wall_follow_left()

ACQUIRE_SPIN_RPM = 6             # gentle left spin while acquiring the wall
LATCH_LEFT_M = 0.70              # start PID once left wall is within this range OR diagonal gets small

# --- Exit wall-follow when goal is clearly visible ---
GOAL_MIN_AREA_FOR_EXIT = 1800    # px^2 (unused now; we eagerly exit on any decent sighting)
GOAL_CENTER_TOL_PX     = 140     # px (how centered is ?good enough?)
REENTER_COOLDOWN_S     = 1.2     # s (don?t jump back into WF immediately)
_last_exit_ts = 0.0

CAM_FOV_DEG = 62.0

# --- Vision hysteresis (goal lock) ---
GOAL_LOCK_GRACE_S = 1.2
GOAL_MISS_FRAME_N = 3
MIN_LOCK_AREA     = 600
LOCK_CENTER_TOL   = int(1.5 * CENTER_TOL_PX)


# ----------------------------
# PID
# ----------------------------
@dataclass
class PID:
    kp: float
    ki: float
    kd: float
    i_clamp: float = 0.0
    d_on_measurement: bool = True

    # internal state
    integ: float = 0.0
    prev: float = 0.0
    has_prev: bool = False

    def reset(self):
        self.integ = 0.0
        self.prev = 0.0
        self.has_prev = False

    def step(self, error: float, meas: float | None, dt: float) -> float:
        # P
        p = self.kp * error
        # I
        self.integ += error * dt
        if self.i_clamp > 0:
            self.integ = max(-self.i_clamp, min(self.i_clamp, self.integ))
        i = self.ki * self.integ
        # D
        if self.has_prev:
            if self.d_on_measurement and meas is not None:
                d = -self.kd * ((meas - self.prev) / max(1e-3, dt))
            else:
                d = self.kd * ((error - self.prev) / max(1e-3, dt))
        else:
            d = 0.0
            self.has_prev = True
        self.prev = meas if (self.d_on_measurement and meas is not None) else error
        return p + i + d


# ----------------------------
# LIDAR helpers
# ----------------------------
def _min_sector_m(scan, sector) -> float | None:
    if scan in (-1, None):
        return None
    vals = [scan[i] for i in sector if 0 < scan[i] < 8000]
    return (min(vals) * LIDAR_MM_TO_M) if vals else None


def _at_idx_m(scan, idx) -> float | None:
    if scan in (-1, None):
        return None
    v = scan[idx]
    return (v * LIDAR_MM_TO_M) if 0 < v < 8000 else None


# --- robust left distance: median + EMA (call every loop) ---
def _robust_left_m(scan, ema_state: dict, alpha=0.5) -> float | None:
    if scan in (-1, None):
        return None
    vals = [scan[i] for i in LEFT_SECTOR if 0 < scan[i] < 8000]
    if not vals:
        return None
    vals.sort()
    med = vals[len(vals) // 2] * LIDAR_MM_TO_M
    # initialize EMA
    if "ema" not in ema_state or ema_state["ema"] is None:
        ema_state["ema"] = med
        return med
    ema_state["ema"] = alpha * med + (1 - alpha) * ema_state["ema"]
    return ema_state["ema"]


# ----------------------------
# Left-wall follow (hardened PD) ? exits eagerly on goal sighting
# ----------------------------
def wall_follow_left(hb: HamBot):
    """
    Left-wall follow until a goal sighting appears (eager exit).
    Hardened PD controller with robust distance and speed scaling.
    """
    # === gains (start here; then fine-tune) ===
    WF_BASE = 18                 # lower base so steer can ?win?
    KP, KI, KD = 1.2, 0.0, 0.03  # PD first; add small KI later if needed
    MAX_STEER = 14               # more authority than before
    EMA_ALPHA = 0.5              # 0.4?0.6 typical

    pid = PID(KP, KI, KD, i_clamp=0.0, d_on_measurement=True)
    last_t = time.monotonic()

    # filter state
    left_filt = {"ema": None}

    # acquire spin (consistent left/CCW)
    ACQ_RPM = ACQUIRE_SPIN_RPM
    phase = "ACQUIRE"

    while True:
        now = time.monotonic()
        dt = max(1e-3, now - last_t)
        last_t = now

        scan = hb.get_range_image()
        d_front = _min_sector_m(scan, FRONT_SECTOR)
        # robust left distance
        d_left = _robust_left_m(scan, left_filt, alpha=EMA_ALPHA)
        d_diag = _at_idx_m(scan, LEFT_DIAG)

        # --- Eager exit: any decent sighting ? hand back immediately ---
        detections = hb.camera.find_landmarks(min_area=MIN_BOX_AREA)
        if detections:
            lm = max(detections, key=lambda d: d.width * d.height)
            if (lm.width * lm.height) >= MIN_LOCK_AREA:
                frame = hb.camera.get_frame(copy=False)
                cx_img = frame.shape[1] // 2 if frame is not None else None
                centered = (cx_img is None) or (abs(lm.x - cx_img) <= GOAL_CENTER_TOL_PX)
                los_clear = (d_front is None) or (d_front > LOS_CLEAR_M)
                if centered and los_clear:
                    hb.set_left_motor_speed(WF_BASE)
                    hb.set_right_motor_speed(WF_BASE)
                    global _last_exit_ts
                    _last_exit_ts = time.monotonic()
                    return

        # ------------ PHASE 1: ACQUIRE THE LEFT WALL ------------
        if phase == "ACQUIRE":
            left_seen = (d_left is not None and d_left < LATCH_LEFT_M)
            diag_tight = (d_diag is not None and d_diag < LATCH_LEFT_M)
            if left_seen or diag_tight:
                pid.reset()
                phase = "FOLLOW"
            else:
                # spin CCW to find left wall
                hb.set_left_motor_speed(-ACQ_RPM)
                hb.set_right_motor_speed(+ACQ_RPM)
                time.sleep(0.02)
                continue

        # ------------ PHASE 2: PD FOLLOW (LEFT WALL) ------------
        if d_left is None:
            # lost wall; keep CCW spin to re-acquire
            hb.set_left_motor_speed(-ACQ_RPM)
            hb.set_right_motor_speed(+ACQ_RPM)
            time.sleep(0.02)
            continue

        # error: positive when too far from LEFT wall ? must turn LEFT
        error = d_left - WF_TARGET_DIST_M

        # corner anticipation (mild)
        if d_diag is not None and d_diag < (WF_TARGET_DIST_M + 0.06):
            error += 0.15 * (WF_TARGET_DIST_M - d_diag)

        # PD with derivative on measurement (since setpoint fixed)
        u = pid.step(error=error, meas=d_left, dt=dt)

        # map controller to steer bias; clamp
        bias = max(-MAX_STEER, min(MAX_STEER, u * 40.0))  # 40.0 maps meters?RPM; tune if too twitchy

        # reduce forward speed when way off to let steer ?bite?
        err_mag = abs(error)
        f_scale = 1.0
        if err_mag > 0.12:      # >12 cm off
            f_scale = 0.55
        elif err_mag > 0.07:    # 7?12 cm off
            f_scale = 0.75

        # slow if front getting tight
        if d_front is not None and d_front < 0.40:
            f_scale *= 0.7

        base = WF_BASE * f_scale
        l_cmd = base - bias
        r_cmd = base + bias

        # DEBUG: watch the signs/authority in one glance
        print(
            f"[WF] dF={None if d_front is None else f'{d_front:.2f}'} "
            f"dL={d_left:.2f} err={error:+.3f} u={u:+.3f} "
            f"bias={bias:+.2f} base={base:.1f} -> L={l_cmd:.1f} R={r_cmd:.1f}"
        )

        hb.set_left_motor_speed(l_cmd)
        hb.set_right_motor_speed(r_cmd)
        time.sleep(0.02)


# ----------------------------
# Distance helpers
# ----------------------------
def front_distance_m(hb: HamBot, scan=None) -> float | None:
    scan = hb.get_range_image() if scan is None else scan
    if scan in (-1, None):
        return None
    vals_mm = [scan[i] for i in FRONT_SECTOR if 0 < scan[i] < 8_000]  # filter invalid/-1 and crazy far
    if not vals_mm:
        return None
    return min(vals_mm) * LIDAR_MM_TO_M


def distance_along_goal_ray_m(
    hb: HamBot,
    err_px: int,
    img_width: int,
    half_window_deg: int = 2,
    scan=None,
) -> float | None:
    """Pixel error -> camera bearing -> LIDAR sector min distance."""
    bearing_deg = (err_px / max(1.0, float(img_width))) * CAM_FOV_DEG
    center_idx = int(round(180 + bearing_deg)) % 360
    scan = hb.get_range_image() if scan is None else scan
    if scan in (-1, None):
        return None

    start_idx = (center_idx - half_window_deg) % 360
    stop_idx = (center_idx + half_window_deg) % 360

    if start_idx <= stop_idx:
        idxs = range(start_idx, stop_idx + 1)
    else:
        idxs = list(range(start_idx, 360)) + list(range(0, stop_idx + 1))

    vals = [scan[i] for i in idxs if 0 < scan[i] < 8000]

    if not vals:
        return None
    return min(vals) * LIDAR_MM_TO_M


# ----------------------------
# Main (Motion-to-Goal loop)
# ----------------------------
def main():
    hb = HamBot(lidar_enabled=True, camera_enabled=True)

    # Camera: look for our goal color
    hb.camera.set_target_colors(TARGET_RGB, tolerance=COLOR_TOL)

    try:
        print("State: SEARCH / MOTION-TO-GOAL")

        # Image center
        frame = hb.camera.get_frame(copy=True)
        while frame is None:
            time.sleep(0.05)
            frame = hb.camera.get_frame(copy=True)
        H, W = frame.shape[0], frame.shape[1]
        cx_img = W // 2

        # --- goal lock state ---
        goal_lock = False
        last_seen_ts = 0.0
        miss_count = 0

        while True:
            # Vision first (for lock)
            detections = hb.camera.find_landmarks(min_area=MIN_BOX_AREA)
            now = time.monotonic()

            # Use a single LIDAR frame for this iteration
            scan = hb.get_range_image()
            d_front = front_distance_m(hb, scan=scan)

            # --- update goal lock ---
            if detections:
                lm_for_lock = max(detections, key=lambda d: d.width * d.height)
                area = lm_for_lock.width * lm_for_lock.height
                err_px_for_lock = lm_for_lock.x - cx_img
                good = (area >= MIN_LOCK_AREA) and (abs(err_px_for_lock) <= LOCK_CENTER_TOL)
                if good:
                    goal_lock = True
                    last_seen_ts = now
                    miss_count = 0
            else:
                miss_count += 1
                if (now - last_seen_ts) > GOAL_LOCK_GRACE_S and miss_count >= GOAL_MISS_FRAME_N:
                    goal_lock = False

            # Enter WF only if we're NOT locked on the goal
            if (
                (d_front is not None and d_front < OBSTACLE_TRIGGER_M)
                and (not goal_lock)
                and (now - _last_exit_ts > REENTER_COOLDOWN_S)
            ):
                print(f"[STATE] WALL_FOLLOW_LEFT (front {d_front:.2f} m, goal_lock={goal_lock})")
                wall_follow_left(hb)
                continue

            if not detections:
                frame = hb.camera.get_frame(copy=False)
                if d_front is not None:
                    print(
                        f"[DBG] no detections | tol={COLOR_TOL:.2f} area>={MIN_BOX_AREA} "
                        f"| frame={'ok' if frame is not None else 'None'} "
                        f"| front={d_front:.2f}m | lock={goal_lock}"
                    )
                else:
                    print(f"[DBG] no detections; front=None | lock={goal_lock}")

                # Search behavior (slow forward); if close to wall but still locked, stop & rotate
                if goal_lock and (d_front is not None) and (d_front < OBSTACLE_TRIGGER_M):
                    hb.set_left_motor_speed(-ALIGN_TURN_RPM)
                    hb.set_right_motor_speed(+ALIGN_TURN_RPM)
                else:
                    hb.set_left_motor_speed(BASE_RPM)
                    hb.set_right_motor_speed(BASE_RPM)
                time.sleep(0.05)
                continue

            # With detections: use largest box and print its geometry
            lm = max(detections, key=lambda d: d.width * d.height)
            err_px = lm.x - cx_img
            abs_err = abs(err_px)
            print(
                f"[DBG] det: cx={lm.x} img_cx={cx_img} err_px={err_px} "
                f"w={lm.width} h={lm.height} area={lm.width * lm.height} | lock={goal_lock}"
            )

            # scale down forward speed as we get close to the wall
            fwd_rpm = BASE_RPM
            if d_front is not None and d_front < 0.60:
                span = max(1e-3, 0.60 - STOP_DISTANCE_M)
                fwd_scale = max(0.0, min(1.0, (d_front - STOP_DISTANCE_M) / span))
                fwd_rpm = max(8.0, BASE_RPM * (0.4 + 0.3 * fwd_scale))

            # If locked and wall close, prefer rotate-to-center (no forward creep)
            if goal_lock and (d_front is not None) and (d_front < OBSTACLE_TRIGGER_M):
                fwd_rpm = 0.0

            if abs_err <= CENTER_TOL_PX:
                hb.set_left_motor_speed(fwd_rpm)
                hb.set_right_motor_speed(fwd_rpm)
            else:
                # rotate to center with proportional spin
                k_spin = ALIGN_TURN_RPM / (2.0 * CENTER_TOL_PX)
                spin = max(-ALIGN_TURN_RPM, min(ALIGN_TURN_RPM, k_spin * err_px))
                spin_mag = max(0.0, abs(spin))
                if spin < 0:  # CCW
                    hb.set_left_motor_speed(-spin_mag)
                    hb.set_right_motor_speed(+spin_mag)
                else:         # CW
                    hb.set_left_motor_speed(+spin_mag)
                    hb.set_right_motor_speed(-spin_mag)

            # Stop check based on distance *along the goal bearing* (preferred) or front
            d_goal = distance_along_goal_ray_m(hb, err_px, W, half_window_deg=2, scan=scan)
            dist_for_stop = d_goal if d_goal is not None else d_front
            print(
                f"[DBG] d_front={'None' if d_front is None else f'{d_front:.2f}'} m, "
                f"d_goal={'None' if d_goal is None else f'{d_goal:.2f}'} m, "
                f"err_px={err_px}, lock={goal_lock}"
            )

            if abs_err <= CENTER_TOL_PX and dist_for_stop is not None and dist_for_stop <= STOP_DISTANCE_M:
                hb.stop_motors()
                print(
                    "Stopped: centered (|err|="
                    f"{abs_err}px) & dist_to_goal?{dist_for_stop:.2f} m ? {STOP_DISTANCE_M:.2f} m "
                    f"(goal_ray={'None' if d_goal is None else f'{d_goal:.2f} m'}, "
                    f"front={'None' if d_front is None else f'{d_front:.2f} m'})"
                )
                break

            time.sleep(0.03)

        hb.stop_motors()
        print("Motion-to-Goal complete.")

    except KeyboardInterrupt:
        print("Interrupted by user.")
    finally:
        hb.stop_motors()
        try:
            if hb.lidar:
                hb.lidar.stop_lidar()
        except Exception:
            pass
        try:
            if hb.camera:
                hb.camera.stop()
        except Exception:
            pass
        try:
            hb.imu.stop()
        except Exception:
            pass


if __name__ == "__main__":
    main()

