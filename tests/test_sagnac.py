import pytest
import numpy as np
from fog_simulation.core.sagnac import Sagnac

class TestSagnac:
    """
    测试Sagnac效应计算类
    """
    
    def setup_method(self):
        """
        设置测试环境
        """
        self.sagnac = Sagnac(
            wavelength=1550e-9,
            fiber_length=1000,
            coil_area=0.1,
            num_turns=1000
        )
    
    def test_initialization(self):
        """
        测试Sagnac类初始化
        """
        assert self.sagnac.wavelength == 1550e-9
        assert self.sagnac.fiber_length == 1000
        assert self.sagnac.coil_area == 0.1
        assert self.sagnac.num_turns == 1000
        assert self.sagnac.c == 299792458
    
    def test_calculate_phase_difference(self):
        """
        测试相位差计算
        """
        # 测试零角速度情况
        phase_diff_zero = self.sagnac.calculate_phase_difference(0)
        assert phase_diff_zero == 0
        
        # 测试非零角速度情况
        angular_velocity = 1.0  # rad/s
        phase_diff = self.sagnac.calculate_phase_difference(angular_velocity)
        
        # 计算理论值
        expected_phase_diff = (4 * np.pi * self.sagnac.coil_area * self.sagnac.num_turns * angular_velocity) / \
                             (self.sagnac.wavelength * self.sagnac.c)
        
        assert np.isclose(phase_diff, expected_phase_diff, atol=1e-10)
    
    def test_calculate_optical_path_difference(self):
        """
        测试光程差计算
        """
        # 测试零角速度情况
        opd_zero = self.sagnac.calculate_optical_path_difference(0)
        assert opd_zero == 0
        
        # 测试非零角速度情况
        angular_velocity = 1.0  # rad/s
        opd = self.sagnac.calculate_optical_path_difference(angular_velocity)
        
        # 计算理论值
        expected_opd = (4 * self.sagnac.coil_area * self.sagnac.num_turns * angular_velocity) / self.sagnac.c
        
        assert np.isclose(opd, expected_opd, atol=1e-10)
    
    def test_set_parameters(self):
        """
        测试参数设置功能
        """
        # 设置新参数
        new_wavelength = 1310e-9
        new_fiber_length = 2000
        new_coil_area = 0.2
        new_num_turns = 2000
        
        self.sagnac.set_parameters(
            wavelength=new_wavelength,
            fiber_length=new_fiber_length,
            coil_area=new_coil_area,
            num_turns=new_num_turns
        )
        
        # 验证参数已更新
        assert self.sagnac.wavelength == new_wavelength
        assert self.sagnac.fiber_length == new_fiber_length
        assert self.sagnac.coil_area == new_coil_area
        assert self.sagnac.num_turns == new_num_turns
    
    def test_phase_difference_linearity(self):
        """
        测试相位差与角速度的线性关系
        """
        # 测试不同角速度下的相位差
        angular_velocities = [0.1, 0.5, 1.0, 2.0, 5.0]
        phase_diffs = []
        
        for omega in angular_velocities:
            phase_diffs.append(self.sagnac.calculate_phase_difference(omega))
        
        # 检查相位差与角速度是否线性相关
        # 计算相邻点的斜率
        slopes = []
        for i in range(len(angular_velocities) - 1):
            slope = (phase_diffs[i+1] - phase_diffs[i]) / (angular_velocities[i+1] - angular_velocities[i])
            slopes.append(slope)
        
        # 检查所有斜率是否接近
        reference_slope = slopes[0]
        for slope in slopes[1:]:
            assert np.isclose(slope, reference_slope, rtol=1e-10)
