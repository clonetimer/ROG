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
            modulation_signal = self.modulation_amplitude * np.sign(np.sin(2 * np.pi * self.modulation_frequency * time))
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
    
    def demodulate_interference(self, signal, modulation, input_power, *, square=False):
        """Recover a constant phase from calibrated interference power.

        Square-wave modulation provides only sin(phase), so its estimate is
        restricted to the principal branch [-pi/2, pi/2].
        """
        signal = np.asarray(signal)
        modulation = np.asarray(modulation)
        if signal.shape != modulation.shape or signal.size < 2 or input_power <= 0:
            raise ValueError("invalid interference calibration inputs")
        normalized = 2 * signal / input_power - 1
        if square:
            positive = modulation > 0
            negative = modulation < 0
            if not positive.any() or not negative.any():
                raise ValueError("square-wave demodulation requires both modulation levels")
            contrast = np.sin(modulation[positive][0]) - np.sin(modulation[negative][0])
            if np.isclose(contrast, 0):
                raise ValueError("square-wave modulation has no phase sensitivity")
            sine = (normalized[negative].mean() - normalized[positive].mean()) / contrast
            return float(np.arcsin(np.clip(sine, -1, 1)))
        basis = np.column_stack((np.cos(modulation), -np.sin(modulation)))
        coefficients, _, rank, _ = np.linalg.lstsq(basis, normalized, rcond=None)
        if rank != 2:
            raise ValueError("phase modulation does not provide two independent components")
        return float(np.arctan2(coefficients[1], coefficients[0]))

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
