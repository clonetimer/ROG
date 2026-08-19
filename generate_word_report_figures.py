#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成Word报告中所需的7张特定图表
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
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

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']  # 用来正常显示中文标签
plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号

# 确保结果目录存在
results_dir = 'd:/Project/ROG/results'
if not os.path.exists(results_dir):
    os.makedirs(results_dir)

def generate_original_interference_signal():
    """生成原始干涉信号图"""
    print("生成原始干涉信号图...")
    
    # 创建配置
    config = FOGConfig()
    
    # 创建组件
    sagnac = Sagnac(
        wavelength=config.sagnac_params['wavelength'],
        fiber_length=config.sagnac_params['fiber_length'],
        coil_area=config.sagnac_params['coil_area']
    )
    interferometer = Interferometer()
    
    # 生成时间序列
    t = np.linspace(0, 1, 1000)  # 1秒，1000个采样点
    
    # 计算不同频率的正弦角速度下的相位差和干涉强度
    freq_values = [0.5]  # 不同的正弦频率值 (Hz)
    
    plt.figure(figsize=(10, 6))
    
    for freq in freq_values:
        # 生成正弦角速度信号
        omega = 10 * np.sin(2 * np.pi * freq * t)  # 正弦角速度，振幅为0.1 rad/s
        
        # 计算相位差和干涉强度
        phase_diff = sagnac.calculate_phase_difference(omega)
        intensity = interferometer.calculate_intensity(phase_diff)
        
        # 生成干涉信号
        interference_signal = intensity
        
        plt.plot(t, interference_signal, linewidth=2, label=f'正弦角速度频率 {freq} Hz')
    
    plt.title('原始干涉信号（正弦角速度）', fontsize=16)
    plt.xlabel('时间 (s)', fontsize=14)
    plt.ylabel('干涉强度', fontsize=14)
    plt.legend(fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f'{results_dir}/original_interference_signal.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("原始干涉信号图生成完成！")

def generate_noisy_interference_signal():
    """生成带噪声干涉信号图"""
    print("生成带噪声干涉信号图...")
    
    # 创建配置
    config = FOGConfig()
    
    # 创建组件
    sagnac = Sagnac(
        wavelength=config.sagnac_params['wavelength'],
        fiber_length=config.sagnac_params['fiber_length'],
        coil_area=config.sagnac_params['coil_area']
    )
    interferometer = Interferometer()
    
    # 生成时间序列
    t = np.linspace(0, 1, 1000)  # 1秒，1000个采样点
    
    # 生成正弦角速度信号 - 增大振幅以获得更明显的干涉光强变化
    freq = 1  # 正弦频率为1 Hz
    omega = 50 * np.sin(2 * np.pi * freq * t)  # 正弦角速度，振幅增大到50 rad/s
    
    # 计算相位差和干涉强度
    phase_diff = sagnac.calculate_phase_difference(omega)
    intensity = interferometer.calculate_intensity(phase_diff)
    
    # 生成原始干涉信号
    original_signal = intensity
    
    # 计算信号的标准差，用于设置合理的噪声水平
    signal_std = np.std(original_signal)
    
    # 添加合理水平的噪声（相对于信号幅值）
    # 使用信号标准差的百分比作为噪声水平
    noise_levels = [signal_std * 0.1, signal_std * 0.3, signal_std * 0.5]
    
    plt.figure(figsize=(10, 6))
    
    # 绘制原始信号
    plt.plot(t, original_signal, 'k-', linewidth=2, label='原始信号')
    
    # 绘制带噪声的信号
    for noise_level in noise_levels:
        noise = np.random.normal(0, noise_level, len(t))
        noisy_signal = original_signal + noise
        
        plt.plot(t, noisy_signal, alpha=0.7, linewidth=1.5, 
                label=f'噪声水平 {noise_level}')
    
    plt.title('带有噪声的干涉信号（正弦角速度）', fontsize=16)
    plt.xlabel('时间 (s)', fontsize=14)
    plt.ylabel('干涉强度', fontsize=14)
    plt.legend(fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f'{results_dir}/noisy_interference_signal.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("带噪声干涉信号图生成完成！")

def generate_filtered_interference_signal():
    """生成滤波后的干涉信号图"""
    print("生成滤波后的干涉信号图...")
    
    # 创建配置
    config = FOGConfig()
    
    # 创建组件
    sagnac = Sagnac(
        wavelength=config.sagnac_params['wavelength'],
        fiber_length=config.sagnac_params['fiber_length'],
        coil_area=config.sagnac_params['coil_area']
    )
    interferometer = Interferometer()
    
    # 生成时间序列
    t = np.linspace(0, 1, 1000)  # 1秒，1000个采样点
    
    # 生成正弦角速度信号
    freq = 1  # 正弦频率为1 Hz
    omega = 0.1 * np.sin(2 * np.pi * freq * t)  # 正弦角速度，振幅为0.1 rad/s
    
    # 计算相位差和干涉强度
    phase_diff = sagnac.calculate_phase_difference(omega)
    intensity = interferometer.calculate_intensity(phase_diff)
    
    # 生成原始干涉信号
    original_signal = intensity
    
    # 添加噪声（减小噪声水平）
    noise_level = 0.005
    noise = np.random.normal(0, noise_level, len(t))
    noisy_signal = original_signal + noise
    
    # 应用不同的滤波器
    # 1. 巴特沃斯低通滤波器
    b, a = signal.butter(4, 0.1)
    butterworth_filtered = signal.filtfilt(b, a, noisy_signal)
    
    # 2. 移动平均滤波器
    window_size = 10
    moving_avg_filtered = np.convolve(noisy_signal, np.ones(window_size)/window_size, mode='same')
    
    # 3. 中值滤波器
    median_filtered = signal.medfilt(noisy_signal, kernel_size=5)
    
    plt.figure(figsize=(12, 8))
    
    # 原始信号和带噪声信号
    plt.subplot(2, 2, 1)
    plt.plot(t, original_signal, 'k-', linewidth=2, label='原始信号')
    plt.plot(t, noisy_signal, 'r-', alpha=0.7, linewidth=1, label='带噪声信号')
    plt.title('原始信号与带噪声信号（正弦角速度）', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('干涉强度', fontsize=12)
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    
    # 巴特沃斯滤波
    plt.subplot(2, 2, 2)
    plt.plot(t, noisy_signal, 'r-', alpha=0.5, linewidth=1, label='带噪声信号')
    plt.plot(t, butterworth_filtered, 'b-', linewidth=2, label='巴特沃斯滤波')
    plt.title('巴特沃斯低通滤波', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('干涉强度', fontsize=12)
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    
    # 移动平均滤波
    plt.subplot(2, 2, 3)
    plt.plot(t, noisy_signal, 'r-', alpha=0.5, linewidth=1, label='带噪声信号')
    plt.plot(t, moving_avg_filtered, 'g-', linewidth=2, label='移动平均滤波')
    plt.title('移动平均滤波', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('干涉强度', fontsize=12)
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    
    # 中值滤波
    plt.subplot(2, 2, 4)
    plt.plot(t, noisy_signal, 'r-', alpha=0.5, linewidth=1, label='带噪声信号')
    plt.plot(t, median_filtered, 'm-', linewidth=2, label='中值滤波')
    plt.title('中值滤波', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('干涉强度', fontsize=12)
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f'{results_dir}/filtered_interference_signal.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("滤波后的干涉信号图生成完成！")

def generate_phase_difference_by_turns():
    """生成不同匝数下的相位差对比图"""
    print("生成不同匝数下的相位差对比图...")
    
    # 创建配置
    config = FOGConfig()
    
    # 生成时间序列
    t = np.linspace(0, 1, 1000)  # 1秒，1000个采样点
    
    # 生成正弦角速度信号
    freq = 1  # 正弦频率为1 Hz
    omega = 0.1 * np.sin(2 * np.pi * freq * t)  # 正弦角速度，振幅为0.1 rad/s
    
    # 不同的匝数
    num_turns = [500, 1000, 2000]
    
    plt.figure(figsize=(10, 6))
    
    for turns in num_turns:
        # 创建组件
        sagnac = Sagnac(
            wavelength=config.sagnac_params['wavelength'],
            fiber_length=config.sagnac_params['fiber_length'],
            coil_area=config.sagnac_params['coil_area'],
            num_turns=turns
        )
        
        # 计算相位差
        phase_diff = sagnac.calculate_phase_difference(omega)
        
        # 生成相位差信号
        phase_signal = phase_diff
        
        plt.plot(t, phase_signal, linewidth=2, label=f'匝数 {turns}')
    
    plt.title('不同匝数下的相位差对比（正弦角速度）', fontsize=16)
    plt.xlabel('时间 (s)', fontsize=14)
    plt.ylabel('相位差 (rad)', fontsize=14)
    plt.legend(fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f'{results_dir}/phase_difference_by_turns.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("不同匝数下的相位差对比图生成完成！")

def generate_demodulation_error_by_noise():
    """生成不同噪声水平下的解调误差对比图"""
    print("生成不同噪声水平下的解调误差对比图...")
    
    # 创建配置
    config = FOGConfig()
    
    # 创建组件
    sagnac = Sagnac(
        wavelength=config.sagnac_params['wavelength'],
        fiber_length=config.sagnac_params['fiber_length'],
        coil_area=config.sagnac_params['coil_area']
    )
    interferometer = Interferometer()
    phase_modulator = PhaseModulator()
    demodulator = Demodulator()
    
    # 生成时间序列
    t = np.linspace(0, 1, 1000)  # 1秒，1000个采样点
    
    # 生成正弦角速度信号
    freq = 1  # 正弦频率为1 Hz
    omega = 0.1 * np.sin(2 * np.pi * freq * t)  # 正弦角速度，振幅为0.1 rad/s
    
    # 计算相位差和干涉强度
    phase_diff = sagnac.calculate_phase_difference(omega)
    
    # 生成调制信号
    phase_modulator = PhaseModulator(modulation_frequency=1000)
    modulation_signal = phase_modulator.generate_modulation_signal(t)
    
    # 生成调制后的干涉信号
    modulated_signal = interferometer.calculate_intensity(phase_diff + modulation_signal)
    
    # 不同的噪声水平（减小噪声水平）
    noise_levels = [0.005, 0.01, 0.02]
    
    plt.figure(figsize=(12, 8))
    
    # 原始信号
    plt.subplot(2, 2, 1)
    plt.plot(t, modulated_signal, 'b-', linewidth=1)
    plt.title('调制后的干涉信号（正弦角速度）', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('干涉强度', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    # 不同噪声水平下的解调结果
    for i, noise_level in enumerate(noise_levels):
        plt.subplot(2, 2, i+2)
        
        # 添加噪声
        noise = np.random.normal(0, noise_level, len(t))
        noisy_signal = modulated_signal + noise
        
        # 解调
        demodulated_phase = demodulator.demodulate(noisy_signal, t)
        
        # 将相位差转换为角速度
        # Sagnac相位差公式：Δφ = (4πANΩ)/(λc)
        # 因此角速度：Ω = (Δφλc)/(4πAN)
        demodulated_omega = demodulated_phase * sagnac.wavelength * sagnac.c / (4 * np.pi * sagnac.coil_area * sagnac.num_turns)
        
        # 计算平均角速度和平均解调角速度
        avg_omega = np.mean(omega)
        avg_demodulated_omega = np.mean(demodulated_omega)
        
        # 计算误差
        error = avg_demodulated_omega - avg_omega
        
        # 绘制结果
        plt.bar(['真实平均角速度', '解调平均角速度', '解调误差'], [avg_omega, avg_demodulated_omega, error], 
                color=['red', 'blue', 'green'])
        
        plt.title(f'噪声水平 {noise_level} 下的解调结果', fontsize=14)
        plt.ylabel('角速度 (rad/s)', fontsize=12)
        plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f'{results_dir}/demodulation_error_by_noise.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("不同噪声水平下的解调误差对比图生成完成！")

def generate_allan_variance():
    """生成Allan方差图"""
    print("生成Allan方差图...")
    
    # 创建误差分析器
    error_analyzer = ErrorAnalyzer()
    
    # 生成时间序列（角速度信号）
    t = np.linspace(0, 100, 10000)  # 100秒，10000个采样点
    
    # 生成理想角速度信号（恒定值）
    omega_ideal = 0.1  # rad/s
    ideal_signal = omega_ideal * np.ones_like(t)
    
    # 生成不同类型的角速度噪声信号
    # 1. 白噪声（角度随机游走）
    # 角度随机游走噪声：Allan方差斜率为+1/2
    white_noise = np.random.normal(0, 1e-5, len(t))  # 白噪声
    angular_random_walk = omega_ideal + white_noise
    
    # 2. 1/f噪声（零偏不稳定性）
    # 零偏不稳定性：Allan方差斜率为0
    # 使用滤波器生成近似1/f噪声
    from scipy.signal import butter, filtfilt
    # 设计低通滤波器
    b, a = butter(3, 0.1, btype='low', analog=False, fs=100)  # 100Hz采样率
    # 生成有色噪声
    pink_noise = np.random.normal(0, 1e-5, len(t))
    pink_noise = filtfilt(b, a, pink_noise)
    pink_noise = pink_noise / np.std(pink_noise) * 1e-5
    bias_instability = omega_ideal + pink_noise
    
    # 3. 随机游走噪声（速率随机游走）
    # 速率随机游走：Allan方差斜率为+3/2
    rw_noise = np.cumsum(np.random.normal(0, 1e-7, len(t)))
    rate_random_walk = omega_ideal + rw_noise
    
    # 计算Allan方差
    tau_ideal, allan_ideal = error_analyzer.calculate_allan_variance(ideal_signal)
    tau_arw, allan_arw = error_analyzer.calculate_allan_variance(angular_random_walk)
    tau_bi, allan_bi = error_analyzer.calculate_allan_variance(bias_instability)
    tau_rrw, allan_rrw = error_analyzer.calculate_allan_variance(rate_random_walk)
    
    plt.figure(figsize=(12, 8))
    
    # 绘制Allan方差曲线
    plt.loglog(tau_arw, allan_arw, 'b-', linewidth=2, label='角度随机游走 (斜率 +1/2)')
    plt.loglog(tau_bi, allan_bi, 'r-', linewidth=2, label='零偏不稳定性 (斜率 0)')
    plt.loglog(tau_rrw, allan_rrw, 'g-', linewidth=2, label='速率随机游走 (斜率 +3/2)')
    plt.loglog(tau_ideal, allan_ideal, 'k--', linewidth=1.5, label='理想信号')
    
    # 添加斜率参考线
    # 角度随机游走：斜率 +1/2
    tau_ref = np.logspace(-2, 1, 100)
    # 角度随机游走参考线
    plt.loglog(tau_ref, 1e-12 * tau_ref**0.5, 'b:', linewidth=1, label='ARW参考线 (斜率+1/2)')
    # 零偏不稳定性参考线
    plt.loglog(tau_ref, 1e-13 * tau_ref**0, 'r:', linewidth=1, label='BI参考线 (斜率0)')
    # 速率随机游走参考线
    plt.loglog(tau_ref, 1e-15 * tau_ref**1.5, 'g:', linewidth=1, label='RRW参考线 (斜率+3/2)')
    
    plt.title('Allan方差分析', fontsize=16)
    plt.xlabel('相关时间 τ (s)', fontsize=14)
    plt.ylabel('Allan方差 σ²(τ)', fontsize=14)
    plt.legend(fontsize=12, loc='best')
    plt.grid(True, alpha=0.3, which='both', linestyle='--')
    
    plt.tight_layout()
    plt.savefig(f'{results_dir}/allan_variance.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("Allan方差图生成完成！")

def generate_error_statistics():
    """生成误差统计图"""
    print("生成误差统计图...")
    
    # 生成时间序列
    t = np.linspace(0, 10, 1000)  # 10秒，1000个采样点
    
    # 真实角速度
    omega = 0.1  # rad/s
    
    # 添加不同类型的噪声
    # 1. 高斯白噪声
    noise1 = np.random.normal(0, 1e-4, len(t))
    measured_omega1 = omega + noise1
    
    # 2. 1/f噪声
    from scipy.signal.windows import flattop
    f_noise = flattop(len(t))
    noise2 = np.fft.ifft(np.fft.fft(f_noise) * np.random.normal(0, 1, len(t))).real
    noise2 = noise2 / np.std(noise2) * 1e-4
    measured_omega2 = omega + noise2
    
    # 3. 周期性噪声
    noise3 = 5e-5 * np.sin(2 * np.pi * 50 * t)  # 50Hz周期性噪声
    measured_omega3 = omega + noise3
    
    # 计算误差
    error1 = measured_omega1 - omega
    error2 = measured_omega2 - omega
    error3 = measured_omega3 - omega
    
    # 计算误差统计指标
    def calculate_stats(error):
        """计算误差统计指标"""
        mean_err = np.mean(error)
        std_err = np.std(error)
        rmse_err = np.sqrt(np.mean(error**2))
        max_err = np.max(error)
        min_err = np.min(error)
        return mean_err, std_err, rmse_err, max_err, min_err
    
    stats1 = calculate_stats(error1)
    stats2 = calculate_stats(error2)
    stats3 = calculate_stats(error3)
    
    # 准备统计表格数据
    noise_types = ['高斯白噪声', '1/f噪声', '周期性噪声']
    errors = [error1, error2, error3]
    stats_list = [stats1, stats2, stats3]
    
    plt.figure(figsize=(16, 12))
    
    # 1. 误差时间序列 (3个子图)
    plt.subplot(3, 3, 1)
    plt.plot(t, error1, 'b-', linewidth=1)
    plt.title('高斯白噪声误差', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('误差 (rad/s)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 3, 2)
    plt.plot(t, error2, 'r-', linewidth=1)
    plt.title('1/f噪声误差', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('误差 (rad/s)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 3, 3)
    plt.plot(t, error3, 'g-', linewidth=1)
    plt.title('周期性噪声误差', fontsize=14)
    plt.xlabel('时间 (s)', fontsize=12)
    plt.ylabel('误差 (rad/s)', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    # 2. 误差直方图 (3个子图)
    plt.subplot(3, 3, 4)
    plt.hist(error1, bins=30, density=True, alpha=0.7, color='blue')
    plt.title('高斯白噪声误差分布', fontsize=14)
    plt.xlabel('误差 (rad/s)', fontsize=12)
    plt.ylabel('概率密度', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 3, 5)
    plt.hist(error2, bins=30, density=True, alpha=0.7, color='red')
    plt.title('1/f噪声误差分布', fontsize=14)
    plt.xlabel('误差 (rad/s)', fontsize=12)
    plt.ylabel('概率密度', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(3, 3, 6)
    plt.hist(error3, bins=30, density=True, alpha=0.7, color='green')
    plt.title('周期性噪声误差分布', fontsize=14)
    plt.xlabel('误差 (rad/s)', fontsize=12)
    plt.ylabel('概率密度', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    # 3. 误差统计指标表格 (1个子图)
    plt.subplot(3, 3, (7, 9))  # 占3列
    
    # 创建统计表格数据
    table_data = []
    table_data.append(['噪声类型', '均值误差', '标准差', '均方根误差', '最大误差', '最小误差'])
    
    for i, noise_type in enumerate(noise_types):
        mean_err, std_err, rmse_err, max_err, min_err = stats_list[i]
        table_data.append([
            noise_type,
            f'{mean_err:.6e}',
            f'{std_err:.6e}',
            f'{rmse_err:.6e}',
            f'{max_err:.6e}',
            f'{min_err:.6e}'
        ])
    
    # 绘制表格
    table = plt.table(
        cellText=table_data,
        colLabels=None,
        cellLoc='center',
        loc='center',
        bbox=[0.1, 0.1, 0.8, 0.8]
    )
    
    # 设置表格样式
    table.auto_set_font_size(False)
    table.set_fontsize(12)
    table.scale(1.2, 1.2)
    
    # 设置表头样式
    for i in range(len(table_data[0])):
        table[(0, i)].set_facecolor('#40466e')
        table[(0, i)].set_text_props(color='white', weight='bold')
    
    # 设置单元格样式
    for i in range(1, len(table_data)):
        for j in range(len(table_data[0])):
            table[(i, j)].set_facecolor('#f0f0f0')
    
    plt.title('误差统计指标', fontsize=16)
    plt.axis('off')  # 关闭坐标轴
    
    plt.tight_layout()
    plt.savefig(f'{results_dir}/error_statistics.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print("误差统计图生成完成！")

def main():
    """主函数"""
    print("开始生成Word报告中所需的7张图表...")
    
    # 生成所有图表
    generate_original_interference_signal()
    generate_noisy_interference_signal()
    generate_filtered_interference_signal()
    generate_allan_variance()
    generate_error_statistics()
    generate_phase_difference_by_turns()
    generate_demodulation_error_by_noise()
    
    print("\n所有图表生成完成！")
    print("图表已保存到", results_dir, "目录")
    
    # 列出生成的图表文件
    print("\n生成的图表文件：")
    for file in os.listdir(results_dir):
        if file.endswith('.png'):
            print("  -", file)

if __name__ == "__main__":
    main()