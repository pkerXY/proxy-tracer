"""
路由追踪模块 - 执行traceroute命令并解析输出
"""
import subprocess
import platform
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class Hop:
    """存储每一跳的信息"""
    hop_number: int
    ip: Optional[str]  # None表示超时
    rtt: Optional[float]  # 往返时间(ms)


def detect_os() -> str:
    """检测操作系统类型"""
    system = platform.system()
    if system == "Windows":
        return "windows"
    elif system == "Linux":
        return "linux"
    elif system == "Darwin":
        return "macos"
    else:
        return "linux"  # 默认使用linux命令


def run_traceroute(target: str, max_hops: int = 30, timeout: int = 5) -> str:
    """
    执行traceroute命令并返回输出

    Args:
        target: 目标地址
        max_hops: 最大跳数
        timeout: 超时秒数

    Returns:
        traceroute命令的输出字符串
    """
    os_type = detect_os()

    if os_type == "windows":
        # Windows tracert: -h 最大跳数, -w 超时(毫秒)
        cmd = ["tracert", "-h", str(max_hops), "-w", str(timeout * 1000), target]
    else:
        # Linux/Mac traceroute: -m 最大跳数, -w 超时(秒)
        cmd = ["traceroute", "-m", str(max_hops), "-w", str(timeout), target]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='gbk',  # Windows中文环境使用GBK编码
            timeout=max_hops * (timeout + 2) + 60  # 总超时时间，增加缓冲
        )
        return result.stdout
    except subprocess.TimeoutExpired as e:
        # 超时但可能已有部分输出
        if e.output:
            return e.output.decode('gbk') if isinstance(e.output, bytes) else e.output
        return ""
    except FileNotFoundError:
        if os_type == "windows":
            return "ERROR: tracert命令未找到"
        else:
            return "ERROR: traceroute命令未找到"


def parse_traceroute_output(output: str) -> list[Hop]:
    """
    解析traceroute输出，提取每一跳的IP地址

    Args:
        output: traceroute命令的输出

    Returns:
        Hop对象列表
    """
    hops = []

    if output.startswith("ERROR:"):
        return hops

    lines = output.strip().split('\n')

    # Windows tracert输出格式示例:
    #   1    <1 ms    <1 ms    <1 ms  192.168.1.1
    #   2     1 ms     1 ms     1 ms  10.0.0.1
    #   3     *        *        *     请求超时。
    #   4    12 ms    11 ms    12 ms  202.96.128.86

    # Linux traceroute输出格式示例:
    #  1  192.168.1.1 (192.168.1.1)  0.123 ms  0.456 ms  0.789 ms
    #  2  10.0.0.1 (10.0.0.1)  1.234 ms  1.567 ms  1.890 ms
    #  3  * * *
    #  4  202.96.128.86 (202.96.128.86)  12.345 ms  12.678 ms  12.901 ms

    os_type = detect_os()

    for line in lines:
        line = line.strip()

        if os_type == "windows":
            hop = parse_windows_line(line)
        else:
            hop = parse_linux_line(line)

        if hop:
            hops.append(hop)

    return hops


def parse_windows_line(line: str) -> Optional[Hop]:
    """
    解析Windows tracert输出的一行

    示例行:
      1    <1 ms    <1 ms    <1 ms  192.168.1.1
      3     *        *        *     请求超时。
    """
    # 匹配跳数开头的行
    match = re.match(r'^\s*(\d+)', line)
    if not match:
        return None

    hop_number = int(match.group(1))

    # 提取IP地址
    ip_match = re.search(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', line)

    # 检查是否超时（只有*号没有IP）
    if ip_match is None:
        return Hop(hop_number=hop_number, ip=None, rtt=None)

    ip = ip_match.group(1)

    # 提取RTT时间（取第一个有效时间）
    rtt_match = re.search(r'(\d+)\s*ms', line)
    rtt = float(rtt_match.group(1)) if rtt_match else None

    return Hop(hop_number=hop_number, ip=ip, rtt=rtt)


def parse_linux_line(line: str) -> Optional[Hop]:
    """
    解析Linux/Mac traceroute输出的一行

    示例行:
      1  192.168.1.1 (192.168.1.1)  0.123 ms  0.456 ms  0.789 ms
      3  * * *
    """
    # 匹配跳数开头的行
    match = re.match(r'^\s*(\d+)', line)
    if not match:
        return None

    hop_number = int(match.group(1))

    # 检查是否超时（只有*号）
    if re.match(r'^\s*\d+\s+\*\s+\*\s+\*$', line):
        return Hop(hop_number=hop_number, ip=None, rtt=None)

    # 提取IP地址（可能在括号内或直接显示）
    ip_match = re.search(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', line)
    if ip_match:
        ip = ip_match.group(1)

        # 提取RTT时间（取第一个有效时间）
        rtt_match = re.search(r'(\d+\.?\d*)\s*ms', line)
        rtt = float(rtt_match.group(1)) if rtt_match else None

        return Hop(hop_number=hop_number, ip=ip, rtt=rtt)

    return None


def trace(target: str, max_hops: int = 30, timeout: int = 5) -> list[Hop]:
    """
    执行完整的路由追踪

    Args:
        target: 目标地址
        max_hops: 最大跳数
        timeout: 超时秒数

    Returns:
        Hop对象列表
    """
    output = run_traceroute(target, max_hops, timeout)
    return parse_traceroute_output(output)
