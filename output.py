"""
输出模块 - 表格和JSON输出
"""
import json
from datetime import datetime
from typing import Optional
from rich.console import Console
from rich.table import Table

from tracer import Hop
from geoip import GeoInfo


def print_table(proxy: str, hops: list[Hop], geo_infos: list[GeoInfo], show_color: bool = True):
    """
    打印彩色表格到终端

    Args:
        proxy: 代理服务器地址
        hops: Hop对象列表
        geo_infos: GeoInfo对象列表
        show_color: 是否显示彩色
    """
    console = Console(no_color=not show_color)

    # 打印标题
    console.print(f"\n[bold cyan]代理服务器: {proxy}[/bold cyan]\n")

    # 创建表格
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("跳数", style="dim", width=6)
    table.add_column("IP地址", width=18)
    table.add_column("国家/地区", width=14)
    table.add_column("城市", width=12)
    table.add_column("运营商", width=20)
    table.add_column("延迟(ms)", width=10)

    # 添加数据行
    for hop, geo in zip(hops, geo_infos):
        hop_str = str(hop.hop_number)

        if hop.ip is None:
            # 超时的情况
            ip_str = "*"
            country_str = "超时"
            region_str = "-"
            city_str = "-"
            isp_str = "-"
            rtt_str = "-"
            row_style = "dim"
        else:
            ip_str = hop.ip
            country_str = geo.country
            city_str = geo.city if geo.city != "-" else "-"
            isp_str = geo.isp if len(geo.isp) <= 20 else geo.isp[:17] + "..."
            rtt_str = f"{hop.rtt:.1f}" if hop.rtt else "-"

            # 根据IP类型设置样式
            if geo.country in ["本地网络", "内网", "本地回环", "私有网络", "运营商NAT"]:
                row_style = "yellow"
            elif geo.country == "查询失败":
                row_style = "red"
            elif geo.country == "中国":
                row_style = "green"
            else:
                row_style = "white"

        table.add_row(
            hop_str,
            ip_str,
            country_str,
            city_str,
            isp_str,
            rtt_str,
            style=row_style
        )

    console.print(table)
    console.print(f"[dim]总跳数: {len(hops)}[/dim]\n")


def save_json(
    proxy: str,
    hops: list[Hop],
    geo_infos: list[GeoInfo],
    filepath: str,
    append: bool = False
):
    """
    保存结果到JSON文件

    Args:
        proxy: 代理服务器地址
        hops: Hop对象列表
        geo_infos: GeoInfo对象列表
        filepath: 输出文件路径
        append: 是否追加到现有文件
    """
    # 构建结果数据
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

    # 写入文件
    if append:
        # 追加模式：读取现有数据并添加新结果
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                existing = json.load(f)
            if isinstance(existing, list):
                existing.append(result)
            else:
                existing = [existing, result]
            data = existing
        except (FileNotFoundError, json.JSONDecodeError):
            data = [result]
    else:
        data = result

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_multi_json(results: list[dict], filepath: str):
    """
    保存多个代理的结果到JSON文件

    Args:
        results: 结果列表
        filepath: 输出文件路径
    """
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
