
#!/usr/bin/env python3
"""
NVIDIA Mellanox CX6网卡监控 Exporter
通过 mlxlink 工具采集光模块和端口状态
"""
import subprocess
import re
import time
from prometheus_client import start_http_server, Gauge, Enum
import argparse

# 定义Prometheus指标
PORT_STATUS = Enum('mlxlink_port_status', 'Port operational status',
                    states=['up', 'down', 'unknown'],
                    labelnames=['instance', 'port'])

RX_POWER = Gauge('mlxlink_rx_power', 'Received optical power (dBm)',
                   labelnames=['instance', 'port'])

TX_POWER = Gauge('mlxlink_tx_power', 'Transmitted optical power (dBm)',
                   labelnames=['instance', 'port'])

TEMPERATURE = Gauge('mlxlink_temperature', 'Module temperature (Celsius)',
                     labelnames=['instance', 'port'])

VOLTAGE = Gauge('mlxlink_voltage', 'Module voltage (Volts)',
               labelnames=['instance', 'port'])

LASER_BIAS = Gauge('mlxlink_laser_bias', 'Laser bias current (mA)',
                   labelnames=['instance', 'port'])

RX_POWER_LOW = Gauge('mlxlink_rx_power_alarm_low', 'RX power low alarm',
                     labelnames=['instance', 'port'])

RX_POWER_HIGH = Gauge('mlxlink_rx_power_alarm_high', 'RX power high alarm',
                      labelnames=['instance', 'port'])

TX_POWER_LOW = Gauge('mlxlink_tx_power_alarm_low', 'TX power low alarm',
                     labelnames=['instance', 'port'])

TX_POWER_HIGH = Gauge('mlxlink_tx_power_alarm_high', 'TX power high alarm',
                      labelnames=['instance', 'port'])

LINK_SPEED = Gauge('mlxlink_speed', 'Link speed (Mbps)',
                   labelnames=['instance', 'port'])

FEC_MODE = Enum('mlxlink_fec_mode', 'FEC mode',
                states=['none', 'rs', 'fc', 'other'],
                labelnames=['instance', 'port'])


def get_mlx_devices():
    """获取所有Mellanox设备列表"""
    try:
        result = subprocess.check_output(['ibdev2netdev', '-v'],
                                        stderr=subprocess.STDOUT,
                                        universal_newlines=True)
        devices = []
        for line in result.split('\n'):
            if line.strip():
                parts = line.split()
                if len(parts) &gt;= 5:
                    devices.append({
                        'ibdev': parts[0],
                        'port': parts[2],
                        'netdev': parts[4]
                    })
        return devices
    except Exception as e:
        print(f"Error getting mlx devices: {e}")
        return []


def run_mlxlink(port):
    """运行mlxlink命令获取端口信息"""
    try:
        cmd = ['mlxlink', '-d', port]
        result = subprocess.check_output(cmd, stderr=subprocess.STDOUT,
                                        universal_newlines=True)
        return result
    except Exception as e:
        print(f"Error running mlxlink: {e}")
        return None


def parse_mlxlink_output(output, instance, port):
    """解析mlxlink输出"""
    if not output:
        return

    # 端口状态
    status_match = re.search(r'Port status\s*:\s*(\w+)', output)
    if status_match:
        status = status_match.group(1).lower()
        if status in ['up', 'down']:
            PORT_STATUS.labels(instance=instance, port=port).state(status)
        else:
            PORT_STATUS.labels(instance=instance, port=port).state('unknown')

    # 链路速度
    speed_match = re.search(r'Link speed\s*:\s*(\d+)\s*Mbps', output)
    if speed_match:
        LINK_SPEED.labels(instance=instance, port=port).set(int(speed_match.group(1)))

    # FEC模式
    fec_match = re.search(r'FEC\s*:\s*(\w+)', output)
    if fec_match:
        fec = fec_match.group(1).lower()
        if fec in ['none', 'rs', 'fc']:
            FEC_MODE.labels(instance=instance, port=port).state(fec)
        else:
            FEC_MODE.labels(instance=instance, port=port).state('other')

    # 光模块信息
    rx_power_match = re.search(r'Receiver power\s*:\s*([-.\d]+)\s*dBm', output)
    if rx_power_match:
        RX_POWER.labels(instance=instance, port=port).set(float(rx_power_match.group(1)))

    tx_power_match = re.search(r'Transmitter power\s*:\s*([-.\d]+)\s*dBm', output)
    if tx_power_match:
        TX_POWER.labels(instance=instance, port=port).set(float(tx_power_match.group(1)))

    temp_match = re.search(r'Temperature\s*:\s*([-.\d]+)\s*C', output)
    if temp_match:
        TEMPERATURE.labels(instance=instance, port=port).set(float(temp_match.group(1)))

    voltage_match = re.search(r'Voltage\s*:\s*([-.\d]+)\s*V', output)
    if voltage_match:
        VOLTAGE.labels(instance=instance, port=port).set(float(voltage_match.group(1)))

    laser_bias_match = re.search(r'Laser bias current\s*:\s*([-.\d]+)\s*mA', output)
    if laser_bias_match:
        LASER_BIAS.labels(instance=instance, port=port).set(float(laser_bias_match.group(1)))


def collect_metrics(instance):
    """采集所有指标"""
    devices = get_mlx_devices()
    if not devices:
        print("No Mellanox devices found")
        return

    for dev in devices:
        port = dev['ibdev']
        output = run_mlxlink(port)
        if output:
            parse_mlxlink_output(output, instance, port)


def main():
    parser = argparse.ArgumentParser(description='NVIDIA Mellanox CX6 Exporter')
    parser.add_argument('--port', type=int, default=9834,
                       help='Port to listen on')
    parser.add_argument('--instance', type=str, default='localhost',
                       help='Instance name')
    parser.add_argument('--interval', type=int, default=10,
                       help='Scrape interval in seconds')
    args = parser.parse_args()

    print(f"Starting mlxlink exporter on port {args.port}")
    start_http_server(args.port)

    while True:
        collect_metrics(args.instance)
        time.sleep(args.interval)


if __name__ == '__main__':
    main()
