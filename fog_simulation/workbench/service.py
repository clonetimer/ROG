"""Generate repeatable optical samples and calibrated phase estimates."""

from dataclasses import asdict, dataclass
import math
from uuid import uuid4

import numpy as np

from fog_simulation.core.interferometer import Interferometer
from fog_simulation.core.modulation import Demodulator, PhaseModulator
from fog_simulation.core.sagnac import Sagnac
from fog_simulation.data_processing.signal_processing import SignalProcessor


@dataclass(frozen=True)
class WorkbenchRunRequest:
    duration_s: float = 0.2
    angular_velocity_rad_s: float = 0.14
    angular_velocity_type: str = "step"
    sine_frequency_hz: float = 2.0
    noise_level: float = 0.0
    low_pass_cutoff_hz: float = 2000.0
    random_seed: int = 101
    window_cycles: int = 4
    modulation_type: str = "sine"
    max_sample_count: int = 100_000
    fiber_loss_db_per_km: float | None = None


def run_workbench_simulation(request, config):
    """Compare the known simulator input with estimates from optical power."""
    numeric = (
        request.duration_s, request.angular_velocity_rad_s, request.sine_frequency_hz,
        request.noise_level, request.low_pass_cutoff_hz,
    )
    if any(type(value) not in (float, int) or not math.isfinite(value) for value in numeric):
        raise ValueError("仿真参数必须为有限数值")
    if request.duration_s <= 0 or request.sine_frequency_hz <= 0 or not 0 <= request.noise_level <= 2:
        raise ValueError("检查仿真时长、输入频率和噪声比例")
    if type(request.random_seed) is not int or not 0 <= request.random_seed < 2**32:
        raise ValueError("随机种子须为 0 到 4294967295 之间的整数")
    if type(request.window_cycles) is not int or request.window_cycles < 1:
        raise ValueError("窗长须为正整数个载波周期")
    if request.modulation_type not in ("sine", "square") or request.angular_velocity_type not in ("constant", "step", "sine"):
        raise ValueError("未知的调制方式或角速度输入")

    rate = config.demodulator_params["sampling_rate"]
    carrier = config.modulator_params["modulation_frequency"]
    if not 0 < request.low_pass_cutoff_hz < rate / 2 or rate < 4 * carrier:
        raise ValueError("检查载波采样率和低通截止频率")
    if request.duration_s > request.max_sample_count / rate or request.window_cycles > request.max_sample_count:
        raise ValueError("仿真采样数超过上限")
    if abs(request.angular_velocity_rad_s) > 1000 or request.sine_frequency_hz >= rate / 2:
        raise ValueError("检查输入角速度幅值及频率")
    n = round(request.duration_s * rate)
    window_samples = round(request.window_cycles * rate / carrier)
    if not max(12, window_samples) <= n <= request.max_sample_count:
        raise ValueError("仿真时长必须能容纳一个完整解调窗，且采样数不能超过上限")
    time = np.arange(n) / rate
    omega = request.angular_velocity_rad_s
    if request.angular_velocity_type == "step":
        speed = np.where(time < request.duration_s / 2, -omega, omega)
    elif request.angular_velocity_type == "sine":
        speed = omega * np.sin(2 * np.pi * request.sine_frequency_hz * time)
    else:
        speed = np.full(n, omega)

    physical = Sagnac(**config.sagnac_params)
    factor = float(physical.calculate_phase_difference(1.0))
    if factor <= 0 or not math.isfinite(factor):
        raise ValueError("萨格纳克标度因数无效")
    phase = physical.calculate_phase_difference(speed)
    modulator = PhaseModulator(**{**config.modulator_params, "modulation_type": request.modulation_type})
    modulation = modulator.generate_modulation_signal(time)
    fiber_length_m = config.sagnac_params["fiber_length"]
    optical_params = dict(config.interferometer_params)
    if request.fiber_loss_db_per_km is not None:
        optical_params["loss"] = request.fiber_loss_db_per_km
    loss = optical_params["loss"]
    launched_power = optical_params["input_power"]
    if (any(type(value) not in (float, int) or not math.isfinite(value)
            for value in (fiber_length_m, loss, launched_power))
            or fiber_length_m < 0 or loss < 0 or launched_power <= 0):
        raise ValueError("检查光纤长度、衰减和入纤光功率")
    interferometer = Interferometer(**optical_params)
    length_km = fiber_length_m / 1000
    received_peak = float(interferometer.calculate_output_power(0, length_km))
    if received_peak < np.finfo(float).tiny:
        raise ValueError("光纤衰减过大，无法校准接收光功率")
    power = interferometer.calculate_output_power(phase + modulation, length_km)
    rng = np.random.default_rng(request.random_seed)
    noisy = power + rng.normal(0, power.std() * request.noise_level, n)
    filtered = SignalProcessor(rate).low_pass_filter(noisy, request.low_pass_cutoff_hz)
    demodulator = Demodulator(**config.demodulator_params)
    square = request.modulation_type == "square"
    phase_limit = np.pi / 2 if square else np.pi
    windows = []
    for start in range(0, n - window_samples + 1, window_samples):
        end = start + window_samples
        indexes = slice(start, end)
        measured = demodulator.demodulate_interference(
            noisy[indexes], modulation[indexes], received_peak, square=square,
        )
        center = (time[start] + time[end - 1]) / 2
        reference = float(np.interp(center, time, speed))
        valid = np.max(np.abs(phase[indexes])) <= phase_limit
        windows.append({
            "start_s": float(time[start]), "end_s": end / rate, "time_s": float(center),
            "available_s": end / rate, "reference_angular_velocity_rad_s": reference,
            "reference_phase_rad": reference * factor, "estimated_phase_rad": measured,
            "estimated_angular_velocity_rad_s": measured / factor,
            "quality": "valid" if valid else "outside_principal_range",
            "crosses_step": bool(request.angular_velocity_type == "step"
                                  and time[start] < request.duration_s / 2 <= time[end - 1]),
        })
    return {
        "schema": "rog.workbench.v1",
        "run_id": uuid4().hex,
        "input": {
            **asdict(request), "sample_count": n, "sampling_rate_hz": rate, "carrier_hz": carrier,
            "scale_factor_rad_per_rad_s": factor, "phase_limit_rad": phase_limit,
            "fiber_length_m": fiber_length_m, "fiber_loss_db_per_km": loss,
            "launched_power_w": launched_power, "received_peak_power_w": received_peak,
        },
        "windows": windows,
        "signals": {
            "time_s": time.tolist(), "angular_velocity_rad_s": speed.tolist(),
            "interference_power_w": power.tolist(), "noisy_power_w": noisy.tolist(),
            "filtered_power_w": filtered.tolist(),
            "demodulation_time_s": [window["time_s"] for window in windows],
            "estimated_angular_velocity_rad_s": [window["estimated_angular_velocity_rad_s"] for window in windows],
        },
    }
