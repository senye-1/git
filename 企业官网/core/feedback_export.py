"""把 yi-jian 表导出为 WPS 可直接打开的 CSV 文件。

SQLite 数据库文件 WPS 无法直接打开，因此每次反馈新增、修改、删除后，
都会自动刷新项目根目录下的「意见反馈.csv」（UTF-8 BOM 编码，WPS 可直接打开）。
"""

import csv
import logging
import os
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

# 项目根目录下的单一导出文件
EXPORT_PATH = Path(settings.BASE_DIR) / '意见反馈.csv'
HEADERS = ['称呼', '联系方式', '反馈类型', '满意度', '反馈说明']


def export_feedback_csv() -> bool:
    """全量重新导出反馈表，返回是否成功。"""
    # 延迟导入，避免 AppConfig.ready() 阶段的循环导入
    from .models import Feedback

    rows = Feedback.objects.order_by('id').values_list(
        'name', 'contact', 'feedback_type', 'satisfaction', 'content',
    )
    tmp_path = EXPORT_PATH.with_name(EXPORT_PATH.name + '.tmp')

    try:
        with open(tmp_path, 'w', encoding='utf-8-sig', newline='') as fp:
            writer = csv.writer(fp)
            writer.writerow(HEADERS)
            for row in rows:
                writer.writerow(row)
        os.replace(tmp_path, EXPORT_PATH)
        return True
    except OSError as exc:
        # WPS 正在打开文件时会锁定它；此时不让反馈保存失败，只记录告警
        logger.warning('导出 意见反馈.csv 失败（文件可能正被 WPS 占用）：%s', exc)
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        return False
