import numpy as np

class PhaseModulator:
    """
    相位调制器类
    用于对光信号进行相位调制，提高检测灵敏度
    
    Attributes:
        modulation_frequency: 调制频率 (Hz)
        modulation_amplitude: 调制幅度 (rad)
        modulation_type: 调制类型，可选'square'或'sine'
    """
    
    def __init__(self, modulation_frequency=1000, modulation_amplitude=np.pi/2, modulation_type='square'):
        """
        初始化相位调制器
        
        Args:
            modulation_frequency: 调制频率，默认1kHz
            modulation_amplitude: 调制幅度，默认π/2 rad
            modulation_type: 调制类型，默认'square'（方波），可选'sine'（正弦波）
        """
        self.modulation_frequency = modulation_frequency
        self.modulation_amplitude = modulation_amplitude
        self.modulation_type = modulation_type
    
    def generate_modulation_signal(self, time):
        """
        生成调制信号
        
        Args:
            time: 时间序列 (s)
            
        Returns:
            modulation_signal: 调制信号序列 (rad)
        """
        if self.modulation_type == 'square':
            # 生成方波调制信号
            modulation_signal = self.modulation_amplitude * np.where(
                np.mod(self.modulation_frequency * np.asarray(time), 1.0) < 0.5,
                1.0,
                -1.0,
            )
        elif self.modulation_type == 'sine':
            # 生成正弦波调制信号
            modulation_signal = self.modulation_amplitude * np.sin(2 * np.pi * self.modulation_frequency * time)
        else:
            raise ValueError("Modulation type must be 'square' or 'sine'")
        
        return modulation_signal
    
    def apply_modulation(self, phase_difference, time):
        """
        应用相位调制
        
        Args:
            phase_difference: 原始相位差 (rad)
            time: 时间序列 (s)
            
        Returns:
            modulated_phase: 调制后的相位 (rad)
        """
        # 生成调制信号
        modulation_signal = self.generate_modulation_signal(time)
        
        # 应用调制
        modulated_phase = phase_difference + modulation_signal
        
        return modulated_phase


class Demodulator:
    """
    解调器类
    用于从调制后的信号中提取Sagnac相位差
    
    Attributes:
        modulation_frequency: 调制频率 (Hz)
        sampling_rate: 采样率 (Hz)
    """
    
    def __init__(self, modulation_frequency=1000, sampling_rate=10000):
        """
        初始化解调器
        
        Args:
            modulation_frequency: 调制频率，默认1kHz
            sampling_rate: 采样率，默认10kHz
        """
        self.modulation_frequency = modulation_frequency
        self.sampling_rate = sampling_rate
    
    def demodulate(self, signal, time):
        """
        解调信号，提取Sagnac相位差
        
        Args:
            signal: 调制后的信号序列 (W)
            time: 时间序列 (s)
            
        Returns:
            phase_difference: 提取的Sagnac相位差 (rad)
        """
        # 1. 移除直流偏置
        signal_dc = np.mean(signal)
        signal_ac = signal - signal_dc
        
        # 2. 生成参考信号
        reference_signal_sin = np.sin(2 * np.pi * self.modulation_frequency * time)
        reference_signal_cos = np.cos(2 * np.pi * self.modulation_frequency * time)
        
        # 3. 相关解调
        i_component = np.sum(signal_ac * reference_signal_sin) / len(signal)
        q_component = np.sum(signal_ac * reference_signal_cos) / len(signal)
        
        # 4. 计算相位差
        # 干涉信号的形式为：I = I0*(1 + cos(2πf_mod t + Δφ))/2
        # 移除直流偏置后：I_ac = (I0/2)*cos(2πf_mod t + Δφ)
        # 相关解调后：
        # i_component = (I0/4)*sin(Δφ + π/2) = (I0/4)*cos(Δφ)
        # q_component = (I0/4)*cos(Δφ + π/2) = -(I0/4)*sin(Δφ)
        # 因此相位差为：Δφ_demod = arctan2(i_component, q_component) = arctan2(cos(Δφ), -sin(Δφ)) = -Δφ
        # 修复：将解调得到的相位差取反，得到实际相位差
        phase_difference = -np.arctan2(i_component, q_component)
        
        return phase_difference
    
    def demodulate_square_wave(self, signal, time):
        """
        方波解调，提取Sagnac相位差
        
        Args:
            signal: 调制后的信号序列 (W)
            time: 时间序列 (s)
            
        Returns:
            phase_difference: 提取的Sagnac相位差 (rad)
        """
        # 1. 移除直流偏置
        signal_mean = np.mean(signal)
        signal_ac = signal - signal_mean
        
        # 2. 生成方波参考信号
        reference_signal = np.sign(np.sin(2 * np.pi * self.modulation_frequency * time))
        
        # 3. 相关解调
        demodulated_signal = np.sum(signal_ac * reference_signal) / len(signal)
        
        # 4. 计算信号幅度
        signal_amplitude = np.max(np.abs(signal_ac))
        
        # 5. 转换为相位差
        # 干涉信号的形式为：I = I0*(1 + cos(φ_mod(t) + Δφ))/2
        # 移除直流偏置后：I_ac = (I0/2)*cos(φ_mod(t) + Δφ)
        # 对于方波调制，相关解调后的信号与相位差成正比
        # 优化：添加信号幅度保护，避免除以零
        if signal_amplitude == 0:
            return 0.0
        
        # 调整转换系数，提高解调精度
        # 对于方波调制，相位差Δφ与解调信号的关系为：demodulated_signal ≈ (I0/2)*(2/π)*Δφ
        # 因此Δφ ≈ (π/2)*(2*demodulated_signal/I0) = π*demodulated_signal/I0
        phase_difference = np.pi * demodulated_signal / signal_amplitude
        
        return phase_difference
    
    def set_parameters(self, modulation_frequency=None, sampling_rate=None):
        """
        设置解调器参数
        
        Args:
            modulation_frequency: 调制频率 (Hz)
            sampling_rate: 采样率 (Hz)
        """
        if modulation_frequency is not None:
            self.modulation_frequency = modulation_frequency
        if sampling_rate is not None:
            self.sampling_rate = sampling_rate


    def demodulate_phase_series(
        self,
        signal,
        time,
        input_power,
        modulation_amplitude,
        modulation_type="square",
        fringe_visibility=1.0,
        min_samples_per_cycle=8,
    ):
        """Estimate one unwrapped-principal Sagnac phase value per modulation cycle.

        The DC component estimates cos(phase), while synchronous correlation
        estimates sin(phase). Their calibrated atan2 combination avoids the
        quadrant ambiguity of a single arcsin estimator.
        """
        signal = np.asarray(signal, dtype=float)
        time = np.asarray(time, dtype=float)
        if signal.ndim != 1 or time.ndim != 1 or signal.size != time.size:
            raise ValueError("signal and time must be one-dimensional arrays of equal length")
        if signal.size < min_samples_per_cycle:
            raise ValueError("signal is too short for synchronous demodulation")
        if not np.all(np.isfinite(signal)) or not np.all(np.isfinite(time)):
            raise ValueError("signal and time must contain only finite values")
        if not np.isfinite(input_power) or input_power <= 0:
            raise ValueError("input_power must be finite and positive")
        if not np.isfinite(modulation_amplitude) or modulation_amplitude <= 0:
            raise ValueError("modulation_amplitude must be finite and positive")
        if not np.isfinite(fringe_visibility) or not 0 < fringe_visibility <= 1:
            raise ValueError("fringe_visibility must be in (0, 1]")
        if modulation_type not in {"square", "sine"}:
            raise ValueError("modulation_type must be 'square' or 'sine'")

        dt = np.diff(time)
        if dt.size == 0 or np.any(dt <= 0):
            raise ValueError("time must be strictly increasing")
        sampling_rate = 1.0 / float(np.median(dt))
        samples_per_cycle_float = sampling_rate / self.modulation_frequency
        samples_per_cycle = int(round(samples_per_cycle_float))
        if samples_per_cycle < min_samples_per_cycle:
            raise ValueError(
                f"at least {min_samples_per_cycle} samples per modulation cycle are required"
            )
        if not np.isclose(samples_per_cycle_float, samples_per_cycle, rtol=0, atol=1e-6):
            raise ValueError(
                "sampling_rate / modulation_frequency must be an integer for cycle-synchronous demodulation"
            )

        phase_estimates = []
        time_centers = []
        complete_cycles = signal.size // samples_per_cycle
        for cycle in range(complete_cycles):
            start = cycle * samples_per_cycle
            stop = start + samples_per_cycle
            block_signal = signal[start:stop]
            block_time = time[start:stop]

            modulation_reference = np.sin(
                2 * np.pi * self.modulation_frequency * block_time
            )
            if modulation_type == "square":
                modulation_reference = np.where(
                    np.mod(self.modulation_frequency * block_time, 1.0) < 0.5,
                    1.0,
                    -1.0,
                )
                synchronous_reference = modulation_reference
            else:
                synchronous_reference = modulation_reference

            # Use the exact discrete-time waveform gains for this sampled cycle,
            # avoiding bias from finite samples-per-period quadrature.
            cos_gain = float(np.mean(np.cos(
                modulation_amplitude * modulation_reference
            )))
            sin_gain = float(np.mean(
                np.sin(modulation_amplitude * modulation_reference)
                * synchronous_reference
            ))
            if abs(sin_gain) < 1e-6 or abs(cos_gain) < 1e-6:
                raise ValueError(
                    "modulation amplitude makes the calibrated I/Q phase estimate ill-conditioned"
                )

            mean_signal = float(np.mean(block_signal))
            correlation = float(np.mean(
                (block_signal - mean_signal) * synchronous_reference
            ))
            cos_phase = (2.0 * mean_signal / input_power - 1.0) / (fringe_visibility * cos_gain)
            sin_phase = -2.0 * correlation / (input_power * fringe_visibility * sin_gain)
            phase_estimates.append(float(np.arctan2(sin_phase, cos_phase)))
            time_centers.append(float(np.mean(block_time)))

        if not phase_estimates:
            raise ValueError("no complete modulation cycle is available")
        return np.asarray(time_centers), np.unwrap(np.asarray(phase_estimates))
