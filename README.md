
# GPU集群网络监控系统

为64台服务器+8台Leaf+2台Spine的GPU集群设计的网络监控系统。

## 硬件配置

### 服务器 (64台)
- OS: Ubuntu 20.04
- GPU: 8×NVIDIA A100 per server
- 网卡: 4×NVIDIA CX6 (2×100Gbps) per server

### 网络设备
- Leaf交换机: 8台 (新华三，博通TH5芯片)
- Spine交换机: 2台 (新华三，博通TH5芯片)

## 快速开始

### 1. 部署监控平台

```bash
cd deploy
docker-compose up -d
```

### 2. 配置目标

编辑 `prometheus/prometheus.yml` 添加服务器和交换机目标。

### 3. 在服务器上部署 mlxlink_exporter

```bash
cd exporters/mlxlink_exporter
pip install -r requirements.txt
python mlxlink_exporter.py --instance &lt;hostname&gt;
```

### 4. 访问界面

- Grafana: http://&lt;host&gt;:3000 (admin/admin123)
- Prometheus: http://&lt;host&gt;:9090
- Alertmanager: http://&lt;host&gt;:9093

## 监控指标

### 网卡层面
- 端口状态 (up/down)、协商速率
- 发送/接收字节数、包数、错误数
- 队列长度、丢包率
- RDMA统计

### 光模块层面
- 温度、电压
- 发送/接收光功率
- 激光器偏置电流
- BER (误码率)

### 交换机层面
- 接口流量、带宽利用率
- 缓冲区使用率、拥塞标记 (ECN)
- CPU/内存使用率

## 架构

```
可视化层: Grafana + Alertmanager
    ↓
数据层: Prometheus + VictoriaMetrics + Loki
    ↓
采集层: mlxlink_exporter + SNMP Exporter + Node Exporter
```

## 目录结构

```
gpu-network-monitor/
├── deploy/
│   ├── docker-compose.yml
│   ├── prometheus/
│   ├── grafana/
│   ├── alertmanager/
│   └── snmp-exporter/
├── exporters/
│   └── mlxlink_exporter/
└── docs/
```
