# Proxy Tracer - 代理服务器路由追踪工具

追踪从本地到代理服务器的网络路径，显示每一跳的IP地址和归属地信息。

## 功能特点

- 支持追踪多个代理服务器的网络路径
- 显示每一跳的IP地址、归属地、运营商、延迟
- 自动识别私有IP地址（内网、本地网络）
- 彩色表格输出，便于阅读
- JSON格式保存完整结果

## 安装

```bash
pip install -r requirements.txt
```

依赖：
- Python 3.10+
- rich >= 13.0.0
- requests >= 2.28.0

## 使用方法

```bash
# 追踪单个代理服务器
python proxy_tracer.py 223.5.5.5

# 追踪多个代理服务器
python proxy_tracer.py 223.5.5.5 119.29.29.29 180.76.76.76

# 指定最大跳数
python proxy_tracer.py 223.5.5.5 --max-hops 20

# 指定每跳超时时间
python proxy_tracer.py 223.5.5.5 --timeout 10

# 指定输出文件
python proxy_tracer.py 223.5.5.5 -o my_result.json

# 禁用彩色输出
python proxy_tracer.py 223.5.5.5 --no-color
```

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| proxies | 代理服务器地址（IP或域名，支持多个） | 必填 |
| --max-hops | 最大跳数 | 30 |
| --timeout | 每跳超时秒数 | 5 |
| --output, -o | JSON输出文件路径 | tracer_result.json |
| --no-color | 禁用彩色输出 | False |

## 输出示例

**终端表格：**
```
代理服务器: 223.5.5.5

┌─────┬─────────────────┬────────────┬───────────┬──────────────────┬─────────┐
│ 跳数 │ IP地址          │ 国家/地区  │ 城市      │ 运营商           │ 延迟    │
├─────┼─────────────────┼────────────┼───────────┼──────────────────┼─────────┤
│ 1   │ *               │ 超时       │ -         │ -                │ -       │
│ 2   │ 10.1.254.209    │ 内网       │ -         │ -                │ 2.0     │
│ 3   │ 222.74.13.1     │ China      │ Hechi     │ Chinanet         │ 4.0     │
│ 4   │ 202.97.56.89    │ China      │ Beijing   │ Chinanet         │ 10.0    │
└─────┴─────────────────┴────────────┴───────────┴──────────────────┴─────────┘
```

**JSON格式：**
```json
{
  "proxy": "223.5.5.5",
  "total_hops": 10,
  "timestamp": "2026-04-30T15:30:55.416649",
  "hops": [
    {
      "hop": 1,
      "ip": null,
      "rtt_ms": null,
      "country": null
    },
    {
      "hop": 2,
      "ip": "10.1.254.209",
      "rtt_ms": 2.0,
      "country": "内网",
      "city": "-",
      "isp": "-"
    }
  ]
}
```

## IP归属地数据来源

使用 [ip-api.com](http://ip-api.com) 免费API查询IP归属地信息。

## 许可证

MIT License
