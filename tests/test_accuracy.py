import pytest
import numpy as np
from fog_simulation.core.sagnac import Sagnac
from fog_simulation.core.interferometer import Interferometer
from fog_simulation.core.modulation import PhaseModulator, Demodulator
from fog_simulation.data_processing.error_analysis import ErrorAnalyzer

class TestFOGAccuracy:
    """
    FOG仿真精度测试类
    测试仿真结果与理论值的偏差
    """
    
    def setup_method(self):
        """
        设置测试环境
        """
        # 初始化各模块
        self.sagnac = Sagnac(
            wavelength=1550e-9,
            fiber_length=1000,
            coil_area=0.1,
            num_turns=1000
        )
        
        self.interferometer = Interferometer(
            input_power=1e-3,
            coupling_ratio=0.5,
            loss=0.2
        )
        
        self.modulator = PhaseModulator(
            modulation_frequency=1000,
            modulation_amplitude=1.0,
            modulation_type='square'
        )
        
        self.demodulator = Demodulator(
            modulation_frequency=1000,
            sampling_rate=10000
        )
        
        self.error_analyzer = ErrorAnalyzer(sampling_rate=10000)
        
        # 仿真参数
        self.duration = 1.0
        self.sampling_rate = 10000
        self.time = np.arange(0, self.duration, 1/self.sampling_rate)
    
    def test_sagnac_phase_accuracy(self):
        """
        测试Sagnac相位差计算精度
        """
        # 测试不同角速度下的相位差计算
        angular_velocities = [0.1, 0.5, 1.0, 2.0, 5.0]  # rad/s
        
        for omega in angular_velocities:
            # 计算仿真相位差
            sim_phase = self.sagnac.calculate_phase_difference(omega)
            
            # 计算理论相位差
            # 公式：Δφ = (4πANΩ)/(λc)
            theo_phase = (4 * np.pi * self.sagnac.coil_area * self.sagnac.num_turns * omega) / \
                        (self.sagnac.wavelength * self.sagnac.c)
            
            # 计算相对误差
            relative_error = np.abs(sim_phase - theo_phase) / theo_phase if theo_phase != 0 else 0
            
            # 验证精度，要求相对误差小于1e-10
            assert relative_error < 1e-10, f"Sagnac相位差计算误差过大，角速度: {omega} rad/s，相对误差: {relative_error}"
    
    def test_interference_intensity_accuracy(self):
        """
        测试干涉光强计算精度
        """
        # 测试不同相位差下的干涉光强
        phase_differences = [0, np.pi/4, np.pi/2, 3*np.pi/4, np.pi]  # rad
        
        for phase in phase_differences:
            # 计算仿真光强
            sim_intensity = self.interferometer.calculate_intensity(phase)
            
            # 计算理论光强
            # 公式：I = I0 * (1 + cosΔφ) / 2
            theo_intensity = self.interferometer.input_power * (1 + np.cos(phase)) / 2
            
            # 计算相对误差
            relative_error = np.abs(sim_intensity - theo_intensity) / theo_intensity if theo_intensity != 0 else 0
            
            # 验证精度，要求相对误差小于1e-10
            assert relative_error < 1e-10, f"干涉光强计算误差过大，相位差: {phase} rad，相对误差: {relative_error}"
    
    def test_phase_modulation_accuracy(self):
        """
        测试相位调制精度
        """
        # 原始相位差
        original_phase = np.pi/4
        
        # 应用调制
        modulated_phase = self.modulator.apply_modulation(original_phase, self.time)
        
        # 生成调制信号用于理论计算
        modulation_signal = self.modulator.generate_modulation_signal(self.time)
        theo_modulated_phase = original_phase + modulation_signal
        
        # 计算误差
        max_error = np.max(np.abs(modulated_phase - theo_modulated_phase))
        rms_error = np.sqrt(np.mean((modulated_phase - theo_modulated_phase) ** 2))
        
        # 验证精度
        assert max_error < 1e-10, f"相位调制最大误差过大: {max_error}"
        assert rms_error < 1e-10, f"相位调制均方根误差过大: {rms_error}"
    
    def test_demodulation_accuracy(self):
        """Test the calibrated cycle-synchronous demodulator against known phases."""
        test_phase_differences = [0, np.pi/8, np.pi/4, 3*np.pi/8, np.pi/2]
        for known_phase in test_phase_differences:
            modulated_phase = self.modulator.apply_modulation(known_phase, self.time)
            _, interference_signal = self.interferometer.generate_interference_signal(
                modulated_phase,
                duration=self.duration,
                sampling_rate=self.sampling_rate,
            )
            centers, estimates = self.demodulator.demodulate_phase_series(
                interference_signal,
                self.time,
                input_power=self.interferometer.input_power,
                modulation_amplitude=self.modulator.modulation_amplitude,
                modulation_type=self.modulator.modulation_type,
            )
            assert len(centers) == int(self.duration * self.modulator.modulation_frequency)
            phase_error = np.angle(np.exp(1j * (np.mean(estimates) - known_phase)))
            assert abs(phase_error) < 1e-6, (
                f"demodulation error too large: expected {known_phase}, "
                f"got {np.mean(estimates)}"
            )

    def test_scale_factor_accuracy(self):
        """
        测试标度因数精度
        """
        # 理论标度因数计算
        # 标度因数：K = Δφ / ΔΩ
        theoretical_scale_factor = (4 * np.pi * self.sagnac.coil_area * self.sagnac.num_turns) / \
                                 (self.sagnac.wavelength * self.sagnac.c)
        
        # 仿真标度因数计算
        omega1 = 1.0  # rad/s
        omega2 = 2.0  # rad/s
        
        phase1 = self.sagnac.calculate_phase_difference(omega1)
        phase2 = self.sagnac.calculate_phase_difference(omega2)
        
        simulated_scale_factor = (phase2 - phase1) / (omega2 - omega1)
        
        # 计算相对误差
        relative_error = np.abs(simulated_scale_factor - theoretical_scale_factor) / theoretical_scale_factor
        
        # 验证精度，要求相对误差小于1e-10
        assert relative_error < 1e-10, f"标度因数精度不足，理论值: {theoretical_scale_factor} rad·s，仿真值: {simulated_scale_factor} rad·s，相对误差: {relative_error}"
    
    def test_zero_bias_stability(self):
        """Check repeated zero-rate phase estimates using the calibrated estimator."""
        zero_phase = self.sagnac.calculate_phase_difference(0)
        modulated_phase = self.modulator.apply_modulation(zero_phase, self.time)
        _, interference_signal = self.interferometer.generate_interference_signal(
            modulated_phase,
            duration=self.duration,
            sampling_rate=self.sampling_rate,
        )

        repeated_means = []
        for _ in range(10):
            noisy_signal = interference_signal + np.random.normal(
                0, 1e-6, len(interference_signal)
            )
            _, phase_series = self.demodulator.demodulate_phase_series(
                noisy_signal,
                self.time,
                input_power=self.interferometer.input_power,
                modulation_amplitude=self.modulator.modulation_amplitude,
                modulation_type=self.modulator.modulation_type,
            )
            repeated_means.append(float(np.mean(phase_series)))

        bias_std = float(np.std(repeated_means))
        assert bias_std < 0.01, f"zero-rate phase repeatability too low: {bias_std} rad"
