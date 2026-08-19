import pytest
import numpy as np
from fog_simulation.core.sagnac import Sagnac
from fog_simulation.core.interferometer import Interferometer
from fog_simulation.core.modulation import PhaseModulator, Demodulator
from fog_simulation.config.config import FOGConfig

class TestFOGBoundaryConditions:
    """
    FOG仿真边界条件测试类
    测试极端参数配置下的系统稳定性
    """
    
    def setup_method(self):
        """
        设置测试环境
        """
        self.config = FOGConfig()
        self.duration = 0.1  # 缩短仿真时长，加快测试速度
        self.sampling_rate = 10000
        self.time = np.arange(0, self.duration, 1/self.sampling_rate)
    
    def test_extreme_angular_velocities(self):
        """
        测试极端角速度值
        """
        # 极端角速度值
        extreme_velocities = [
            1e-6,  # 非常低的角速度
            1e-3,
            1e2,   # 非常高的角速度
            1e3
        ]
        
        sagnac = Sagnac(**self.config.sagnac_params)
        
        for omega in extreme_velocities:
            # 测试Sagnac相位差计算在极端角速度下是否稳定
            phase_diff = sagnac.calculate_phase_difference(omega)
            assert isinstance(phase_diff, (int, float, np.float64)), f"Sagnac相位差计算在角速度 {omega} rad/s 下返回非数值结果"
            assert not np.isnan(phase_diff), f"Sagnac相位差计算在角速度 {omega} rad/s 下返回NaN"
            assert not np.isinf(phase_diff), f"Sagnac相位差计算在角速度 {omega} rad/s 下返回无穷大"
    
    def test_extreme_fiber_lengths(self):
        """
        测试极端光纤长度
        """
        # 极端光纤长度值
        extreme_lengths = [
            10,     # 非常短的光纤
            100,
            10000,  # 非常长的光纤
            100000
        ]
        
        for length in extreme_lengths:
            sagnac = Sagnac(
                wavelength=self.config.sagnac_params['wavelength'],
                fiber_length=length,
                coil_area=self.config.sagnac_params['coil_area'],
                num_turns=self.config.sagnac_params['num_turns']
            )
            
            # 测试Sagnac相位差计算在极端光纤长度下是否稳定
            phase_diff = sagnac.calculate_phase_difference(1.0)
            assert isinstance(phase_diff, (int, float, np.float64)), f"Sagnac相位差计算在光纤长度 {length} m 下返回非数值结果"
            assert not np.isnan(phase_diff), f"Sagnac相位差计算在光纤长度 {length} m 下返回NaN"
    
    def test_extreme_modulation_frequencies(self):
        """
        测试极端调制频率
        """
        # 极端调制频率值
        extreme_frequencies = [
            10,      # 非常低的调制频率
            100,
            10000,   # 非常高的调制频率
            100000
        ]
        
        modulator = PhaseModulator(
            modulation_amplitude=self.config.modulator_params['modulation_amplitude'],
            modulation_type=self.config.modulator_params['modulation_type']
        )
        
        for freq in extreme_frequencies:
            modulator.modulation_frequency = freq
            
            # 测试调制信号生成在极端频率下是否稳定
            modulation_signal = modulator.generate_modulation_signal(self.time)
            assert len(modulation_signal) == len(self.time), f"调制信号生成在频率 {freq} Hz 下返回错误长度的结果"
            assert np.all(np.isfinite(modulation_signal)), f"调制信号生成在频率 {freq} Hz 下返回非有限值"
    
    def test_extreme_modulation_amplitudes(self):
        """
        测试极端调制幅度
        """
        # 极端调制幅度值
        extreme_amplitudes = [
            1e-6,  # 非常小的调制幅度
            1e-3,
            np.pi * 10,  # 非常大的调制幅度
            np.pi * 100
        ]
        
        modulator = PhaseModulator(
            modulation_frequency=self.config.modulator_params['modulation_frequency'],
            modulation_type=self.config.modulator_params['modulation_type']
        )
        
        for amp in extreme_amplitudes:
            modulator.modulation_amplitude = amp
            
            # 测试调制信号生成在极端幅度下是否稳定
            modulation_signal = modulator.generate_modulation_signal(self.time)
            assert len(modulation_signal) == len(self.time), f"调制信号生成在幅度 {amp} rad 下返回错误长度的结果"
            assert np.all(np.isfinite(modulation_signal)), f"调制信号生成在幅度 {amp} rad 下返回非有限值"
    
    def test_extreme_coil_areas(self):
        """
        测试极端线圈面积
        """
        # 极端线圈面积值
        extreme_areas = [
            1e-6,  # 非常小的线圈面积
            1e-3,
            10,    # 非常大的线圈面积
            100
        ]
        
        for area in extreme_areas:
            sagnac = Sagnac(
                wavelength=self.config.sagnac_params['wavelength'],
                fiber_length=self.config.sagnac_params['fiber_length'],
                coil_area=area,
                num_turns=self.config.sagnac_params['num_turns']
            )
            
            # 测试Sagnac相位差计算在极端线圈面积下是否稳定
            phase_diff = sagnac.calculate_phase_difference(1.0)
            assert isinstance(phase_diff, (int, float, np.float64)), f"Sagnac相位差计算在线圈面积 {area} m² 下返回非数值结果"
            assert not np.isnan(phase_diff), f"Sagnac相位差计算在线圈面积 {area} m² 下返回NaN"
            assert not np.isinf(phase_diff), f"Sagnac相位差计算在线圈面积 {area} m² 下返回无穷大"
    
    def test_extreme_num_turns(self):
        """
        测试极端线圈匝数
        """
        # 极端线圈匝数值
        extreme_turns = [
            10,     # 非常少的匝数
            100,
            10000,  # 非常多的匝数
            100000
        ]
        
        for turns in extreme_turns:
            sagnac = Sagnac(
                wavelength=self.config.sagnac_params['wavelength'],
                fiber_length=self.config.sagnac_params['fiber_length'],
                coil_area=self.config.sagnac_params['coil_area'],
                num_turns=turns
            )
            
            # 测试Sagnac相位差计算在极端匝数下是否稳定
            phase_diff = sagnac.calculate_phase_difference(1.0)
            assert isinstance(phase_diff, (int, float, np.float64)), f"Sagnac相位差计算在线圈匝数 {turns} 下返回非数值结果"
            assert not np.isnan(phase_diff), f"Sagnac相位差计算在线圈匝数 {turns} 下返回NaN"
            assert not np.isinf(phase_diff), f"Sagnac相位差计算在线圈匝数 {turns} 下返回无穷大"
    
    def test_different_wavelengths(self):
        """
        测试不同波长值
        """
        # 不同波长值（涵盖可见光到红外）
        wavelengths = [
            400e-9,   # 可见光
            800e-9,
            1310e-9,  # 常用光纤通信波长
            1550e-9,
            2000e-9   # 红外
        ]
        
        for wavelength in wavelengths:
            sagnac = Sagnac(
                wavelength=wavelength,
                fiber_length=self.config.sagnac_params['fiber_length'],
                coil_area=self.config.sagnac_params['coil_area'],
                num_turns=self.config.sagnac_params['num_turns']
            )
            
            # 测试Sagnac相位差计算在不同波长下是否稳定
            phase_diff = sagnac.calculate_phase_difference(1.0)
            assert isinstance(phase_diff, (int, float, np.float64)), f"Sagnac相位差计算在波长 {wavelength} m 下返回非数值结果"
            assert not np.isnan(phase_diff), f"Sagnac相位差计算在波长 {wavelength} m 下返回NaN"
    
    def test_complete_simulation_extreme_params(self):
        """
        测试完整仿真流程在极端参数下的稳定性
        """
        # 使用极端参数配置
        extreme_config = {
            'sagnac_params': {
                'wavelength': 1550e-9,
                'fiber_length': 5000,
                'coil_area': 0.5,
                'num_turns': 5000
            },
            'modulator_params': {
                'modulation_frequency': 5000,
                'modulation_amplitude': np.pi,
                'modulation_type': 'square'
            }
        }
        
        # 更新配置
        self.config.sagnac_params.update(extreme_config['sagnac_params'])
        self.config.modulator_params.update(extreme_config['modulator_params'])
        
        # 初始化各模块
        sagnac = Sagnac(**self.config.sagnac_params)
        interferometer = Interferometer(**self.config.interferometer_params)
        modulator = PhaseModulator(**self.config.modulator_params)
        demodulator = Demodulator(
            modulation_frequency=self.config.modulator_params['modulation_frequency'],
            sampling_rate=self.sampling_rate
        )
        
        # 运行完整仿真流程
        angular_velocity = 2.0  # rad/s
        
        # 1. 计算Sagnac相位差
        sagnac_phase = sagnac.calculate_phase_difference(angular_velocity)
        
        # 2. 应用相位调制
        modulated_phase = modulator.apply_modulation(sagnac_phase, self.time)
        
        # 3. 生成干涉信号
        time, interference_signal = interferometer.generate_interference_signal(
            modulated_phase, 
            modulator.modulation_frequency, 
            self.duration, 
            self.sampling_rate
        )
        
        # 4. 解调信号
        demodulated_phase = demodulator.demodulate(interference_signal, time)
        
        # 验证所有步骤都能正常完成，没有抛出异常
        assert isinstance(demodulated_phase, float), "解调结果不是浮点数"
        assert not np.isnan(demodulated_phase), "解调结果为NaN"
