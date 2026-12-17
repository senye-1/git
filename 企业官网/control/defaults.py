"""控制页初始演示日志（按时间从旧到新）。"""

DEFAULT_CONTROL_LOGS = [
    {
        'log_type': 'info',
        'at': (9, 30),
        'text': '批次 B-07 将于 3 天后进入炼苗期，请提前检查水肥',
    },
    {
        'log_type': 'auto',
        'at': (10, 15),
        'text': '7 号苗床光照不足，补光系统自动开启',
    },
    {
        'log_type': 'auto',
        'at': (10, 42),
        'text': '3 号苗床温度偏高，系统已自动开启循环风机',
    },
]

DEFAULT_CONTROL_DEVICES = [
    {'device_key': 'light', 'name': '补光灯组', 'is_on': True},
    {'device_key': 'fan', 'name': '循环风机', 'is_on': True},
    {'device_key': 'humid', 'name': '加湿泵', 'is_on': False},
    {'device_key': 'fert', 'name': '水肥泵', 'is_on': False},
    {'device_key': 'shade', 'name': '遮阳帘', 'is_on': False},
]
