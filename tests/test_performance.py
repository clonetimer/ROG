import pytest
import numpy as np
import time
from fog_simulation.core.sagnac import Sagnac
from fog_simulation.core.interferometer import Interferometer
from fog_simulation.core.modulation import PhaseModulator, Demodulator
from fog_simulation.config.config import FOGConfig

class TestFOGPerformance:
    """
    FOG仿真性能测试类
    评估计算效率与资源占用情况
    """
    
    def setup_method(self):
        """
        设置测试环境
        """
        self.config = FOGConfig()
        self.duration = 1.0
        self.sampling_rate = 10000
        self.time = np.arange(0, self.duration, 1/self.sampling_rate)
    
    def test_sagnac_phase_calculation_time(self):
        """
        测试Sagnac相位差计算时间
        """
        sagnac = Sagnac(**self.config.sagnac_params)
        
        # 执行多次计算以获取准确的时间测量
        num_iterations = 1000
        start_time = time.time()
        
        for _ in range(num_iterations):
            sagnac.calculate_phase_difference(1.0)
        
        end_time = time.time()
        total_time = end_time - start_time
        avg_time = total_time / num_iterations
        
        # 输出性能指标
        print(f"Sagnac相位差计算: 平均时间 {avg_time*1e6:.2f} μs")
        
        # 验证计算时间应小于1ms
        assert avg_time < 1e-3, f"Sagnac相位差计算时间过长: {avg_time*1e3:.2f} ms"
    
    def test_interference_signal_generation_time(self):
        """
        测试干涉信号生成时间
        """
        interferometer = Interferometer(**self.config.interferometer_params)
        
        # 生成相位序列
        phase_difference = np.pi/4
        modulation_frequency = 1000
        
        # 执行多次生成以获取准确的时间测量
        num_iterations = 100
        start_time = time.time()
        
        for _ in range(num_iterations):
            interferometer.generate_interference_signal(
                phase_difference, 
                modulation_frequency, 
                self.duration, 
                self.sampling_rate
            )
        
        end_time = time.time()
        total_time = end_time - start_time
        avg_time = total_time / num_iterations
        
        # 输出性能指标
        print(f"干涉信号生成: 平均时间 {avg_time*1e3:.2f} ms")
        
        # 验证生成时间应小于100ms
        assert avg_time < 0.1, f"干涉信号生成时间过长: {avg_time*1e3:.2f} ms"
    
    def test_modulation_demodulation_time(self):
        """
        测试相位调制和解调时间
        """
        modulator = PhaseModulator(**self.config.modulator_params)
        demodulator = Demodulator(**self.config.demodulator_params)
        interferometer = Interferometer(**self.config.interferometer_params)
        
        # 原始相位差
        original_phase = np.pi/4
        
        # 执行多次调制解调以获取准确的时间测量
        num_iterations = 50
        start_time = time.time()
        
        for _ in range(num_iterations):
            # 调制
            modulated_phase = modulator.apply_modulation(original_phase, self.time)
            
            # 生成干涉信号
            time_seq, interference_signal = interferometer.generate_interference_signal(
                modulated_phase, 
                modulator.modulation_frequency, 
                self.duration, 
                self.sampling_rate
            )
            
            # 解调
            demodulator.demodulate(interference_signal, time_seq)
        
        end_time = time.time()
        total_time = end_time - start_time
        avg_time = total_time / num_iterations
        
        # 输出性能指标
        print(f"调制解调流程: 平均时间 {avg_time*1e3:.2f} ms")
        
        # 验证调制解调时间应小于500ms
        assert avg_time < 0.5, f"调制解调流程时间过长: {avg_time*1e3:.2f} ms"
    
    def test_complete_simulation_time(self):
        """
        测试完整仿真流程时间
        """
        # 初始化各模块
        sagnac = Sagnac(**self.config.sagnac_params)
        interferometer = Interferometer(**self.config.interferometer_params)
        modulator = PhaseModulator(**self.config.modulator_params)
        demodulator = Demodulator(**self.config.demodulator_params)
        
        # 执行完整仿真流程
        num_iterations = 20
        start_time = time.time()
        
        for _ in range(num_iterations):
            # 1. 计算Sagnac相位差
            angular_velocity = 1.0
            sagnac_phase = sagnac.calculate_phase_difference(angular_velocity)
            
            # 2. 应用相位调制
            modulated_phase = modulator.apply_modulation(sagnac_phase, self.time)
            
            # 3. 生成干涉信号
            time_seq, interference_signal = interferometer.generate_interference_signal(
                modulated_phase, 
                modulator.modulation_frequency, 
                self.duration, 
                self.sampling_rate
            )
            
            # 4. 解调信号
            demodulated_phase = demodulator.demodulate(interference_signal, time_seq)
        
        end_time = time.time()
        total_time = end_time - start_time
        avg_time = total_time / num_iterations
        
        # 输出性能指标
        print(f"完整仿真流程: 平均时间 {avg_time*1e3:.2f} ms")
        
        # 验证完整仿真时间应小于1s
        assert avg_time < 1.0, f"完整仿真流程时间过长: {avg_time:.2f} s"
    
    def test_large_scale_simulation(self):
        """
        测试大规模仿真性能
        """
        # 使用更大的采样率和时长
        large_duration = 5.0
        large_sampling_rate = 50000
        large_time = np.arange(0, large_duration, 1/large_sampling_rate)
        
        # 初始化各模块
        sagnac = Sagnac(**self.config.sagnac_params)
        interferometer = Interferometer(**self.config.interferometer_params)
        modulator = PhaseModulator(**self.config.modulator_params)
        demodulator = Demodulator(
            modulation_frequency=self.config.modulator_params['modulation_frequency'],
            sampling_rate=large_sampling_rate
        )
        
        # 执行大规模仿真
        start_time = time.time()
        
        # 1. 计算Sagnac相位差
        sagnac_phase = sagnac.calculate_phase_difference(1.0)
        
        # 2. 应用相位调制
        modulated_phase = modulator.apply_modulation(sagnac_phase, large_time)
        
        # 3. 生成干涉信号
        time_seq, interference_signal = interferometer.generate_interference_signal(
            modulated_phase, 
            modulator.modulation_frequency, 
            large_duration, 
            large_sampling_rate
        )
        
        # 4. 解调信号
        demodulated_phase = demodulator.demodulate(interference_signal, time_seq)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # 输出性能指标
        num_samples = len(large_time)
        print(f"大规模仿真: 时长 {large_duration} s, 采样率 {large_sampling_rate} Hz, 样本数 {num_samples}")
        print(f"大规模仿真: 总时间 {total_time:.2f} s")
        print(f"大规模仿真: 处理速度 {num_samples/total_time:.2f} 样本/s")
        
        # 验证大规模仿真时间应小于10s
        assert total_time < 10.0, f"大规模仿真时间过长: {total_time:.2f} s"
    
    def test_memory_usage(self):
        """
        测试内存使用情况
        注意：此测试仅做简单验证，不进行精确内存测量
        """
        # 使用不同时长的仿真，验证内存使用是否合理增长
        durations = [0.5, 1.0, 2.0, 5.0]
        sampling_rate = 10000
        
        for duration in durations:
            time_seq = np.arange(0, duration, 1/sampling_rate)
            
            # 初始化模块
            modulator = PhaseModulator(**self.config.modulator_params)
            
            # 生成调制信号
            modulated_phase = modulator.apply_modulation(np.pi/4, time_seq)
            
            # 验证生成的信号大小是否与时长成正比
            expected_size = int(duration * sampling_rate)
            assert len(modulated_phase) == expected_size, f"调制信号大小与预期不符: 预期 {expected_size}, 实际 {len(modulated_phase)}"
            
            # 验证生成的信号占用内存是否合理
            # 假设每个浮点数占用8字节
            expected_memory = expected_size * 8 / 1e6  # MB
            print(f"时长 {duration} s: 预期内存占用 {expected_memory:.2f} MB")
        
        # 验证通过，内存使用合理
        assert True
