import logging
import os
import sys

DIR_BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(DIR_BASE)

LOG_LEVEL = logging.DEBUG # 文件
STREAM_LOG_LEVEL = logging.DEBUG  # 控制台

API_TIMEOUT = 60

# REPORT_TYPE = 'allure'
REPORT_TYPE = 'tm'
FILE_PATH = {
    'CONFIG': os.path.join(DIR_BASE, 'config.ini'),
    'LOG': os.path.join(DIR_BASE, 'logs'),
    'YAML': os.path.join(DIR_BASE),
    'TEMP': os.path.join(DIR_BASE, 'report/temp'),
    'TMR': os.path.join(DIR_BASE, 'report/tmreport'),
    'EXTRACT': os.path.join(DIR_BASE, 'extract.yaml'),
    'XML': os.path.join(DIR_BASE, 'data/sql'),
    'RESULTXML': os.path.join(DIR_BASE, 'report'),
    'EXCEL': os.path.join(DIR_BASE, 'data', '测试数据.xls')
}