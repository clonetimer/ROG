import pytest
import numpy as np
from fog_simulation.core.sagnac import Sagnac
from fog_simulation.core.interferometer import Interferometer
from fog_simulation.core.modulation import PhaseModulator, Demodulator
from fog_simulation.data_processing.signal_processing import SignalProcessor
from fog_simulation.config.config import FOGConfig

class TestFOGIntegration:
    """
    FOG仿真集成测试类
    测试完整的FOG仿真流程
    """
    
    def setup_method(self):
        """
        设置测试环境
        """
        # 初始化配置
        self.config = FOGConfig()
        
        # 初始化各模块
        self.sagnac = Sagnac(**self.config.sagnac_params)
        self.interferometer = Interferometer(**self.config.interferometer_params)
        self.modulator = PhaseModulator(**self.config.modulator_params)
        self.demodulator = Demodulator(**self.config.demodulator_params)
        self.signal_processor = SignalProcessor(sampling_rate=self.config.demodulator_params['sampling_rate'])
        
        # 仿真参数
        self.duration = self.config.simulation_params['duration']
        self.angular_velocity = self.config.simulation_params['angular_velocity']
        self.noise_level = self.config.simulation_params['noise_level']
        self.sampling_rate = self.config.demodulator_params['sampling_rate']
        
        # 生成时间序列
        self.time = np.arange(0, self.duration, 1/self.sampling_rate)
    
    def test_complete_fog_simulation(self):
        """
        测试完整的FOG仿真流程
        """
        # 1. 计算Sagnac相位差
        sagnac_phase = self.sagnac.calculate_phase_difference(self.angular_velocity)
        
        # 2. 应用相位调制
        modulated_phase = self.modulator.apply_modulation(sagnac_phase, self.time)
        
        # 3. 生成干涉信号
        time, interference_signal = self.interferometer.generate_interference_signal(
            modulated_phase, 
            self.modulator.modulation_frequency, 
            self.duration, 
            self.sampling_rate
        )
        
        # 4. 添加噪声
        noisy_signal = self.signal_processor.add_noise(interference_signal, self.noise_level)
        
        # 5. 解调信号
        demodulated_phase = self.demodulator.demodulate(noisy_signal, time)
        
        # 验证结果
        assert isinstance(demodulated_phase, float)
        assert len(interference_signal) == len(self.time)
        assert len(noisy_signal) == len(self.time)
    
    def test_simulation_with_different_angular_velocities(self):
        """
        测试不同角速度下的仿真流程
        """
        angular_velocities = [0.1, 0.5, 1.0, 2.0, 5.0]  # rad/s
        
        for omega in angular_velocities:
            # 1. 计算Sagnac相位差
            sagnac_phase = self.sagnac.calculate_phase_difference(omega)
            
            # 2. 应用相位调制
            modulated_phase = self.modulator.apply_modulation(sagnac_phase, self.time)
            
            # 3. 生成干涉信号
            time, interference_signal = self.interferometer.generate_interference_signal(
                modulated_phase, 
                self.modulator.modulation_frequency, 
                self.duration, 
                self.sampling_rate
            )
            
            # 4. 解调信号
            demodulated_phase = self.demodulator.demodulate(interference_signal, time)
            
            # 验证结果
            assert isinstance(demodulated_phase, float)
    
    def test_modulation_types(self):
        """
        测试不同调制类型下的仿真流程
        """
        modulation_types = ['square', 'sine']
        
        for mod_type in modulation_types:
            # 设置调制类型
            self.modulator.modulation_type = mod_type
            
            # 1. 计算Sagnac相位差
            sagnac_phase = self.sagnac.calculate_phase_difference(self.angular_velocity)
            
            # 2. 应用相位调制
            modulated_phase = self.modulator.apply_modulation(sagnac_phase, self.time)
            
            # 3. 生成干涉信号
            time, interference_signal = self.interferometer.generate_interference_signal(
                modulated_phase, 
                self.modulator.modulation_frequency, 
                self.duration, 
                self.sampling_rate
            )
            
            # 4. 解调信号
            if mod_type == 'square':
                demodulated_phase = self.demodulator.demodulate_square_wave(interference_signal, time)
            else:
                demodulated_phase = self.demodulator.demodulate(interference_signal, time)
            
            # 验证结果
            assert isinstance(demodulated_phase, float)
    
    def test_configuration_loading(self):
        """
        测试配置加载功能
        """
        # 创建临时配置文件
        import json
        import os
        
        test_config = {
            "sagnac_params": {
                "wavelength": 1310e-9,
                "fiber_length": 2000,
                "coil_area": 0.2,
                "num_turns": 2000
            },
            "interferometer_params": {
                "input_power": 2e-3,
                "coupling_ratio": 0.6,
                "loss": 0.3
            }
        }
        
        config_path = "test_config.json"
        with open(config_path, 'w') as f:
            json.dump(test_config, f)
        
        # 加载配置
        new_config = FOGConfig()
        new_config.load_from_file(config_path)
        
        # 验证配置加载
        assert new_config.sagnac_params['wavelength'] == 1310e-9
        assert new_config.sagnac_params['fiber_length'] == 2000
        assert new_config.interferometer_params['input_power'] == 2e-3
        
        # 清理临时文件
        os.remove(config_path)
    
    def test_signal_processing_chain(self):
        """
        测试完整的信号处理链
        """
        # 1. 生成原始信号
        sagnac_phase = self.sagnac.calculate_phase_difference(self.angular_velocity)
        modulated_phase = self.modulator.apply_modulation(sagnac_phase, self.time)
        time, interference_signal = self.interferometer.generate_interference_signal(
            modulated_phase, 
            self.modulator.modulation_frequency, 
            self.duration, 
            self.sampling_rate
        )
        
        # 2. 信号处理链
        noisy_signal = self.signal_processor.add_noise(interference_signal, self.noise_level)
        amplified_signal = self.signal_processor.amplify_signal(noisy_signal, 100)
        filtered_signal = self.signal_processor.low_pass_filter(amplified_signal, 2000)
        normalized_signal = self.signal_processor.normalize_signal(filtered_signal)
        
        # 3. 验证处理结果
        assert len(noisy_signal) == len(interference_signal)
        assert len(amplified_signal) == len(interference_signal)
        assert len(filtered_signal) == len(interference_signal)
        assert len(normalized_signal) == len(interference_signal)
        
        # 验证归一化结果范围
        assert np.max(normalized_signal) <= 1.0
        assert np.min(normalized_signal) >= -1.0
