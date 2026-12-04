#!/usr/bin/env python3
"""
光纤陀螺（FOG）仿真系统主程序
实现FOG完整仿真流程，包括初始化组件、运行仿真、处理结果、可视化和日志保存
"""

import argparse
import logging
import os
import json
import sys
import time
import numpy as np
from fog_simulation import (
    Sagnac, Interferometer, PhaseModulator, Demodulator,
    FOGConfig, SignalProcessor, ErrorAnalyzer, Plotter
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('fog_simulation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('FOG_SIMULATION')


def parse_arguments():
    """
    解析命令行参数
    
    Returns:
        argparse.Namespace: 命令行参数
    """
    parser = argparse.ArgumentParser(description='光纤陀螺（FOG）仿真系统')
    parser.add_argument('--config', type=str, default=None, help='配置文件路径')
    parser.add_argument('--duration', type=float, default=None, help='仿真时长（秒）')
    parser.add_argument('--angular_velocity', type=float, default=None, help='角速度（rad/s）')
    parser.add_argument('--angular_velocity_type', type=str, default='constant', choices=['constant', 'sine'], 
                        help='角速度类型：constant（常值）或sine（正弦）')
    parser.add_argument('--sine_frequency', type=float, default=10, help='正弦角速度的频率（Hz），仅当angular_velocity_type为sine时有效')
    parser.add_argument('--output_dir', type=str, default='output', help='输出目录')
    parser.add_argument('--visualize', action='store_true', help='可视化结果')
    parser.add_argument('--save_data', action='store_true', help='保存仿真数据')
    
    return parser.parse_args()


def setup_output_directory(output_dir):
    """
    设置输出目录
    
    Args:
        output_dir: 输出目录路径
    
    Returns:
        str: 输出目录路径
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        logger.info(f"创建输出目录: {output_dir}")
    
    return output_dir


def run_fog_simulation(config, args):
    """
    运行FOG仿真
    
    Args:
        config: FOG配置对象
        args: 命令行参数
        
    Returns:
        dict: 仿真结果
    """
    try:
        logger.info("开始FOG仿真")
        start_time = time.time()
        
        # 1. 初始化各模块
        logger.info("初始化仿真模块")
        # 初始化萨格纳克组件：角速度->相位差
        sagnac = Sagnac(**config.sagnac_params)
        # 初始化干涉仪组件：相位差->干涉信号（光强）
        interferometer = Interferometer(**config.interferometer_params)
        # 初始化相位调制器组件：相位差->调制信号（相位）
        modulator = PhaseModulator(**config.modulator_params)
        # 初始化解调器组件：调制信号（相位）->相位差
        demodulator = Demodulator(**config.demodulator_params)
        # 初始化信号处理器组件：处理干涉信号（光强）->解调信号（相位差）
        signal_processor = SignalProcessor(sampling_rate=config.demodulator_params['sampling_rate'])
        # 初始化误差分析器组件：分析解调信号（相位差）->误差指标
        error_analyzer = ErrorAnalyzer(sampling_rate=config.demodulator_params['sampling_rate'])
        plotter = Plotter()
        
        # 2. 仿真参数
        logger.info("设置仿真参数")
        # 设置仿真时长
        duration = args.duration if args.duration is not None else config.simulation_params['duration']
        # 设置角速度
        base_angular_velocity = args.angular_velocity if args.angular_velocity is not None else config.simulation_params['angular_velocity']
        # 设置角速度类型
        angular_velocity_type = args.angular_velocity_type
        # 设置正弦角速度的频率
        sine_frequency = args.sine_frequency
        # 设置采样率
        sampling_rate = config.demodulator_params['sampling_rate']
        # 设置噪声水平，即噪声的标准差，噪声均值默认为0
        noise_level = config.simulation_params['noise_level']
        
        # 生成时间序列
        time_array = np.arange(0, duration, 1/sampling_rate)
        
        # 根据类型生成角速度序列
        if angular_velocity_type == 'constant':
            angular_velocity_array = np.ones_like(time_array) * base_angular_velocity
            angular_velocity_str = f"{base_angular_velocity} rad/s (常值)"
        else:  # sine
            angular_velocity_array = base_angular_velocity * np.sin(2 * np.pi * sine_frequency * time_array)
            angular_velocity_str = f"{base_angular_velocity} rad/s (正弦, {sine_frequency} Hz)"
        
        logger.info(f"仿真参数: 时长={duration}s, 角速度={angular_velocity_str}, 采样率={sampling_rate}Hz, 噪声水平={noise_level}")
        
        # 3. 运行仿真
        logger.info("运行仿真核心算法")
        
        # 3.1 计算Sagnac相位差
        # 根据角速度类型计算相位差
        if angular_velocity_type == 'constant':
            # 常值角速度，直接计算单个相位差值
            sagnac_phase = sagnac.calculate_phase_difference(base_angular_velocity)
            # 创建相位差序列（调制前的相位）
            phase_difference_array = np.ones_like(time_array) * sagnac_phase
            logger.info(f"Sagnac相位差: {sagnac_phase} rad")
        else:  # sine
            # 正弦角速度，计算每个时间点的相位差
            phase_difference_array = sagnac.calculate_phase_difference(angular_velocity_array)
            # 使用第一个值作为参考值进行日志输出
            sagnac_phase = phase_difference_array[0]
            logger.info(f"Sagnac相位差范围: {np.min(phase_difference_array):.6f} ~ {np.max(phase_difference_array):.6f} rad")
        
        # 3.2 应用相位调制
        modulation_reference = modulator.generate_modulation_signal(time_array)
        modulated_phase = phase_difference_array + modulation_reference

        def estimate_phase(signal):
            return demodulator.demodulate_interference(
                signal, modulation_reference, interferometer.input_power,
                square=modulator.modulation_type == 'square',
            )
        
        # 3.3 生成干涉信号
        _, interference_signal = interferometer.generate_interference_signal(
            modulated_phase,
            duration=duration,
            sampling_rate=sampling_rate
        )
        
        # 3.4 信号处理
        noisy_signal = signal_processor.add_noise(interference_signal, noise_level)
        filtered_signal = signal_processor.low_pass_filter(noisy_signal, 2000)
        
        # 3.5 解调信号
        demodulated_phase = estimate_phase(noisy_signal)
        logger.info(f"解调相位差: {demodulated_phase} rad")
        
        # 4. 误差分析
        logger.info("进行误差分析")
        
        # 生成多组解调结果用于误差分析
        demodulated_phases = []
        for _ in range(10):
            noisy_signal = signal_processor.add_noise(interference_signal, noise_level)
            demodulated_phases.append(estimate_phase(noisy_signal))
        
        # 计算零偏稳定性
        bias = error_analyzer.calculate_bias(demodulated_phases)
        bias_instability, tau = error_analyzer.calculate_bias_instability(demodulated_phases)
        
        # 计算Allan方差
        allan_tau, allan_var = error_analyzer.calculate_allan_variance(demodulated_phases)
        
        # 计算角度随机游走
        angular_random_walk = error_analyzer.calculate_angular_random_walk(demodulated_phases)
        
        # 计算误差统计
        if angular_velocity_type == 'constant':
            # 常值角速度，使用单个相位差作为参考
            reference_phase = np.ones_like(demodulated_phases) * sagnac_phase
        else:  # sine
            # 正弦角速度，使用相位差数组的平均值作为参考
            reference_phase = np.ones_like(demodulated_phases) * np.mean(phase_difference_array)
        
        error_stats = error_analyzer.calculate_error_statistics(demodulated_phases, reference_phase)
        
        logger.info(f"误差分析结果: 零偏={bias:.6f} rad, 零偏不稳定性={bias_instability:.6f} rad, 角度随机游走={angular_random_walk:.6f} rad/√h")
        
        # 5. 结果可视化
        if args.visualize:
            logger.info("可视化仿真结果")
            output_dir = setup_output_directory(args.output_dir)
            
            # 5.0 绘制FOG信号综合分析图（角速度、相位差、干涉光强）
            plotter.plot_fog_signals(
                time_array, angular_velocity_array, phase_difference_array, interference_signal,
                title='FOG信号分析',
                save_path=os.path.join(output_dir, 'fog_signals_analysis.png')
            )
            
            # 5.1 绘制干涉信号
            plotter.plot_time_domain(
                time_array, interference_signal, 
                title='原始干涉信号', 
                xlabel='时间 (s)', 
                ylabel='光强 (W)',
                signal_name='干涉信号',
                save_path=os.path.join(output_dir, 'interference_signal.png')
            )
            
            # 5.2 绘制带有噪声的信号
            plotter.plot_time_domain(
                time_array, noisy_signal, 
                title='带有噪声的干涉信号', 
                xlabel='时间 (s)', 
                ylabel='光强 (W)',
                signal_name='噪声信号',
                save_path=os.path.join(output_dir, 'noisy_signal.png')
            )
            
            # 5.3 绘制滤波后的信号
            plotter.plot_time_domain(
                time_array, filtered_signal, 
                title='滤波后的干涉信号', 
                xlabel='时间 (s)', 
                ylabel='光强 (W)',
                signal_name='滤波信号',
                save_path=os.path.join(output_dir, 'filtered_signal.png')
            )
            
            # 5.4 绘制Allan方差
            plotter.plot_allan_variance(
                allan_tau, allan_var, 
                title='Allan方差图',
                save_path=os.path.join(output_dir, 'allan_variance.png')
            )
            
            # 5.5 绘制误差统计
            plotter.plot_error_stats(
                error_stats, 
                title='误差统计',
                save_path=os.path.join(output_dir, 'error_stats.png')
            )
        
        # 6. 保存仿真数据
        if args.save_data:
            logger.info("保存仿真数据")
            output_dir = setup_output_directory(args.output_dir)
            
            # 保存仿真结果
            simulation_result = {
                'simulation_params': {
                    'duration': duration,
                    'angular_velocity': base_angular_velocity,
                    'angular_velocity_type': angular_velocity_type,
                    'sine_frequency_hz': sine_frequency if angular_velocity_type == 'sine' else None,
                    'modulation_type': modulator.modulation_type,
                    'sampling_rate': sampling_rate,
                    'noise_level': noise_level
                },
                'results': {
                    'sagnac_phase': float(sagnac_phase),
                    'demodulated_phase': float(demodulated_phase),
                    'bias': float(bias),
                    'bias_instability': float(bias_instability),
                    'bias_instability_tau': float(tau),
                    'angular_random_walk': float(angular_random_walk),
                    'error_stats': error_stats,
                    'allan_tau': allan_tau.tolist(),
                    'allan_var': allan_var.tolist()
                },
                'config': config.get_config_dict(),
                'telemetry': {
                    'time_s': time_array.tolist(),
                    'angular_velocity_rad_s': angular_velocity_array.tolist(),
                    'reference_phase_rad': phase_difference_array.tolist(),
                    'interference_power_w': interference_signal.tolist(),
                }
            }
            
            # 保存为JSON文件
            result_file = os.path.join(output_dir, 'simulation_result.json')
            with open(result_file, 'w') as f:
                json.dump(simulation_result, f, indent=4)
            logger.info(f"仿真结果已保存到: {result_file}")
        
        end_time = time.time()
        logger.info(f"FOG仿真完成，耗时: {end_time - start_time:.2f}秒")
        
        return {
            'success': True,
            'message': 'FOG仿真成功完成',
            'duration': end_time - start_time,
            'results': {
                'sagnac_phase': sagnac_phase,
                'demodulated_phase': demodulated_phase,
                'bias': bias,
                'bias_instability': bias_instability,
                'angular_random_walk': angular_random_walk
            }
        }
        
    except Exception as e:
        logger.error(f"FOG仿真失败: {str(e)}", exc_info=True)
        return {
            'success': False,
            'message': f'FOG仿真失败: {str(e)}',
            'duration': 0,
            'results': {}
        }


def main():
    """
    主函数
    """
    # 解析命令行参数
    args = parse_arguments()
    
    # 配置日志
    log_file = os.path.join(args.output_dir, 'simulation.log')
    os.makedirs(args.output_dir, exist_ok=True)
    
    # 设置日志格式
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger('FOG_SIMULATION')
    logger.info(f"启动FOG仿真系统，输出目录: {args.output_dir}")
    
    try:
        # 1. 加载配置
        config = FOGConfig()
        if args.config:
            logger.info(f"加载配置文件: {args.config}")
            config.load_from_file(args.config)
        
        # 2. 运行仿真
        result = run_fog_simulation(config, args)
        
        # 3. 输出结果
        if result['success']:
            logger.info(f"仿真结果: {result['message']}")
            logger.info(f"仿真时长: {result['duration']:.4f}秒")
            logger.info(f"Sagnac相位差: {result['results']['sagnac_phase']:.6f} rad")
            logger.info(f"解调相位差: {result['results']['demodulated_phase']:.6f} rad")
            logger.info(f"零偏: {result['results']['bias']:.6f} rad")
            logger.info(f"零偏不稳定性: {result['results']['bias_instability']:.6f} rad")
            logger.info(f"角度随机游走: {result['results']['angular_random_walk']:.6f} rad/√h")
            return 0
        else:
            logger.error(f"仿真失败: {result['message']}")
            return 1
            
    except Exception as e:
        logger.error(f"主程序执行失败: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
    exit(main())
