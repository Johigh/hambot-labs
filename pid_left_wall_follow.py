"""PID-based left wall following for HamBot.

This script keeps a steady distance from the left wall using LIDAR data,
providing a hardened PD controller with a robust range estimate.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from robot_systems.robot import HamBot


# ----------------------------
# Configuration
# ----------------------------

# LIDAR indices (0? = back, 90? = left, 180? = front)
LEFT_SECTOR = range(78, 103)  # ~90? ?12?
LEFT_DIAG_IDX = 135          # ~135?
FRONT_SECTOR = range(170, 190)

LIDAR_MM_TO_M = 1.0 / 1000.0

# Desired gap to left wall
WF_TARGET_DIST_M = 0.35

# PID gains (tuned for gentle, steady follow)
KP = 1.15
KI = 0.0
KD = 0.03

# Motion parameters
BASE_RPM = 20.0             # Base forward speed in RPM
MAX_STEER_RPM = 14.0        # Peak differential steering command
ACQUIRE_SPIN_RPM = 6.0      # CCW spin during acquisition / loss
LATCH_LEFT_M = 0.70         # Distance that indicates a left wall is present

# Safety thresholds
FRONT_SLOWDOWN_M = 0.45
FRONT_STOP_M = 0.30

# Filtering
EMA_ALPHA = 0.5             # Low-pass for distance estimate


# ----------------------------
# PID Controller
# ----------------------------


@dataclass
class PID:
    kp: float
    ki: float
    kd: float
    i_clamp: float = 0.0
    d_on_measurement: bool = True

    integ: float = 0.0
    prev: float = 0.0
    has_prev: bool = False

    def reset(self) -> None:
        self.integ = 0.0
        self.prev = 0.0
        self.has_prev = False

    def step(self, error: float, meas: float | None, dt: float) -> float:
        # Proportional
        p = self.kp * error

        # Integral
        self.integ += error * dt
        if self.i_clamp > 0.0:
            self.integ = max(-self.i_clamp, min(self.i_clamp, self.integ))
        i = self.ki * self.integ

        # Derivative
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


def _min_sector_m(scan: list[int] | int | None, sector: range) -> float | None:
    if scan in (-1, None):
        return None
    vals = [scan[i] for i in sector if 0 < scan[i] < 8000]
    return (min(vals) * LIDAR_MM_TO_M) if vals else None


def _at_idx_m(scan: list[int] | int | None, idx: int) -> float | None:
    if scan in (-1, None):
        return None
    v = scan[idx]
    return (v * LIDAR_MM_TO_M) if 0 < v < 8000 else None


def _robust_left_m(scan: list[int] | int | None, ema_state: dict, alpha: float) -> float | None:
    if scan in (-1, None):
        return None
    vals = [scan[i] for i in LEFT_SECTOR if 0 < scan[i] < 8000]
    if not vals:
        return None
    vals.sort()
    med = vals[len(vals) // 2] * LIDAR_MM_TO_M

    ema = ema_state.get("ema")
    if ema is None:
        ema_state["ema"] = med
        return med

    ema = alpha * med + (1.0 - alpha) * ema
    ema_state["ema"] = ema
    return ema


# ----------------------------
# Wall follow loop
# ----------------------------


def wall_follow_left(hb: HamBot) -> None:
    pid = PID(KP, KI, KD, i_clamp=0.0, d_on_measurement=True)
    left_filt = {"ema": None}

    last_t = time.monotonic()
    phase = "ACQUIRE"

    while True:
        now = time.monotonic()
        dt = max(1e-3, now - last_t)
        last_t = now

        scan = hb.get_range_image()
        if scan in (-1, None):
            hb.stop_motors()
            time.sleep(0.05)
            continue

        d_left = _robust_left_m(scan, left_filt, EMA_ALPHA)
        d_front = _min_sector_m(scan, FRONT_SECTOR)
        d_diag = _at_idx_m(scan, LEFT_DIAG_IDX)

        # Phase: acquiring the left wall
        if phase == "ACQUIRE":
            left_seen = d_left is not None and d_left < LATCH_LEFT_M
            diag_seen = d_diag is not None and d_diag < LATCH_LEFT_M
            if left_seen or diag_seen:
                pid.reset()
                phase = "FOLLOW"
            else:
                hb.set_left_motor_speed(-ACQUIRE_SPIN_RPM)
                hb.set_right_motor_speed(+ACQUIRE_SPIN_RPM)
                time.sleep(0.02)
                continue

        # If the wall is lost, return to acquisition
        if d_left is None:
            phase = "ACQUIRE"
            hb.set_left_motor_speed(-ACQUIRE_SPIN_RPM)
            hb.set_right_motor_speed(+ACQUIRE_SPIN_RPM)
            time.sleep(0.02)
            continue

        # Error positive when too far from the left wall -> steer left
        error = d_left - WF_TARGET_DIST_M

        if d_diag is not None and d_diag < WF_TARGET_DIST_M + 0.06:
            error += 0.15 * (WF_TARGET_DIST_M - d_diag)

        control = pid.step(error=error, meas=d_left, dt=dt)
        steer_rpm = max(-MAX_STEER_RPM, min(MAX_STEER_RPM, control * 40.0))

        # Adjust base speed when approaching an obstacle ahead
        base = BASE_RPM
        if d_front is not None:
            if d_front < FRONT_STOP_M:
                hb.stop_motors()
                time.sleep(0.05)
                continue
            if d_front < FRONT_SLOWDOWN_M:
                ratio = (d_front - FRONT_STOP_M) / max(1e-3, FRONT_SLOWDOWN_M - FRONT_STOP_M)
                base = max(6.0, BASE_RPM * (0.4 + 0.6 * ratio))

        left_cmd = base - steer_rpm
        right_cmd = base + steer_rpm

        hb.set_left_motor_speed(left_cmd)
        hb.set_right_motor_speed(right_cmd)

        print(
            "[WF] d_left={:.2f}m err={:+.3f} steer={:+.2f} base={:.1f} -> L={:.1f} R={:.1f}"
            .format(d_left, error, steer_rpm, base, left_cmd, right_cmd)
        )

        time.sleep(0.02)


# ----------------------------
# Main entry point
# ----------------------------


def main() -> None:
    hb = HamBot(lidar_enabled=True, camera_enabled=False)

    try:
        print("State: LEFT_WALL_FOLLOW_PID")
        wall_follow_left(hb)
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
            hb.imu.stop()
        except Exception:
            pass


if __name__ == "__main__":
    main()
