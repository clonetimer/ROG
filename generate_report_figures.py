#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成Word报告中所需的所有图表
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import os
import sys

# 添加项目路径到系统路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 导入项目模块
from fog_simulation.config.config import FOGConfig
from fog_simulation.core.sagnac import Sagnac
from fog_simulation.core.interferometer import Interferometer
from fog_simulation.core.modulation import PhaseModulator, Demodulator
from fog_simulation.data_processing.signal_processing import SignalProcessor
from fog_simulation.data_processing.error_analysis import ErrorAnalyzer
from fog_simulation.visualization.plot import Plotter

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']  # 用来正常显示中文标签
plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号

def generate_time_domain_plots():
    """生成时域信号图"""
    print("生成时域信号图...")
    
    # 创建配置
    config = FOGConfig()
    config.update_sagnac_params(
        wavelength=1550e-9,  # 1550nm
        fiber_length=1000,   # 1000m
        coil_area=0.01      # 0.1m直径对应面积
    )
    config.update_simulation_params(
        duration=10,         # 10s
        angular_velocity=0.1 # 0.1 rad/s
    )
    
    # 创建组件
    sagnac = Sagnac(
        wavelength=config.sagnac_params['wavelength'],
        fiber_length=config.sagnac_params['fiber_length'],
        coil_area=config.sagnac_params['coil_area']
    )
    interferometer = Interferometer()
    phase_modulator = PhaseModulator()
    demodulator = Demodulator()
    signal_processor = SignalProcessor()
    
    # 生成旋转角速度信号
    sample_rate = 1000  # 1kHz
    duration = config.simulation_params['duration']
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # 情况1：恒定角速度
    omega_constant = config.simulation_params['angular_velocity']  # 0.1 rad/s
    phase_constant = sagnac.calculate_phase_difference(omega_constant)
    intensity_constant = interferometer.calculate_intensity(phase_constant)
    
    # 情况2：正弦变化角速度
    omega_sine = config.simulation_params['angular_velocity'] * np.sin(2 * np.pi * 0.5 * t)  # 0.5Hz正弦
    phase_sine = sagnac.calculate_phase_difference(omega_sine)
    intensity_sine = interferometer.calculate_intensity(phase_sine)
    
    # 情况3：阶跃变化角速度
    omega_step = np.zeros_like(t)
    omega_step[t < duration/3] = 0
    omega_step[(t >= duration/3) & (t < 2*duration/3)] = config.simulation_params['angular_velocity']
    omega_step[t >= 2*duration/3] = -0.05
    phase_step = sagnac.calculate_phase_difference(omega_step)
    intensity_step = interferometer.calculate_intensity(phase_step)
    
    # 创建绘图器
    plotter = Plotter()
    
    # 绘制恒定角速度
    plt.figure(figsize=(12, 8))
    plt.subplot(3, 1, 1)
    plt.plot(t, omega_constant * np.ones_like(t), 'b-', linewidth=2)
    plt.title('恒定角速度输入', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('角速度 (rad/s)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 1, 2)
    plt.plot(t, phase_constant * np.ones_like(t), 'r-', linewidth=2)
    plt.title('Sagnac相位差', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('相位差 (rad)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 1, 3)
    plt.plot(t, intensity_constant * np.ones_like(t), 'g-', linewidth=2)
    plt.title('干涉光强', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('光强 (a.u.)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('d:/Project/ROG/results/time_domain_constant.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 绘制正弦变化角速度
    plt.figure(figsize=(12, 8))
    plt.subplot(3, 1, 1)
    plt.plot(t, omega_sine, 'b-', linewidth=2)
    plt.title('正弦变化角速度输入', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('角速度 (rad/s)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 1, 2)
    plt.plot(t, phase_sine, 'r-', linewidth=2)
    plt.title('Sagnac相位差', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('相位差 (rad)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 1, 3)
    plt.plot(t, intensity_sine, 'g-', linewidth=2)
    plt.title('干涉光强', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('光强 (a.u.)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('d:/Project/ROG/results/time_domain_sine.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 绘制阶跃变化角速度
    plt.figure(figsize=(12, 8))
    plt.subplot(3, 1, 1)
    plt.plot(t, omega_step, 'b-', linewidth=2)
    plt.title('阶跃变化角速度输入', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('角速度 (rad/s)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 1, 2)
    plt.plot(t, phase_step, 'r-', linewidth=2)
    plt.title('Sagnac相位差', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('相位差 (rad)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 1, 3)
    plt.plot(t, intensity_step, 'g-', linewidth=2)
    plt.title('干涉光强', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('光强 (a.u.)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('d:/Project/ROG/results/time_domain_step.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("时域信号图生成完成！")

def generate_spectrum_plots():
    """生成频谱分析图"""
    print("生成频谱分析图...")
    
    # 创建配置
    config = FOGConfig()
    config.update_sagnac_params(
        wavelength=1550e-9,
        fiber_length=1000,
        coil_area=0.01
    )
    
    # 创建组件
    sagnac = Sagnac(
        wavelength=config.sagnac_params['wavelength'],
        fiber_length=config.sagnac_params['fiber_length'],
        coil_area=config.sagnac_params['coil_area']
    )
    interferometer = Interferometer()
    signal_processor = SignalProcessor()
    
    # 生成信号
    sample_rate = 1000  # 1kHz
    duration = 10  # 10s
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # 情况1：单频信号
    omega1 = 0.1 * np.sin(2 * np.pi * 5 * t)  # 5Hz
    phase1 = sagnac.calculate_phase_difference(omega1)
    intensity1 = interferometer.calculate_intensity(phase1)
    
    # 情况2：多频信号
    omega2 = 0.05 * np.sin(2 * np.pi * 3 * t) + 0.03 * np.sin(2 * np.pi * 10 * t)  # 3Hz + 10Hz
    phase2 = sagnac.calculate_phase_difference(omega2)
    intensity2 = interferometer.calculate_intensity(phase2)
    
    # 情况3：带噪声信号
    np.random.seed(42)
    noise = np.random.normal(0, 0.01, len(t))
    omega3 = 0.08 * np.sin(2 * np.pi * 7 * t) + noise
    phase3 = sagnac.calculate_phase_difference(omega3)
    intensity3 = interferometer.calculate_intensity(phase3)
    
    # 计算频谱
    signal_processor.sampling_rate = sample_rate
    freq1, spectrum1 = signal_processor.fft_analysis(intensity1)
    freq2, spectrum2 = signal_processor.fft_analysis(intensity2)
    freq3, spectrum3 = signal_processor.fft_analysis(intensity3)
    
    # 绘制频谱图
    plt.figure(figsize=(15, 10))
    
    # 单频信号
    plt.subplot(3, 2, 1)
    plt.plot(t, intensity1, 'b-', linewidth=1)
    plt.title('单频信号时域波形', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('幅度', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 2, 2)
    plt.semilogy(freq1[:500], spectrum1[:500], 'r-', linewidth=2)
    plt.title('单频信号频谱', fontsize=14)
    plt.xlabel('频率 (Hz)', fontsize=12)
    plt.ylabel('幅度', fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    # 多频信号
    plt.subplot(3, 2, 3)
    plt.plot(t, intensity2, 'b-', linewidth=1)
    plt.title('多频信号时域波形', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('幅度', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 2, 4)
    plt.semilogy(freq2[:500], spectrum2[:500], 'r-', linewidth=2)
    plt.title('多频信号频谱', fontsize=14)
    plt.xlabel('频率 (Hz)', fontsize=12)
    plt.ylabel('幅度', fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    # 带噪声信号
    plt.subplot(3, 2, 5)
    plt.plot(t, intensity3, 'b-', linewidth=1)
    plt.title('带噪声信号时域波形', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('幅度', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 2, 6)
    plt.semilogy(freq3[:500], spectrum3[:500], 'r-', linewidth=2)
    plt.title('带噪声信号频谱', fontsize=14)
    plt.xlabel('频率 (Hz)', fontsize=12)
    plt.ylabel('幅度', fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    plt.tight_layout()
    plt.savefig('d:/Project/ROG/results/spectrum_analysis.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("频谱分析图生成完成！")

def generate_allan_variance_plots():
    """生成Allan方差分析图"""
    print("生成Allan方差分析图...")
    
    # 创建配置
    config = FOGConfig()
    
    # 创建组件
    interferometer = Interferometer()
    error_analyzer = ErrorAnalyzer()
    
    # 生成不同类型的信号
    sample_rate = 100  # 100Hz
    duration = 3600  # 1小时
    error_analyzer.sampling_rate = sample_rate
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # 情况1：理想信号（只有量化噪声）
    np.random.seed(42)
    quantization_noise = np.random.normal(0, 1e-6, len(t))
    omega1 = quantization_noise
    
    # 情况2：包含角度随机游走
    np.random.seed(123)
    arw = np.cumsum(np.random.normal(0, 1e-5, len(t))) / sample_rate
    omega2 = arw
    
    # 情况3：包含零偏不稳定性
    np.random.seed(456)
    bias_instability = np.random.normal(0, 1e-5, len(t))
    omega3 = bias_instability
    
    # 情况4：包含速率随机游走
    np.random.seed(789)
    rrw = np.cumsum(np.cumsum(np.random.normal(0, 1e-7, len(t)))) / (sample_rate**2)
    omega4 = rrw
    
    # 计算Allan方差
    tau1, avar1 = error_analyzer.calculate_allan_variance(omega1)
    tau2, avar2 = error_analyzer.calculate_allan_variance(omega2)
    tau3, avar3 = error_analyzer.calculate_allan_variance(omega3)
    tau4, avar4 = error_analyzer.calculate_allan_variance(omega4)
    
    # 绘制Allan方差图
    plt.figure(figsize=(12, 8))
    
    plt.loglog(tau1, np.sqrt(avar1), 'b-', linewidth=2, label='量化噪声')
    plt.loglog(tau2, np.sqrt(avar2), 'r-', linewidth=2, label='角度随机游走')
    plt.loglog(tau3, np.sqrt(avar3), 'g-', linewidth=2, label='零偏不稳定性')
    plt.loglog(tau4, np.sqrt(avar4), 'm-', linewidth=2, label='速率随机游走')
    
    # 添加理论斜率参考线
    tau_ref = np.logspace(-2, 2, 100)
    plt.loglog(tau_ref, 1e-6 * tau_ref**(-0.5), 'b--', alpha=0.5, linewidth=1, label='τ^(-1/2)')
    plt.loglog(tau_ref, 1e-5 * tau_ref**(0), 'r--', alpha=0.5, linewidth=1, label='τ^(0)')
    plt.loglog(tau_ref, 1e-5 * tau_ref**(0.5), 'g--', alpha=0.5, linewidth=1, label='τ^(1/2)')
    plt.loglog(tau_ref, 1e-7 * tau_ref**(1), 'm--', alpha=0.5, linewidth=1, label='τ^(1)')
    
    plt.title('Allan方差分析', fontsize=16)
    plt.xlabel('平均时间 τ (s)', fontsize=14)
    plt.ylabel('Allan偏差 (rad/s)', fontsize=14)
    plt.grid(True, which="both", ls="-", alpha=0.3)
    plt.legend(fontsize=12)
    
    plt.tight_layout()
    plt.savefig('d:/Project/ROG/results/allan_variance.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("Allan方差分析图生成完成！")

def generate_error_statistics_plots():
    """生成误差统计图表"""
    print("生成误差统计图表...")
    
    # 创建配置
    config = FOGConfig()
    
    # 创建组件
    interferometer = Interferometer()
    signal_processor = SignalProcessor()
    error_analyzer = ErrorAnalyzer()
    
    # 生成测试信号
    sample_rate = 100  # 100Hz
    duration = 3600  # 1小时
    signal_processor.sampling_rate = sample_rate
    error_analyzer.sampling_rate = sample_rate
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # 真实角速度
    true_omega = 0.1 * np.sin(2 * np.pi * 0.1 * t)  # 0.1Hz正弦
    
    # 添加不同类型的误差
    np.random.seed(42)
    
    # 情况1：高斯白噪声
    noise1 = np.random.normal(0, 1e-4, len(t))
    measured_omega1 = true_omega + noise1
    
    # 情况2：1/f噪声
    from scipy import signal as sig
    from scipy.signal.windows import flattop
    f_noise = flattop(len(t))
    noise2 = np.fft.ifft(np.fft.fft(f_noise) * np.random.normal(0, 1, len(t))).real
    noise2 = noise2 / np.std(noise2) * 1e-4
    measured_omega2 = true_omega + noise2
    
    # 情况3：周期性噪声
    noise3 = 5e-5 * np.sin(2 * np.pi * 50 * t)  # 50Hz周期性噪声
    measured_omega3 = true_omega + noise3
    
    # 计算误差
    error1 = measured_omega1 - true_omega
    error2 = measured_omega2 - true_omega
    error3 = measured_omega3 - true_omega
    
    # 绘制误差统计图
    plt.figure(figsize=(15, 12))
    
    # 时域误差
    plt.subplot(4, 3, 1)
    plt.plot(t[:1000], error1[:1000], 'b-', linewidth=1)
    plt.title('高斯白噪声误差', fontsize=12)
    plt.xlabel('时间 (s)', fontsize=10)
    plt.ylabel('误差 (rad/s)', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(4, 3, 2)
    plt.plot(t[:1000], error2[:1000], 'r-', linewidth=1)
    plt.title('1/f噪声误差', fontsize=12)
    plt.xlabel('时间 (s)', fontsize=10)
    plt.ylabel('误差 (rad/s)', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(4, 3, 3)
    plt.plot(t[:1000], error3[:1000], 'g-', linewidth=1)
    plt.title('周期性噪声误差', fontsize=12)
    plt.xlabel('时间 (s)', fontsize=10)
    plt.ylabel('误差 (rad/s)', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    # 误差直方图
    plt.subplot(4, 3, 4)
    plt.hist(error1, bins=50, density=True, alpha=0.7, color='blue')
    plt.title('高斯白噪声分布', fontsize=12)
    plt.xlabel('误差 (rad/s)', fontsize=10)
    plt.ylabel('概率密度', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(4, 3, 5)
    plt.hist(error2, bins=50, density=True, alpha=0.7, color='red')
    plt.title('1/f噪声分布', fontsize=12)
    plt.xlabel('误差 (rad/s)', fontsize=10)
    plt.ylabel('概率密度', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(4, 3, 6)
    plt.hist(error3, bins=50, density=True, alpha=0.7, color='green')
    plt.title('周期性噪声分布', fontsize=12)
    plt.xlabel('误差 (rad/s)', fontsize=10)
    plt.ylabel('概率密度', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    # 功率谱密度
    freq1, psd1 = signal_processor.fft_analysis(error1)
    freq2, psd2 = signal_processor.fft_analysis(error2)
    freq3, psd3 = signal_processor.fft_analysis(error3)
    
    plt.subplot(4, 3, 7)
    plt.semilogy(freq1[:500], psd1[:500], 'b-', linewidth=1)
    plt.title('高斯白噪声PSD', fontsize=12)
    plt.xlabel('频率 (Hz)', fontsize=10)
    plt.ylabel('PSD', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(4, 3, 8)
    plt.semilogy(freq2[:500], psd2[:500], 'r-', linewidth=1)
    plt.title('1/f噪声PSD', fontsize=12)
    plt.xlabel('频率 (Hz)', fontsize=10)
    plt.ylabel('PSD', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(4, 3, 9)
    plt.semilogy(freq3[:500], psd3[:500], 'g-', linewidth=1)
    plt.title('周期性噪声PSD', fontsize=12)
    plt.xlabel('频率 (Hz)', fontsize=10)
    plt.ylabel('PSD', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    # 误差统计信息
    stats1 = error_analyzer.calculate_error_statistics(measured_omega1, true_omega)
    stats2 = error_analyzer.calculate_error_statistics(measured_omega2, true_omega)
    stats3 = error_analyzer.calculate_error_statistics(measured_omega3, true_omega)
    
    # 创建统计信息表格
    plt.subplot(4, 3, 10)
    plt.axis('off')
    table_data = [
        ['误差类型', '均值', '标准差', 'RMS'],
        ['高斯白噪声', f'{stats1["mean_error"]:.2e}', f'{stats1["std_error"]:.2e}', f'{stats1["rmse"]:.2e}'],
        ['1/f噪声', f'{stats2["mean_error"]:.2e}', f'{stats2["std_error"]:.2e}', f'{stats2["rmse"]:.2e}'],
        ['周期性噪声', f'{stats3["mean_error"]:.2e}', f'{stats3["std_error"]:.2e}', f'{stats3["rmse"]:.2e}']
    ]
    table = plt.table(cellText=table_data, loc='center', cellLoc='center')
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 2)
    plt.title('误差统计信息', fontsize=12)
    
    # Allan方差对比
    tau1, avar1 = error_analyzer.calculate_allan_variance(error1)
    tau2, avar2 = error_analyzer.calculate_allan_variance(error2)
    tau3, avar3 = error_analyzer.calculate_allan_variance(error3)
    
    plt.subplot(4, 3, 11)
    plt.loglog(tau1, np.sqrt(avar1), 'b-', linewidth=2, label='高斯白噪声')
    plt.loglog(tau2, np.sqrt(avar2), 'r-', linewidth=2, label='1/f噪声')
    plt.loglog(tau3, np.sqrt(avar3), 'g-', linewidth=2, label='周期性噪声')
    plt.title('Allan方差对比', fontsize=12)
    plt.xlabel('平均时间 τ (s)', fontsize=10)
    plt.ylabel('Allan偏差', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=10)
    
    # 相关性分析
    plt.subplot(4, 3, 12)
    plt.acorr(error1[:1000], maxlags=100, color='blue', label='高斯白噪声')
    plt.acorr(error2[:1000], maxlags=100, color='red', label='1/f噪声')
    plt.acorr(error3[:1000], maxlags=100, color='green', label='周期性噪声')
    plt.title('自相关函数', fontsize=12)
    plt.xlabel('滞后', fontsize=10)
    plt.ylabel('相关系数', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=10)
    
    plt.tight_layout()
    plt.savefig('d:/Project/ROG/results/error_statistics.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("误差统计图表生成完成！")

def generate_parameter_comparison_plots():
    """生成参数对比图"""
    print("生成参数对比图...")
    
    # 创建配置
    config = FOGConfig()
    
    # 创建组件
    interferometer = Interferometer()
    signal_processor = SignalProcessor()
    
    # 生成信号
    sample_rate = 1000  # 1kHz
    duration = 10  # 10s
    signal_processor.sampling_rate = sample_rate
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # 基准角速度
    omega_base = 0.1 * np.sin(2 * np.pi * 0.5 * t)  # 0.5Hz正弦
    
    # 情况1：不同光纤长度
    fiber_lengths = [500, 1000, 2000]  # 500m, 1000m, 2000m
    phase_fiber = []
    intensity_fiber = []
    
    for length in fiber_lengths:
        sagnac = Sagnac(
            wavelength=1550e-9,
            fiber_length=length,
            coil_area=0.01
        )
        phase = sagnac.calculate_phase_difference(omega_base)
        intensity = interferometer.calculate_intensity(phase)
        phase_fiber.append(phase)
        intensity_fiber.append(intensity)
    
    # 情况2：不同线圈面积
    coil_areas = [0.005, 0.01, 0.02]  # 0.005m², 0.01m², 0.02m²
    phase_area = []
    intensity_area = []
    
    for area in coil_areas:
        sagnac = Sagnac(
            wavelength=1550e-9,
            fiber_length=1000,
            coil_area=area
        )
        phase = sagnac.calculate_phase_difference(omega_base)
        intensity = interferometer.calculate_intensity(phase)
        phase_area.append(phase)
        intensity_area.append(intensity)
    
    # 情况3：不同光波长
    wavelengths = [1310e-9, 1550e-9, 1650e-9]  # 1310nm, 1550nm, 1650nm
    phase_wavelength = []
    intensity_wavelength = []
    
    for wavelength in wavelengths:
        sagnac = Sagnac(
            wavelength=wavelength,
            fiber_length=1000,
            coil_area=0.01
        )
        phase = sagnac.calculate_phase_difference(omega_base)
        intensity = interferometer.calculate_intensity(phase)
        phase_wavelength.append(phase)
        intensity_wavelength.append(intensity)
    
    # 绘制参数对比图
    plt.figure(figsize=(15, 12))
    
    # 光纤长度对比
    plt.subplot(3, 3, 1)
    for i, length in enumerate(fiber_lengths):
        plt.plot(t[:1000], phase_fiber[i][:1000], linewidth=2, label=f'{length}m')
    plt.title('不同光纤长度的相位差', fontsize=12)
    plt.xlabel('时间 (s)', fontsize=10)
    plt.ylabel('相位差 (rad)', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=10)
    
    plt.subplot(3, 3, 2)
    for i, length in enumerate(fiber_lengths):
        plt.plot(t[:1000], intensity_fiber[i][:1000], linewidth=2, label=f'{length}m')
    plt.title('不同光纤长度的干涉强度', fontsize=12)
    plt.xlabel('时间 (s)', fontsize=10)
    plt.ylabel('干涉强度', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=10)
    
    # 计算光纤长度对灵敏度的影响
    sensitivity_fiber = []
    for length in fiber_lengths:
        sagnac = Sagnac(
            wavelength=1550e-9,
            fiber_length=length,
            coil_area=0.01
        )
        sensitivity = sagnac.calculate_phase_difference(0.1)  # 0.1 rad/s
        sensitivity_fiber.append(sensitivity)
    
    plt.subplot(3, 3, 3)
    plt.plot(fiber_lengths, sensitivity_fiber, 'bo-', linewidth=2, markersize=8)
    plt.title('光纤长度对灵敏度的影响', fontsize=12)
    plt.xlabel('光纤长度 (m)', fontsize=10)
    plt.ylabel('相位差 (rad)', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    # 线圈面积对比
    plt.subplot(3, 3, 4)
    for i, area in enumerate(coil_areas):
        plt.plot(t[:1000], phase_area[i][:1000], linewidth=2, label=f'{area*10000:.0f}cm²')
    plt.title('不同线圈面积的相位差', fontsize=12)
    plt.xlabel('时间 (s)', fontsize=10)
    plt.ylabel('相位差 (rad)', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=10)
    
    plt.subplot(3, 3, 5)
    for i, area in enumerate(coil_areas):
        plt.plot(t[:1000], intensity_area[i][:1000], linewidth=2, label=f'{area*10000:.0f}cm²')
    plt.title('不同线圈面积的干涉强度', fontsize=12)
    plt.xlabel('时间 (s)', fontsize=10)
    plt.ylabel('干涉强度', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=10)
    
    # 计算线圈面积对灵敏度的影响
    sensitivity_area = []
    for area in coil_areas:
        sagnac = Sagnac(
            wavelength=1550e-9,
            fiber_length=1000,
            coil_area=area
        )
        sensitivity = sagnac.calculate_phase_difference(0.1)  # 0.1 rad/s
        sensitivity_area.append(sensitivity)
    
    plt.subplot(3, 3, 6)
    plt.plot(coil_areas, sensitivity_area, 'ro-', linewidth=2, markersize=8)
    plt.title('线圈面积对灵敏度的影响', fontsize=12)
    plt.xlabel('线圈面积 (m²)', fontsize=10)
    plt.ylabel('相位差 (rad)', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    # 光波长对比
    plt.subplot(3, 3, 7)
    for i, wavelength in enumerate(wavelengths):
        plt.plot(t[:1000], phase_wavelength[i][:1000], linewidth=2, label=f'{wavelength*1e9:.0f}nm')
    plt.title('不同光波长的相位差', fontsize=12)
    plt.xlabel('时间 (s)', fontsize=10)
    plt.ylabel('相位差 (rad)', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=10)
    
    plt.subplot(3, 3, 8)
    for i, wavelength in enumerate(wavelengths):
        plt.plot(t[:1000], intensity_wavelength[i][:1000], linewidth=2, label=f'{wavelength*1e9:.0f}nm')
    plt.title('不同光波长的干涉强度', fontsize=12)
    plt.xlabel('时间 (s)', fontsize=10)
    plt.ylabel('干涉强度', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=10)
    
    # 计算光波长对灵敏度的影响
    sensitivity_wavelength = []
    for wavelength in wavelengths:
        sagnac = Sagnac(
            wavelength=wavelength,
            fiber_length=1000,
            coil_area=0.01
        )
        sensitivity = sagnac.calculate_phase_difference(0.1)  # 0.1 rad/s
        sensitivity_wavelength.append(sensitivity)
    
    plt.subplot(3, 3, 9)
    plt.plot(np.array(wavelengths)*1e9, sensitivity_wavelength, 'go-', linewidth=2, markersize=8)
    plt.title('光波长对灵敏度的影响', fontsize=12)
    plt.xlabel('光波长 (nm)', fontsize=10)
    plt.ylabel('相位差 (rad)', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('d:/Project/ROG/results/parameter_comparison.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("参数对比图生成完成！")

def main():
    """主函数：生成所有图表"""
    print("开始生成Word报告中所需的所有图表...")
    
    # 生成各类图表
    generate_time_domain_plots()
    generate_spectrum_plots()
    generate_allan_variance_plots()
    generate_error_statistics_plots()
    generate_parameter_comparison_plots()
    
    print("\n所有图表生成完成！")
    print("图表已保存到 d:/Project/ROG/results/ 目录")
    
    # 列出生成的文件
    result_files = [
        'time_domain_constant.png',
        'time_domain_sine.png',
        'time_domain_step.png',
        'spectrum_analysis.png',
        'allan_variance.png',
        'error_statistics.png',
        'parameter_comparison.png'
    ]
    
    print("\n生成的图表文件：")
    for file in result_files:
        print(f"  - {file}")

if __name__ == "__main__":
    main()