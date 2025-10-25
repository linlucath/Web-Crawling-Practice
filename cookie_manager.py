"""
Cookie自动获取模块
支持从Chrome浏览器中自动获取指定网站的cookies
"""
import browser_cookie3
import time
import json
import os
from typing import Dict, Optional
from pathlib import Path


class CookieManager:
    """Cookie管理器，用于从浏览器中获取cookies"""
    
    def __init__(self, domain: str = 'bbs.uestc.edu.cn'):
        """
        初始化Cookie管理器
        :param domain: 目标网站域名
        """
        self.domain = domain
    
    def get_cookies_from_chrome(self) -> Dict[str, str]:
        """
        从Chrome浏览器中读取指定域名的cookies
        :return: cookies字典
        """
        try:
            # 从Chrome浏览器读取cookies
            cj = browser_cookie3.chrome(domain_name=self.domain)
            
            # 将cookiejar转换为字典
            cookies = {}
            for cookie in cj:
                cookies[cookie.name] = cookie.value
            
            if not cookies:
                print(f"警告: 未从Chrome浏览器中找到 {self.domain} 的cookies")
                print(f"请确保已在Chrome浏览器中登录 {self.domain}")
                return {}
            
            print(f"成功从Chrome浏览器读取到 {len(cookies)} 个cookies")
            return cookies
            
        except Exception as e:
            print(f"从Chrome读取cookies失败: {e}")
            print("\n可能的解决方案:")
            print("1. 确保Chrome浏览器已关闭")
            print("2. 确保已在Chrome中访问并登录过该网站")
            print("3. 如果使用Windows，可能需要管理员权限")
            return {}
    
    def get_cookies_from_edge(self) -> Dict[str, str]:
        """
        从Edge浏览器中读取指定域名的cookies
        :return: cookies字典
        """
        try:
            cj = browser_cookie3.edge(domain_name=self.domain)
            
            cookies = {}
            for cookie in cj:
                cookies[cookie.name] = cookie.value
            
            if not cookies:
                print(f"警告: 未从Edge浏览器中找到 {self.domain} 的cookies")
                return {}
            
            print(f"成功从Edge浏览器读取到 {len(cookies)} 个cookies")
            return cookies
            
        except Exception as e:
            print(f"从Edge读取cookies失败: {e}")
            return {}
    
    def get_cookies_from_file(self, filepath: str = 'cookies.json') -> Dict[str, str]:
        """
        从JSON文件中读取cookies
        支持两种格式:
        1. 字典格式: {"cookie_name": "cookie_value"}
        2. Cookie-Editor导出的数组格式: [{"name": "...", "value": "..."}, ...]
        
        :param filepath: cookies文件路径
        :return: cookies字典
        """
        try:
            file_path = Path(filepath)
            if not file_path.exists():
                print(f"Cookie文件不存在: {filepath}")
                return {}
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 如果是数组格式(Cookie-Editor导出的格式)
            if isinstance(data, list):
                cookies = {}
                for cookie in data:
                    if isinstance(cookie, dict) and 'name' in cookie and 'value' in cookie:
                        cookies[cookie['name']] = cookie['value']
                print(f"成功从文件读取到 {len(cookies)} 个cookies (数组格式)")
                return cookies
            # 如果是字典格式
            elif isinstance(data, dict):
                print(f"成功从文件读取到 {len(data)} 个cookies (字典格式)")
                return data
            else:
                print(f"不支持的cookies格式")
                return {}
            
        except Exception as e:
            print(f"从文件读取cookies失败: {e}")
            return {}
    
    def save_cookies_to_file(self, cookies: Dict[str, str], filepath: str = 'cookies.json'):
        """
        将cookies保存到JSON文件
        :param cookies: cookies字典
        :param filepath: 保存路径
        """
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, indent=2, ensure_ascii=False)
            print(f"Cookies已保存到: {filepath}")
        except Exception as e:
            print(f"保存cookies失败: {e}")
    
    def get_cookies_auto(self) -> Dict[str, str]:
        """
        自动尝试从可用的浏览器中读取cookies
        优先级: Chrome > Edge > cookies.json文件
        :return: cookies字典
        """
        # 先尝试Chrome
        cookies = self.get_cookies_from_chrome()
        if cookies:
            return cookies
        
        # 如果Chrome失败，尝试Edge
        print("\n尝试从Edge浏览器读取...")
        cookies = self.get_cookies_from_edge()
        if cookies:
            return cookies
        
        # 如果浏览器都失败，尝试从文件读取
        print("\n尝试从cookies.json文件读取...")
        cookies = self.get_cookies_from_file()
        if cookies:
            return cookies
        
        print("\n错误: 无法从任何来源读取cookies")
        print("\n建议的解决方案:")
        print("1. 使用浏览器扩展导出cookies (推荐)")
        print("   - Chrome: 安装 'EditThisCookie' 或 'Cookie-Editor' 扩展")
        print("   - 访问目标网站并登录")
        print("   - 点击扩展图标，导出cookies为JSON格式")
        print("   - 将导出的JSON保存为 'cookies.json' 放在当前目录")
        print("\n2. 手动创建 cookies.json 文件，格式如下:")
        print('   {')
        print('     "v3hW_2132_auth": "your_auth_value",')
        print('     "v3hW_2132_saltkey": "your_saltkey_value"')
        print('   }')
        return {}
    
    def validate_cookies(self, cookies: Dict[str, str]) -> bool:
        """
        验证cookies是否有效
        :param cookies: cookies字典
        :return: 是否有效
        """
        # 检查必要的cookie字段
        required_fields = ['v3hW_2132_auth', 'v3hW_2132_saltkey']
        
        for field in required_fields:
            if field not in cookies:
                print(f"警告: 缺少必要的cookie字段: {field}")
                return False
        
        return True


def get_browser_cookies(domain: str = 'bbs.uestc.edu.cn', 
                        browser: str = 'auto') -> Dict[str, str]:
    """
    便捷函数：从浏览器获取cookies
    
    :param domain: 目标域名
    :param browser: 浏览器类型 ('chrome', 'edge', 'auto')
    :return: cookies字典
    
    示例:
        cookies = get_browser_cookies()
        cookies = get_browser_cookies(browser='chrome')
    """
    manager = CookieManager(domain)
    
    if browser == 'chrome':
        return manager.get_cookies_from_chrome()
    elif browser == 'edge':
        return manager.get_cookies_from_edge()
    else:  # auto
        return manager.get_cookies_auto()


# 测试代码
if __name__ == '__main__':
    print("正在从浏览器读取cookies...")
    cookies = get_browser_cookies()
    
    if cookies:
        print("\n成功获取cookies:")
        for key, value in list(cookies.items())[:5]:  # 只显示前5个
            print(f"  {key}: {value[:50]}...")
        print(f"  ... 共 {len(cookies)} 个cookies")
        
        # 验证cookies
        manager = CookieManager()
        if manager.validate_cookies(cookies):
            print("\n✓ Cookies验证通过")
        else:
            print("\n✗ Cookies验证失败，可能缺少必要字段")
    else:
        print("\n✗ 未能获取cookies")
