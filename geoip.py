"""
IP归属地查询模块 - 使用ip-api.com查询IP地理位置
"""
import time
import ipaddress
from dataclasses import dataclass
from typing import Optional
import requests


@dataclass
class GeoInfo:
    """存储IP归属地信息"""
    ip: str
    country: str
    region: str
    city: str
    isp: str
    org: str


def is_private_ip(ip: str) -> bool:
    """
    判断是否为私有IP地址

    Args:
        ip: IP地址字符串

    Returns:
        True如果是私有IP，False否则
    """
    try:
        addr = ipaddress.ip_address(ip)
        return addr.is_private or addr.is_loopback or addr.is_link_local
    except ValueError:
        return False


def is_loopback(ip: str) -> bool:
    """
    判断是否为本地回环地址

    Args:
        ip: IP地址字符串

    Returns:
        True如果是回环地址，False否则
    """
    try:
        addr = ipaddress.ip_address(ip)
        return addr.is_loopback
    except ValueError:
        return False


def get_private_ip_type(ip: str) -> str:
    """
    获取私有IP的类型描述

    Args:
        ip: IP地址字符串

    Returns:
        类型描述字符串
    """
    try:
        addr = ipaddress.ip_address(ip)

        if addr.is_loopback:
            return "本地回环"
        elif str(addr).startswith("192.168."):
            return "本地网络"
        elif str(addr).startswith("10."):
            return "内网"
        elif str(addr).startswith("172."):
            # 172.16.0.0 - 172.31.255.255
            second_octet = int(str(addr).split('.')[1])
            if 16 <= second_octet <= 31:
                return "内网"
        elif str(addr).startswith("100."):
            # CGNAT范围 100.64.0.0 - 100.127.255.255
            second_octet = int(str(addr).split('.')[1])
            if 64 <= second_octet <= 127:
                return "运营商NAT"

        return "私有网络"
    except ValueError:
        return "私有网络"


def query_geo_info(ip: str, timeout: int = 5) -> GeoInfo:
    """
    查询单个IP的归属地信息

    Args:
        ip: IP地址字符串
        timeout: 请求超时秒数

    Returns:
        GeoInfo对象
    """
    # 处理私有IP
    if is_private_ip(ip):
        ip_type = get_private_ip_type(ip)
        return GeoInfo(
            ip=ip,
            country=ip_type,
            region="-",
            city="-",
            isp="-",
            org="-"
        )

    # 调用ip-api.com API
    url = f"http://ip-api.com/json/{ip}?fields=status,country,regionName,city,isp,org"

    try:
        response = requests.get(url, timeout=timeout)
        data = response.json()

        if data.get("status") == "success":
            return GeoInfo(
                ip=ip,
                country=data.get("country", "未知"),
                region=data.get("regionName", "-"),
                city=data.get("city", "-"),
                isp=data.get("isp", "-"),
                org=data.get("org", "-")
            )
        else:
            return GeoInfo(
                ip=ip,
                country="查询失败",
                region="-",
                city="-",
                isp="-",
                org="-"
            )
    except requests.RequestException:
        return GeoInfo(
            ip=ip,
            country="查询失败",
            region="-",
            city="-",
            isp="-",
            org="-"
        )


def batch_query_geo_info(ips: list[str], timeout: int = 5, delay: float = 0.5) -> list[GeoInfo]:
    """
    批量查询IP归属地信息

    Args:
        ips: IP地址列表
        timeout: 请求超时秒数
        delay: 请求间隔秒数（避免频率限制）

    Returns:
        GeoInfo对象列表
    """
    results = []

    # 分离私有IP和公网IP
    private_ips = []
    public_ips = []

    for ip in ips:
        if is_private_ip(ip):
            private_ips.append(ip)
        else:
            public_ips.append(ip)

    # 处理私有IP（直接返回）
    for ip in private_ips:
        ip_type = get_private_ip_type(ip)
        results.append(GeoInfo(
            ip=ip,
            country=ip_type,
            region="-",
            city="-",
            isp="-",
            org="-"
        ))

    # 批量查询公网IP（ip-api.com支持批量查询，最多100个）
    if public_ips:
        # 分批处理，每批最多100个
        batch_size = 100
        for i in range(0, len(public_ips), batch_size):
            batch = public_ips[i:i + batch_size]

            url = "http://ip-api.com/batch"
            fields = "status,country,regionName,city,isp,org"

            try:
                # 构建请求体
                payload = [{"query": ip, "fields": fields} for ip in batch]
                response = requests.post(url, json=payload, timeout=timeout)
                data_list = response.json()

                for ip, data in zip(batch, data_list):
                    if data.get("status") == "success":
                        results.append(GeoInfo(
                            ip=ip,
                            country=data.get("country", "未知"),
                            region=data.get("regionName", "-"),
                            city=data.get("city", "-"),
                            isp=data.get("isp", "-"),
                            org=data.get("org", "-")
                        ))
                    else:
                        results.append(GeoInfo(
                            ip=ip,
                            country="查询失败",
                            region="-",
                            city="-",
                            isp="-",
                            org="-"
                        ))
            except requests.RequestException:
                for ip in batch:
                    results.append(GeoInfo(
                        ip=ip,
                        country="查询失败",
                        region="-",
                        city="-",
                        isp="-",
                        org="-"
                    ))

            # 添加延迟避免频率限制
            if i + batch_size < len(public_ips):
                time.sleep(delay)

    # 按原始顺序排列结果
    ip_to_geo = {geo.ip: geo for geo in results}
    ordered_results = [ip_to_geo.get(ip) for ip in ips if ip_to_geo.get(ip)]

    return ordered_results
