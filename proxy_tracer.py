#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理服务器路由追踪工具

追踪从本地到代理服务器的网络路径，显示每一跳的IP地址和归属地信息。
"""
import argparse
import sys
import re
import io
from datetime import datetime

# 设置Windows控制台UTF-8编码
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from tracer import trace, Hop
from geoip import batch_query_geo_info, GeoInfo
from output import print_table, save_json, save_multi_json


def is_valid_ip_or_domain(target: str) -> bool:
    """
    验证是否为有效的IP地址或域名

    Args:
        target: 目标字符串

    Returns:
        True如果有效，False否则
    """
    # 检查是否为IP地址
    ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if re.match(ip_pattern, target):
        # 验证每个部分是否在0-255范围内
        parts = target.split('.')
        return all(0 <= int(part) <= 255 for part in parts)

    # 检查是否为域名（简单验证）
    domain_pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?)*$'
    if re.match(domain_pattern, target):
        return True

    # 检查是否为 IP:端口 格式
    if ':' in target:
        host, port = target.rsplit(':', 1)
        if port.isdigit() and 0 <= int(port) <= 65535:
            if re.match(ip_pattern, host):
                parts = host.split('.')
                return all(0 <= int(part) <= 255 for part in parts)
            if re.match(domain_pattern, host):
                return True

    return False


def extract_host(target: str) -> str:
    """
    从目标字符串中提取主机部分（去除端口）

    Args:
        target: 目标字符串（可能是IP、域名或IP:端口）

    Returns:
        主机部分
    """
    if ':' in target:
        return target.rsplit(':', 1)[0]
    return target


def process_proxy(
    proxy: str,
    max_hops: int,
    timeout: int,
    show_color: bool = True
) -> tuple[list[Hop], list[GeoInfo]]:
    """
    处理单个代理服务器的路由追踪

    Args:
        proxy: 代理服务器地址
        max_hops: 最大跳数
        timeout: 超时秒数
        show_color: 是否显示彩色

    Returns:
        (hops, geo_infos) 元组
    """
    host = extract_host(proxy)

    # 执行路由追踪
    print(f"正在追踪到 {proxy} 的路由...")
    hops = trace(host, max_hops, timeout)

    if not hops:
        print(f"错误: 无法追踪到 {proxy}")
        return [], []

    # 提取有效IP并查询归属地
    valid_ips = [hop.ip for hop in hops if hop.ip is not None]

    if valid_ips:
        print(f"正在查询 {len(valid_ips)} 个IP的归属地信息...")
        geo_infos = batch_query_geo_info(valid_ips)
    else:
        geo_infos = []

    # 为超时的跳创建占位的GeoInfo
    full_geo_infos = []
    geo_idx = 0
    for hop in hops:
        if hop.ip is None:
            full_geo_infos.append(GeoInfo(
                ip="*",
                country="超时",
                region="-",
                city="-",
                isp="-",
                org="-"
            ))
        else:
            if geo_idx < len(geo_infos):
                full_geo_infos.append(geo_infos[geo_idx])
                geo_idx += 1
            else:
                full_geo_infos.append(GeoInfo(
                    ip=hop.ip,
                    country="未知",
                    region="-",
                    city="-",
                    isp="-",
                    org="-"
                ))

    # 打印表格
    print_table(proxy, hops, full_geo_infos, show_color)

    return hops, full_geo_infos


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="代理服务器路由追踪工具 - 追踪到代理服务器的网络路径",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python proxy_tracer.py 1.2.3.4
  python proxy_tracer.py 1.2.3.4 5.6.7.8 --output result.json
  python proxy_tracer.py example.com --max-hops 20 --timeout 10
        """
    )

    parser.add_argument(
        "proxies",
        nargs="+",
        help="代理服务器地址（IP或域名，支持多个）"
    )
    parser.add_argument(
        "--max-hops",
        type=int,
        default=30,
        help="最大跳数（默认30）"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=5,
        help="每跳超时秒数（默认5）"
    )
    parser.add_argument(
        "--output",
        "-o",
        default="tracer_result.json",
        help="JSON输出文件路径（默认tracer_result.json）"
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="禁用彩色输出"
    )

    args = parser.parse_args()

    # 验证代理地址
    valid_proxies = []
    for proxy in args.proxies:
        if is_valid_ip_or_domain(proxy):
            valid_proxies.append(proxy)
        else:
            print(f"警告: '{proxy}' 不是有效的IP地址或域名，已跳过")

    if not valid_proxies:
        print("错误: 没有有效的代理服务器地址")
        sys.exit(1)

    # 处理每个代理
    all_results = []

    for i, proxy in enumerate(valid_proxies):
        if len(valid_proxies) > 1:
            print(f"\n{'='*50}")
            print(f"[{i+1}/{len(valid_proxies)}] 处理代理: {proxy}")
            print('='*50)

        hops, geo_infos = process_proxy(
            proxy,
            args.max_hops,
            args.timeout,
            not args.no_color
        )

        if hops:
            # 构建结果
            result = {
                "proxy": proxy,
                "total_hops": len(hops),
                "timestamp": datetime.now().isoformat(),
                "hops": []
            }
            for hop, geo in zip(hops, geo_infos):
                hop_data = {
                    "hop": hop.hop_number,
                    "ip": hop.ip,
                    "rtt_ms": hop.rtt,
                    "country": geo.country if hop.ip else None,
                    "region": geo.region if hop.ip else None,
                    "city": geo.city if hop.ip else None,
                    "isp": geo.isp if hop.ip else None
                }
                result["hops"].append(hop_data)
            all_results.append(result)

    # 保存JSON
    if all_results:
        if len(all_results) == 1:
            save_json(
                all_results[0]["proxy"],
                [Hop(h["hop"], h["ip"], h["rtt_ms"]) for h in all_results[0]["hops"]],
                [GeoInfo(
                    h["ip"] or "*",
                    h["country"] or "超时",
                    h["region"] or "-",
                    h["city"] or "-",
                    h["isp"] or "-",
                    "-"
                ) for h in all_results[0]["hops"]],
                args.output
            )
        else:
            save_multi_json(all_results, args.output)

        print(f"\n结果已保存到: {args.output}")


if __name__ == "__main__":
    main()
