import json
import os

class FOGConfig:
    """
    FOG仿真参数配置类
    用于管理FOG仿真的所有参数
    
    Attributes:
        sagnac_params: Sagnac效应参数
        interferometer_params: 干涉仪参数
        modulator_params: 相位调制器参数
        demodulator_params: 解调器参数
        simulation_params: 仿真参数
    """
    
    def __init__(self):
        """
        初始化FOG仿真参数
        设置默认参数值
        """
        # Sagnac效应参数
        self.sagnac_params = {
            'wavelength': 1550e-9,  # 光波长 (m)
            'fiber_length': 1000,    # 光纤长度 (m)
            'coil_area': 0.1,        # 线圈面积 (m²)
            'num_turns': 1000        # 线圈匝数
        }
        
        # 干涉仪参数
        self.interferometer_params = {
            'input_power': 1e-3,     # 输入光功率 (W)
            'coupling_ratio': 0.5,   # 耦合器分光比
            'loss': 0.2              # 光纤损耗 (dB/km)
        }
        
        # 相位调制器参数
        self.modulator_params = {
            'modulation_frequency': 1000,  # 调制频率 (Hz)
            'modulation_amplitude': 1.0,  # 调制幅度 (rad)，保留 DC/IQ 双通道可观测性
            'modulation_type': 'square'     # 调制类型
        }
        
        # 解调器参数
        self.demodulator_params = {
            'modulation_frequency': 1000,  # 调制频率 (Hz)
            'sampling_rate': 10000         # 采样率 (Hz)
        }
        
        # 仿真参数
        self.simulation_params = {
            'duration': 0.01,         # 仿真时长 (s)
            'angular_velocity': 0.1,  # 角速度 (rad/s)，位于当前干涉模型无歧义相位范围内
            'noise_level': 0.1       # 噪声水平
        }
    
    def load_from_file(self, file_path):
        """
        从JSON文件加载配置
        
        Args:
            file_path: 配置文件路径
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Configuration file not found: {file_path}")
        
        with open(file_path, 'r') as f:
            config_data = json.load(f)
        
        # 更新参数
        if 'sagnac_params' in config_data:
            self.sagnac_params.update(config_data['sagnac_params'])
        
        if 'interferometer_params' in config_data:
            self.interferometer_params.update(config_data['interferometer_params'])
        
        if 'modulator_params' in config_data:
            self.modulator_params.update(config_data['modulator_params'])
        
        if 'demodulator_params' in config_data:
            self.demodulator_params.update(config_data['demodulator_params'])
        
        if 'simulation_params' in config_data:
            self.simulation_params.update(config_data['simulation_params'])
    
    def save_to_file(self, file_path):
        """
        将配置保存到JSON文件
        
        Args:
            file_path: 配置文件路径
        """
        config_data = {
            'sagnac_params': self.sagnac_params,
            'interferometer_params': self.interferometer_params,
            'modulator_params': self.modulator_params,
            'demodulator_params': self.demodulator_params,
            'simulation_params': self.simulation_params
        }
        
        with open(file_path, 'w') as f:
            json.dump(config_data, f, indent=4)
    
    def update_sagnac_params(self, **kwargs):
        """
        更新Sagnac效应参数
        
        Args:
            **kwargs: Sagnac效应参数
        """
        self.sagnac_params.update(kwargs)
    
    def update_interferometer_params(self, **kwargs):
        """
        更新干涉仪参数
        
        Args:
            **kwargs: 干涉仪参数
        """
        self.interferometer_params.update(kwargs)
    
    def update_modulator_params(self, **kwargs):
        """
        更新相位调制器参数
        
        Args:
            **kwargs: 相位调制器参数
        """
        self.modulator_params.update(kwargs)
    
    def update_demodulator_params(self, **kwargs):
        """
        更新解调器参数
        
        Args:
            **kwargs: 解调器参数
        """
        self.demodulator_params.update(kwargs)
    
    def update_simulation_params(self, **kwargs):
        """
        更新仿真参数
        
        Args:
            **kwargs: 仿真参数
        """
        self.simulation_params.update(kwargs)
    
    def get_config_dict(self):
        """
        获取完整配置字典
        
        Returns:
            config_dict: 完整配置字典
        """
        return {
            'sagnac_params': self.sagnac_params,
            'interferometer_params': self.interferometer_params,
            'modulator_params': self.modulator_params,
            'demodulator_params': self.demodulator_params,
            'simulation_params': self.simulation_params
        }
    
    def __str__(self):
        """
        返回配置字符串表示
        
        Returns:
            config_str: 配置字符串
        """
        return json.dumps(self.get_config_dict(), indent=2)
