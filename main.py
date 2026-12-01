#!/usr/bin/env python3
"""
光纤陀螺（FOG）仿真系统主程序
实现FOG完整仿真流程，包括初始化组件、运行仿真、处理结果、可视化和日志保存
"""

import argparse
import logging
import os
import sys
import json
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
    # Windows CI and redirected terminals may default to cp1252/cp936.
    # argparse help contains Chinese text; force a deterministic UTF-8 stream.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")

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
        modulated_phase = modulator.apply_modulation(phase_difference_array, time_array)
        
        if np.max(np.abs(phase_difference_array)) >= np.pi:
            raise ValueError("Sagnac phase exceeds the unambiguous (-pi, pi) range; reduce angular velocity")

        # 3.3 生成含耦合器可见度与光纤损耗的干涉信号
        coupling_ratio = float(config.interferometer_params["coupling_ratio"])
        fringe_visibility = 2.0 * np.sqrt(coupling_ratio * (1.0 - coupling_ratio))
        fiber_length_m = float(config.sagnac_params["fiber_length"])
        fiber_loss_db = float(config.interferometer_params["loss"]) * fiber_length_m / 1000.0
        detector_power_w = float(config.interferometer_params["input_power"]) * 10.0 ** (-fiber_loss_db / 10.0)
        _, interference_signal = interferometer.generate_interference_signal(
            modulated_phase,
            duration=duration,
            sampling_rate=sampling_rate,
            fiber_length_m=fiber_length_m,
        )

        # 3.4 信号处理：滤波信号用于观察；同步解调使用未滤波探测信号
        noisy_signal = signal_processor.add_noise(interference_signal, noise_level)
        filtered_signal = signal_processor.low_pass_filter(noisy_signal, 2000)

        # 3.5 每个完整调制周期输出一个相位估计
        demod_time, demodulated_phase_series = demodulator.demodulate_phase_series(
            noisy_signal,
            time_array,
            input_power=detector_power_w,
            modulation_amplitude=float(config.modulator_params["modulation_amplitude"]),
            modulation_type=str(config.modulator_params["modulation_type"]),
            fringe_visibility=fringe_visibility,
        )
        demodulated_phase = float(np.mean(demodulated_phase_series))
        logger.info("周期同步解调相位均值: %.6f rad", demodulated_phase)

        # 4. 独立重复试验统计：每次记录的周期相位序列先求均值，
        # 多次记录均值只用于重复性统计，不能当作连续角速度时间序列。
        logger.info("进行独立重复试验统计")
        demodulated_phases = [demodulated_phase]
        for _ in range(9):
            trial_noisy_signal = signal_processor.add_noise(interference_signal, noise_level)
            _, trial_phase_series = demodulator.demodulate_phase_series(
                trial_noisy_signal,
                time_array,
                input_power=detector_power_w,
                modulation_amplitude=float(config.modulator_params["modulation_amplitude"]),
                modulation_type=str(config.modulator_params["modulation_type"]),
                fringe_visibility=fringe_visibility,
            )
            demodulated_phases.append(float(np.mean(trial_phase_series)))

        repeated_trial_mean_phase = float(np.mean(demodulated_phases))
        repeated_trial_std_phase = float(np.std(demodulated_phases))
        reference_phase = np.full(
            len(demodulated_phases), float(np.mean(phase_difference_array))
        )
        error_stats = error_analyzer.calculate_error_statistics(
            np.asarray(demodulated_phases), reference_phase
        )

        logger.info(
            "重复试验统计: 平均解调相位=%.6f rad, 标准差=%.6f rad; "
            "Allan/零偏稳定性/ARW 暂不可用，需在周期相位序列上进一步完成稳定性定义与验证",
            repeated_trial_mean_phase, repeated_trial_std_phase
        )
        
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
                    'angular_velocity': float(base_angular_velocity),
                    'angular_velocity_type': angular_velocity_type,
                    'sine_frequency': float(sine_frequency) if angular_velocity_type == 'sine' else None,
                    'sampling_rate': sampling_rate,
                    'noise_level': noise_level
                },
                'results': {
                    'sagnac_phase': float(sagnac_phase),
                    'demodulated_phase': float(demodulated_phase),
                    'repeated_trial_mean_phase': repeated_trial_mean_phase,
                    'repeated_trial_std_phase': repeated_trial_std_phase,
                    'bias_instability': None,
                    'bias_instability_tau': None,
                    'angular_random_walk': None,
                    'stability_metrics_status': 'unavailable_no_continuous_rate_series',
                    'error_stats': error_stats,
                    'allan_tau': [],
                    'allan_var': []
                },
                'config': config.get_config_dict()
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
                'repeated_trial_mean_phase': repeated_trial_mean_phase,
                'repeated_trial_std_phase': repeated_trial_std_phase,
                'bias_instability': None,
                'angular_random_walk': None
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
            logger.info(f"重复试验平均解调相位: {result['results']['repeated_trial_mean_phase']:.6f} rad")
            logger.info(f"重复试验相位标准差: {result['results']['repeated_trial_std_phase']:.6f} rad")
            logger.info("Allan 方差、零偏不稳定性和角度随机游走：暂不可用，尚无连续角速度估计序列")
            return 0
        else:
            logger.error(f"仿真失败: {result['message']}")
            return 1
            
    except Exception as e:
        logger.error(f"主程序执行失败: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    exit(main())
