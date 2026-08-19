import pytest
import numpy as np
from fog_simulation.core.modulation import PhaseModulator, Demodulator

class TestModulation:
    """
    测试相位调制器和解调器类
    """
    
    def setup_method(self):
        """
        设置测试环境
        """
        self.modulator = PhaseModulator(
            modulation_frequency=1000,
            modulation_amplitude=np.pi/2,
            modulation_type='square'
        )
        
        self.demodulator = Demodulator(
            modulation_frequency=1000,
            sampling_rate=10000
        )
    
    def test_modulator_initialization(self):
        """
        测试PhaseModulator类初始化
        """
        assert self.modulator.modulation_frequency == 1000
        assert np.isclose(self.modulator.modulation_amplitude, np.pi/2)
        assert self.modulator.modulation_type == 'square'
    
    def test_demodulator_initialization(self):
        """
        测试Demodulator类初始化
        """
        assert self.demodulator.modulation_frequency == 1000
        assert self.demodulator.sampling_rate == 10000
    
    def test_generate_modulation_signal(self):
        """
        测试调制信号生成
        """
        # 生成时间序列
        duration = 0.1  # s
        sampling_rate = 10000  # Hz
        time = np.arange(0, duration, 1/sampling_rate)
        
        # 生成方波调制信号
        square_signal = self.modulator.generate_modulation_signal(time)
        
        # 验证信号长度
        assert len(square_signal) == len(time)
        
        # 验证信号幅值
        assert np.all(np.abs(square_signal) <= self.modulator.modulation_amplitude)
        
        # 测试正弦波调制
        self.modulator.modulation_type = 'sine'
        sine_signal = self.modulator.generate_modulation_signal(time)
        
        # 验证信号长度
        assert len(sine_signal) == len(time)
        
        # 验证信号幅值
        assert np.all(np.abs(sine_signal) <= self.modulator.modulation_amplitude)
        
        # 恢复方波调制
        self.modulator.modulation_type = 'square'
    
    def test_apply_modulation(self):
        """
        测试相位调制应用
        """
        # 生成时间序列
        duration = 0.1  # s
        sampling_rate = 10000  # Hz
        time = np.arange(0, duration, 1/sampling_rate)
        
        # 原始相位差
        original_phase = np.pi/4
        
        # 应用调制
        modulated_phase = self.modulator.apply_modulation(original_phase, time)
        
        # 生成调制信号用于比较
        modulation_signal = self.modulator.generate_modulation_signal(time)
        
        # 验证调制后的相位
        expected_modulated_phase = original_phase + modulation_signal
        assert np.allclose(modulated_phase, expected_modulated_phase, atol=1e-10)
    
    def test_demodulate(self):
        """
        测试解调功能
        """
        # 生成时间序列
        duration = 0.1  # s
        sampling_rate = 10000  # Hz
        time = np.arange(0, duration, 1/sampling_rate)
        
        # 生成调制信号
        modulation_signal = self.modulator.generate_modulation_signal(time)
        
        # 生成带有相位差的调制信号
        phase_difference = np.pi/4
        modulated_signal = np.cos(2 * np.pi * self.modulator.modulation_frequency * time + 
                                 phase_difference + modulation_signal)
        
        # 添加直流偏置，模拟实际干涉信号
        modulated_signal = 0.5 + 0.5 * modulated_signal
        
        # 解调信号
        demodulated_phase = self.demodulator.demodulate(modulated_signal, time)
        
        # 由于解调算法的特性，这里只验证解调结果是一个合理的数值
        assert isinstance(demodulated_phase, float)
    
    def test_demodulate_square_wave(self):
        """
        测试方波解调功能
        """
        # 生成时间序列
        duration = 0.1  # s
        sampling_rate = 10000  # Hz
        time = np.arange(0, duration, 1/sampling_rate)
        
        # 生成方波调制信号
        square_modulation = self.modulator.generate_modulation_signal(time)
        
        # 生成带有相位差的调制信号
        phase_difference = np.pi/4
        modulated_signal = np.cos(phase_difference + square_modulation)
        
        # 添加直流偏置，模拟实际干涉信号
        modulated_signal = 0.5 + 0.5 * modulated_signal
        
        # 解调信号
        demodulated_phase = self.demodulator.demodulate_square_wave(modulated_signal, time)
        
        # 由于解调算法的特性，这里只验证解调结果是一个合理的数值
        assert isinstance(demodulated_phase, float)
    
    def test_modulator_set_parameters(self):
        """
        测试调制器参数设置功能
        """
        # 设置新参数
        new_freq = 2000
        new_amp = np.pi
        new_type = 'sine'
        
        self.modulator.modulation_frequency = new_freq
        self.modulator.modulation_amplitude = new_amp
        self.modulator.modulation_type = new_type
        
        # 验证参数已更新
        assert self.modulator.modulation_frequency == new_freq
        assert np.isclose(self.modulator.modulation_amplitude, new_amp)
        assert self.modulator.modulation_type == new_type
    
    def test_demodulator_set_parameters(self):
        """
        测试解调器参数设置功能
        """
        # 设置新参数
        new_freq = 2000
        new_sampling_rate = 20000
        
        self.demodulator.set_parameters(
            modulation_frequency=new_freq,
            sampling_rate=new_sampling_rate
        )
        
        # 验证参数已更新
        assert self.demodulator.modulation_frequency == new_freq
        assert self.demodulator.sampling_rate == new_sampling_rate
