"""
配置文件读取模块
用于读取和解析 environment.yml 配置文件
"""
import yaml
import json
import os

class Config:
    def __init__(self, config_file='environment.yml'):
        """
        初始化配置对象
        :param config_file: 配置文件路径，默认为当前目录下的 environment.yml
        """
        # 获取当前脚本所在目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(current_dir, config_file)
        
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"配置文件 {config_path} 不存在")
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)
    
    @property
    def database(self):
        """获取数据库配置"""
        return self._config.get('database', {})
    
    @property
    def cookies(self):
        """获取 cookies 配置，从 cookies.json 文件中读取"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        cookies_path = os.path.join(current_dir, 'cookies.json')
        
        if not os.path.exists(cookies_path):
            return []
        
        try:
            with open(cookies_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"读取 cookies.json 失败: {e}")
            return []
    
    @property
    def crawler(self):
        """获取爬虫配置"""
        return self._config.get('crawler', {})
    
    def get(self, key, default=None):
        """
        获取配置项
        :param key: 配置键
        :param default: 默认值
        :return: 配置值
        """
        return self._config.get(key, default)


# 全局配置对象
config = Config()
