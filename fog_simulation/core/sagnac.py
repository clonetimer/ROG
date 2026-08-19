import numpy as np

class Sagnac:
    """
    Sagnac效应计算类
    用于计算旋转角速度引起的相位差
    
    Attributes:
        wavelength: 光波长 (m)
        c: 真空中的光速 (m/s)
        fiber_length: 光纤长度 (m)
        coil_area: 线圈面积 (m²)
        num_turns: 线圈匝数
    """
    
    def __init__(self, wavelength=1550e-9, fiber_length=1000, coil_area=0.1, num_turns=1000):
        """
        初始化Sagnac效应计算类
        
        Args:
            wavelength: 光波长，默认1550nm
            fiber_length: 光纤长度，默认1000m
            coil_area: 线圈面积，默认0.1m²
            num_turns: 线圈匝数，默认1000匝
        """
        self.wavelength = wavelength
        self.c = 299792458  # 真空中的光速
        self.fiber_length = fiber_length
        self.coil_area = coil_area
        self.num_turns = num_turns
    
    def calculate_phase_difference(self, angular_velocity):
        """
        计算给定角速度下的Sagnac相位差
        
        Args:
            angular_velocity: 角速度 (rad/s)
            
        Returns:
            phase_difference: Sagnac相位差 (rad)
        """
        # Sagnac相位差公式：Δφ = (4πANΩ)/(λc)
        phase_difference = (4 * np.pi * self.coil_area * self.num_turns * angular_velocity) / (self.wavelength * self.c)
        return phase_difference
    
    def calculate_optical_path_difference(self, angular_velocity):
        """
        计算给定角速度下的光程差
        
        Args:
            angular_velocity: 角速度 (rad/s)
            
        Returns:
            optical_path_difference: 光程差 (m)
        """
        # 光程差公式：ΔL = (4πR²Ω)/c = (4AΩ)/c (对于单匝线圈)
        # 对于多匝线圈，ΔL = (4AΩN)/c
        optical_path_difference = (4 * self.coil_area * self.num_turns * angular_velocity) / self.c
        return optical_path_difference
    
    def set_parameters(self, wavelength=None, fiber_length=None, coil_area=None, num_turns=None):
        """
        设置Sagnac效应计算参数
        
        Args:
            wavelength: 光波长 (m)
            fiber_length: 光纤长度 (m)
            coil_area: 线圈面积 (m²)
            num_turns: 线圈匝数
        """
        if wavelength is not None:
            self.wavelength = wavelength
        if fiber_length is not None:
            self.fiber_length = fiber_length
        if coil_area is not None:
            self.coil_area = coil_area
        if num_turns is not None:
            self.num_turns = num_turns
