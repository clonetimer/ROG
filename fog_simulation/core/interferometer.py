import numpy as np

class Interferometer:
    """
    干涉仪模型类
    用于将Sagnac相位差转换为可检测的光强变化
    
    Attributes:
        input_power: 输入光功率 (W)
        coupling_ratio: 耦合器分光比 (0-1)
        loss: 光纤损耗 (dB/km)
    """
    
    def __init__(self, input_power=1e-3, coupling_ratio=0.5, loss=0.2):
        """
        初始化干涉仪模型
        
        Args:
            input_power: 输入光功率，默认1mW
            coupling_ratio: 耦合器分光比，默认0.5
            loss: 光纤损耗，默认0.2dB/km
        """
        self.input_power = input_power
        self.coupling_ratio = coupling_ratio
        self.loss = loss
    
    def calculate_intensity(self, phase_difference):
        """
        计算干涉光强
        
        Args:
            phase_difference: 相位差 (rad)
            
        Returns:
            intensity: 干涉光强 (W)
        """
        # Two-arm interference visibility follows the coupler power split.
        # Equal splitting (0.5) gives unit visibility and the legacy expression.
        visibility = 2 * np.sqrt(self.coupling_ratio * (1 - self.coupling_ratio))
        intensity = self.input_power * (1 + visibility * np.cos(phase_difference)) / 2
        return intensity
    
    def calculate_output_power(self, phase_difference, fiber_length):
        """
        计算考虑光纤损耗后的输出功率
        
        Args:
            phase_difference: 相位差 (rad)
            fiber_length: 光纤长度 (km)
            
        Returns:
            output_power: 输出功率 (W)
        """
        # 计算光纤损耗
        loss_factor = 10 ** (-self.loss * fiber_length / 10)
        
        # 计算干涉光强
        intensity = self.calculate_intensity(phase_difference)
        
        # 考虑光纤损耗后的输出功率
        output_power = intensity * loss_factor
        return output_power
    
    def generate_interference_signal(self, phase, frequency=None, duration=None, sampling_rate=None, fiber_length_m=None):
        """
        生成干涉信号
        
        Args:
            phase: 相位 (rad)，可以是标量或数组
                  - 如果是标量，需要提供duration和sampling_rate参数
                  - 如果是数组，则直接使用该相位序列
            frequency: 调制频率 (Hz)，可选参数，仅当phase为标量时使用
            duration: 信号持续时间 (s)，可选参数，仅当phase为标量时使用
            sampling_rate: 采样率 (Hz)，可选参数，仅当phase为标量时使用
            fiber_length_m: 光纤长度 (m)，用于应用 dB/km 损耗，可选
            
        Returns:
            time: 时间序列 (s)
            signal: 干涉信号序列 (W)
        """
        # 检查phase是标量还是数组
        if np.isscalar(phase):
            # 如果是标量，需要生成时间序列和调制信号
            if duration is None or sampling_rate is None:
                raise ValueError("当phase为标量时，必须提供duration和sampling_rate参数")
            
            # 生成时间序列
            time = np.arange(0, duration, 1/sampling_rate)
            
            # 如果提供了调制频率，生成调制信号
            if frequency is not None:
                # 生成调制相位
                modulated_phase = phase + np.pi/2 * np.sign(np.sin(2 * np.pi * frequency * time))
            else:
                # 无调制，直接使用标量相位
                modulated_phase = np.ones_like(time) * phase
                
            # 计算干涉信号
            signal = self.calculate_intensity(modulated_phase)
        else:
            # 如果是数组（已调制的相位），则直接使用该相位计算干涉信号
            # 生成时间序列
            if duration is not None and sampling_rate is not None:
                time = np.arange(0, duration, 1/sampling_rate)
            else:
                # 如果没有提供duration和sampling_rate，使用数组索引生成时间序列
                time = np.arange(len(phase))
            
            # 确保相位数组的长度与时间序列匹配
            if len(phase) != len(time):
                raise ValueError(f"相位数组长度({len(phase)})与时间序列长度({len(time)})不匹配")
            
            # 直接使用已调制的相位计算干涉信号
            signal = self.calculate_intensity(phase)

        if fiber_length_m is not None:
            if fiber_length_m < 0:
                raise ValueError("fiber_length_m must be non-negative")
            loss_factor = 10 ** (-self.loss * (fiber_length_m / 1000.0) / 10.0)
            signal = signal * loss_factor

        return time, signal
    
    def set_parameters(self, input_power=None, coupling_ratio=None, loss=None):
        """
        设置干涉仪参数
        
        Args:
            input_power: 输入光功率 (W)
            coupling_ratio: 耦合器分光比 (0-1)
            loss: 光纤损耗 (dB/km)
        """
        if input_power is not None:
            self.input_power = input_power
        if coupling_ratio is not None:
            self.coupling_ratio = coupling_ratio
        if loss is not None:
            self.loss = loss
