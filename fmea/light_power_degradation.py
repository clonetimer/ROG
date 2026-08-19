#!/usr/bin/env python3
"""
光源功率衰减故障仿真脚本
模拟FOG系统中光源功率衰减的故障场景
"""

import numpy as np
import json
import os
import sys
import logging

# 添加项目根目录到Python路径
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from fog_simulation import (
    Sagnac, Interferometer, PhaseModulator, Demodulator,
    FOGConfig, SignalProcessor, ErrorAnalyzer, Plotter
)
from fog_simulation.fault_simulation import FaultInjector, FaultSimulation, FMEAEntry

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('light_power_degradation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('LIGHT_POWER_DEGRADATION')

class LightPowerDegradationInjector(FaultInjector):
    """
    光源功率衰减故障注入器
    用于模拟FOG系统中输入光功率降低的故障
    """
    
    def __init__(self):
        """
        初始化光源功率衰减故障注入器
        """
        # FMEA数据
        fmea_data = FMEAEntry(
            failure_mode="输入光功率降低",
            potential_causes=["激光二极管老化", "电源不稳定", "光学元件污染"],
            failure_effects=["干涉信号幅度减小", "噪声水平升高", "解调精度下降", "信噪比降低"],
            severity=7,
            occurrence=7,
            detection=3,
            rpn=7*7*3
        )
        
        super().__init__(name="光源功率衰减", description="模拟输入光功率降低的故障", fmea_data=fmea_data)
    
    def inject_fault(self, component, time):
        """
        向干涉仪组件注入光源功率衰减故障
        
        Args:
            component: 干涉仪组件
            time: 当前仿真时间
            
        Returns:
            注入故障后的干涉仪组件
        """
        if not self.fault_active:
            return component
        
        # 检查组件类型是否为Interferometer
        if not isinstance(component, Interferometer):
            logger.error(f"组件类型错误，应为Interferometer，实际为{type(component).__name__}")
            return component
        
        # 获取故障参数
        power_reduction = self.fault_parameters.get('power_reduction', 0.5e-3)  # 默认降低0.5mW
        activation_time = self.fault_parameters.get('activation_time', 0.5)  # 默认在0.5秒时激活
        
        # 检查是否已经注入过故障
        if not hasattr(component, '_fault_injected'):
            # 在指定时间后注入故障，且只注入一次
            if time >= activation_time:
                # 降低输入光功率
                component.input_power -= power_reduction
                # 确保功率不低于0
                component.input_power = max(0, component.input_power)
                logger.info(f"在时间{time}s注入光源功率衰减故障，当前功率: {component.input_power}W")
                # 标记为已注入故障
                component._fault_injected = True
        
        return component
    
    def validate_fault(self, data):
        """
        验证光源功率衰减故障是否被正确注入
        
        Args:
            data: 包含故障前后数据的字典
            
        Returns:
            故障是否被正确注入
        """
        # 检查故障前后的信号幅度变化
        if 'before_fault' in data and 'after_fault' in data:
            before_amplitude = np.max(np.abs(data['before_fault']['interference_signal']))
            after_amplitude = np.max(np.abs(data['after_fault']['interference_signal']))
            
            # 信号幅度应该降低
            if after_amplitude < before_amplitude * 0.8:  # 幅度降低超过20%
                logger.info(f"光源功率衰减故障验证通过: 故障前幅度={before_amplitude:.6f}，故障后幅度={after_amplitude:.6f}")
                return True
            else:
                logger.warning(f"光源功率衰减故障验证失败: 故障前幅度={before_amplitude:.6f}，故障后幅度={after_amplitude:.6f}")
                return False
        
        logger.error("验证数据不完整")
        return False

def run_light_power_degradation_simulation():
    """
    运行光源功率衰减故障仿真
    """
    logger.info("开始光源功率衰减故障仿真")
    
    # 1. 初始化配置
    config = FOGConfig()
    config.update_simulation_params(
        duration=1.0,         # 仿真时长1秒
        angular_velocity=1.0,  # 角速度1rad/s
        noise_level=0.01       # 噪声水平0.01
    )
    
    # 2. 设置故障参数
    fault_params = {
        'power_reduction': 0.5e-3,  # 输入光功率降低0.5mW
        'activation_time': 0.5       # 0.5秒时激活故障
    }
    
    # 3. 初始化故障注入器
    fault_injector = LightPowerDegradationInjector()
    fault_simulation = FaultSimulation()
    fault_simulation.add_fault_injector(fault_injector)
    
    # 4. 运行正常仿真（无故障）
    logger.info("运行正常仿真（无故障）")
    
    # 初始化各模块
    sagnac = Sagnac(**config.sagnac_params)
    interferometer = Interferometer(**config.interferometer_params)
    modulator = PhaseModulator(**config.modulator_params)
    demodulator = Demodulator(**config.demodulator_params)
    signal_processor = SignalProcessor(sampling_rate=config.demodulator_params['sampling_rate'])
    error_analyzer = ErrorAnalyzer(sampling_rate=config.demodulator_params['sampling_rate'])
    
    # 生成时间序列
    sampling_rate = config.demodulator_params['sampling_rate']
    duration = config.simulation_params['duration']
    time_array = np.arange(0, duration, 1/sampling_rate)
    
    # 生成正弦角速度信号 (频率0.5 Hz，振幅1.0 rad/s)
    freq = 0.5
    omega = 1.0 * np.sin(2 * np.pi * freq * time_array)
    
    # 正常仿真计算 (使用平均角速度进行计算)
    avg_omega = np.mean(omega)
    sagnac_phase = sagnac.calculate_phase_difference(avg_omega)
    modulated_phase = modulator.apply_modulation(sagnac_phase, time_array)
    _, interference_signal = interferometer.generate_interference_signal(
        modulated_phase,
        duration=duration,
        sampling_rate=sampling_rate
    )
    noisy_signal = signal_processor.add_noise(interference_signal, config.simulation_params['noise_level'])
    filtered_signal = signal_processor.low_pass_filter(noisy_signal, 2000)
    demodulated_phase = demodulator.demodulate(filtered_signal, time_array)
    
    # 收集正常仿真数据
    normal_data = {
        'sagnac_phase': float(sagnac_phase),
        'demodulated_phase': float(demodulated_phase),
        'interference_signal': interference_signal.tolist(),
        'noisy_signal': noisy_signal.tolist(),
        'filtered_signal': filtered_signal.tolist(),
        'input_power': interferometer.input_power
    }
    
    # 5. 运行故障仿真
    logger.info("运行故障仿真")
    
    # 重新初始化模块
    sagnac = Sagnac(**config.sagnac_params)
    interferometer = Interferometer(**config.interferometer_params)
    modulator = PhaseModulator(**config.modulator_params)
    demodulator = Demodulator(**config.demodulator_params)
    signal_processor = SignalProcessor(sampling_rate=config.demodulator_params['sampling_rate'])
    error_analyzer = ErrorAnalyzer(sampling_rate=config.demodulator_params['sampling_rate'])
    
    # 激活故障
    fault_simulation.activate_fault("光源功率衰减", **fault_params)
    
    # 故障仿真计算
    
    # 生成正弦角速度信号 (与正常仿真相同的参数)
    freq = 0.5
    omega_fault = 1.0 * np.sin(2 * np.pi * freq * time_array)
    
    # 故障仿真计算 (使用平均角速度进行计算)
    avg_omega_fault = np.mean(omega_fault)
    sagnac_phase_fault = sagnac.calculate_phase_difference(avg_omega_fault)
    modulated_phase_fault = modulator.apply_modulation(sagnac_phase_fault, time_array)
    
    # 在每个时间步注入故障
    faulty_interferometer = interferometer
    for i, t in enumerate(time_array):
        faulty_interferometer = fault_simulation.inject_faults(faulty_interferometer, t)
    
    _, interference_signal_fault = faulty_interferometer.generate_interference_signal(
        modulated_phase_fault,
        duration=duration,
        sampling_rate=sampling_rate
    )
    noisy_signal_fault = signal_processor.add_noise(interference_signal_fault, config.simulation_params['noise_level'])
    filtered_signal_fault = signal_processor.low_pass_filter(noisy_signal_fault, 2000)
    demodulated_phase_fault = demodulator.demodulate(filtered_signal_fault, time_array)
    
    # 收集故障仿真数据
    fault_data = {
        'sagnac_phase': float(sagnac_phase_fault),
        'demodulated_phase': float(demodulated_phase_fault),
        'interference_signal': interference_signal_fault.tolist(),
        'noisy_signal': noisy_signal_fault.tolist(),
        'filtered_signal': filtered_signal_fault.tolist(),
        'input_power': faulty_interferometer.input_power
    }
    
    # 6. 验证故障
    logger.info("验证故障注入效果")
    validation_data = {
        'before_fault': normal_data,
        'after_fault': fault_data
    }
    validation_result = fault_simulation.validate_faults(validation_data)
    
    # 7. 生成FMEA报告
    logger.info("生成FMEA报告")
    fmea_reports = fault_simulation.get_fmea_reports()
    
    # 8. 生成仿真结果
    simulation_result = {
        'simulation_params': {
            'duration': duration,
            'angular_velocity': config.simulation_params['angular_velocity'],
            'sampling_rate': sampling_rate,
            'noise_level': config.simulation_params['noise_level']
        },
        'fault_params': fault_params,
        'normal_data': normal_data,
        'fault_data': fault_data,
        'validation_result': validation_result,
        'fmea_reports': fmea_reports,
        'config': config.get_config_dict()
    }
    
    # 9. 保存仿真结果
    output_dir = 'output/light_power_degradation'
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    result_file = os.path.join(output_dir, 'simulation_result.json')
    with open(result_file, 'w') as f:
        json.dump(simulation_result, f, indent=4)
    
    logger.info(f"仿真结果已保存到: {result_file}")
    
    # 10. 生成可视化结果
    logger.info("生成可视化结果")
    plotter = Plotter()
    
    # 绘制正常和故障情况下的干涉信号对比
    plotter.plot_multiple_signals(
        time_array, [normal_data['interference_signal'], fault_data['interference_signal']],
        titles='光源功率衰减故障前后干涉信号对比',
        xlabel='时间 (s)',
        ylabel='光强 (W)',
        signal_names=['正常信号', '故障信号'],
        save_path=os.path.join(output_dir, 'interference_signal_comparison.png')
    )
    
    # 绘制正常和故障情况下的解调相位差对比
    # 使用单个信号绘制
    plotter.plot_time_domain(
        time_array, [demodulated_phase] * len(time_array),
        title='正常解调相位差',
        xlabel='时间 (s)',
        ylabel='相位差 (rad)',
        signal_name='正常相位差',
        save_path=os.path.join(output_dir, 'normal_phase.png')
    )
    
    plotter.plot_time_domain(
        time_array, [demodulated_phase_fault] * len(time_array),
        title='故障解调相位差',
        xlabel='时间 (s)',
        ylabel='相位差 (rad)',
        signal_name='故障相位差',
        save_path=os.path.join(output_dir, 'fault_phase.png')
    )
    
    logger.info("光源功率衰减故障仿真完成")
    
    return simulation_result

if __name__ == "__main__":
    run_light_power_degradation_simulation()
