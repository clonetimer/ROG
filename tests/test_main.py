#!/usr/bin/env python3
"""
光纤陀螺（FOG）仿真系统主程序测试
"""

import pytest
import os
import shutil
import tempfile
import subprocess
import sys
import json
from fog_simulation.config.config import FOGConfig

class TestFOGMain:
    """
    FOG仿真系统主程序测试类
    """
    
    def setup_method(self):
        """
        设置测试环境
        """
        # 创建临时目录
        self.temp_dir = tempfile.mkdtemp()
        print(f"测试临时目录: {self.temp_dir}")
    
    def teardown_method(self):
        """
        清理测试环境
        """
        # 删除临时目录
        shutil.rmtree(self.temp_dir)
        print(f"已删除测试临时目录: {self.temp_dir}")
    
    def test_main_basic(self):
        """
        测试主程序基本功能
        """
        # 运行主程序
        result = subprocess.run(
            [sys.executable, "main.py", "--duration", "0.1", "--angular_velocity", "1.0", "--output_dir", self.temp_dir],
            capture_output=True,
            text=True
        )
        
        # 验证主程序退出码
        assert result.returncode == 0, f"主程序退出码错误: {result.returncode}, 错误输出: {result.stderr}"
        
        # 验证日志文件生成
        log_file = os.path.join(self.temp_dir, "simulation.log")
        assert os.path.exists(log_file), f"日志文件未生成: {log_file}"
    
    def test_main_with_config(self):
        """
        测试主程序使用配置文件
        """
        # 创建测试配置文件
        config = FOGConfig()
        config.update_simulation_params(duration=0.1, angular_velocity=1.0)
        config_file = os.path.join(self.temp_dir, "test_config.json")
        config.save_to_file(config_file)
        
        # 运行主程序
        result = subprocess.run(
            [sys.executable, "main.py", "--config", config_file, "--output_dir", self.temp_dir],
            capture_output=True,
            text=True
        )
        
        # 验证主程序退出码
        assert result.returncode == 0, f"主程序退出码错误: {result.returncode}, 错误输出: {result.stderr}"
    
    def test_main_with_visualization(self):
        """
        测试主程序可视化功能
        """
        # 运行主程序，启用可视化
        result = subprocess.run(
            [sys.executable, "main.py", "--duration", "0.1", "--angular_velocity", "1.0", "--visualize", "--output_dir", self.temp_dir],  
            capture_output=True,
            text=True
        )
        
        # 验证主程序退出码
        assert result.returncode == 0, f"主程序退出码错误: {result.returncode}, 错误输出: {result.stderr}"
    
    def test_main_with_data_saving(self):
        """
        测试主程序数据保存功能
        """
        # 运行主程序，启用数据保存
        result = subprocess.run(
            [sys.executable, "main.py", "--duration", "0.1", "--angular_velocity", "1.0", "--save_data", "--output_dir", self.temp_dir],  
            capture_output=True,
            text=True
        )
        
        # 验证主程序退出码
        assert result.returncode == 0, f"主程序退出码错误: {result.returncode}, 错误输出: {result.stderr}"
        
        # 验证结果文件生成
        result_file = os.path.join(self.temp_dir, "simulation_result.json")
        assert os.path.exists(result_file), f"结果文件未生成: {result_file}"

        with open(result_file, "r", encoding="utf-8") as f:
            saved = json.load(f)
        assert saved["simulation_params"]["angular_velocity"] == 1.0
        assert saved["simulation_params"]["angular_velocity_type"] == "constant"
    
    def test_main_with_all_options(self):
        """
        测试主程序使用所有选项
        """
        # 运行主程序，启用所有选项
        result = subprocess.run(
            [sys.executable, "main.py", "--duration", "0.1", "--angular_velocity", "1.0", "--visualize", "--save_data", "--output_dir", self.temp_dir],
            capture_output=True,
            text=True
        )
        
        # 验证主程序退出码
        assert result.returncode == 0, f"主程序退出码错误: {result.returncode}, 错误输出: {result.stderr}"
        
        # 验证所有输出文件生成
        log_file = os.path.join(self.temp_dir, "simulation.log")
        result_file = os.path.join(self.temp_dir, "simulation_result.json")
        
        assert os.path.exists(log_file), f"日志文件未生成: {log_file}"
        assert os.path.exists(result_file), f"结果文件未生成: {result_file}"
    
    def test_main_help(self):
        """
        测试主程序帮助信息
        """
        # 运行主程序，显示帮助信息
        result = subprocess.run(
            [sys.executable, "main.py", "--help"],
            capture_output=True,
            text=True
        )
        
        # 验证主程序退出码
        assert result.returncode == 0, f"主程序退出码错误: {result.returncode}, 错误输出: {result.stderr}"
        
        # 验证帮助信息包含关键内容
        assert "--config" in result.stdout, f"帮助信息未包含--config选项: {result.stdout}"
        assert "--duration" in result.stdout, f"帮助信息未包含--duration选项: {result.stdout}"
        assert "--angular_velocity" in result.stdout, f"帮助信息未包含--angular_velocity选项: {result.stdout}"
        assert "--visualize" in result.stdout, f"帮助信息未包含--visualize选项: {result.stdout}"
        assert "--save_data" in result.stdout, f"帮助信息未包含--save_data选项: {result.stdout}"
    
    def test_main_invalid_args(self):
        """
        测试主程序无效参数处理
        """
        # 运行主程序，使用无效参数
        result = subprocess.run(
            [sys.executable, "main.py", "--invalid_arg", "value", "--output_dir", self.temp_dir],
            capture_output=True,
            text=True
        )
        
        # 验证主程序退出码非零
        assert result.returncode != 0, f"主程序应返回非零退出码，实际返回: {result.returncode}"
        
        # 验证错误信息
        assert "error:" in result.stderr.lower(), f"错误信息未包含预期内容: {result.stderr}"
