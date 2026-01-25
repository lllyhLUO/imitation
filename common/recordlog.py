import datetime
import logging
import os
import time
from logging.handlers import RotatingFileHandler

from conf import setting

log_path = setting.FILE_PATH["LOG"]
if not os.path.exists(log_path):
    os.mkdir(log_path)
logfile_name = log_path + f"\\test.{time.strftime('%Y%m%d')}.logs"

class RecordLog:
    """ 日志模块 """

    def __init__(self):
        self.handle_overdue_log()

    def handle_overdue_log(self):
        """ 处理过期日志文件 """
        # 获取系统的当前时间
        now_time = datetime.datetime.now()
        # 日期偏移30天，最多保留最近30天的日志文件，过期自动清理
        offset_date = datetime.timedelta(days=-30)
        # 获取前一天时间戳
        before_date = (now_time + offset_date).timestamp()
        # 找到目录下的文件
        files = os.listdir(log_path)
        for file in files:
            if os.path.splitext(file)[1]:
                file_path = log_path + "\\" + file
                # 获取文件创建时间，返回时间戳
                file_create_time = os.path.getctime(file_path)
                if file_create_time < before_date:
                    os.remove(file_path)

    def output_logging(self):
        """ 获取 logger 对象"""
        logger = logging.getLogger(__name__)
        # 防止重复打印日志
        if not logger.handlers:
            logger.setLevel(setting.LOG_LEVEL)
            log_format = logging.Formatter(
                '%(levelname)s - %(asctime)s - %(filename)s:%(lineno)d - [%(module)s:%(funcName)s] - %(message)s'
            )
            fh = RotatingFileHandler(filename=logfile_name, mode='a', maxBytes=5242880,
                                     backupCount=7,
                                     encoding='utf-8')
            fh.setLevel(setting.LOG_LEVEL)
            fh.setFormatter(log_format)
            logger.addHandler(fh)

            sh = logging.StreamHandler()
            sh.setLevel(setting.STREAM_LOG_LEVEL)
            sh.setFormatter(log_format)
            logger.addHandler(sh)
        return logger

api_log = RecordLog()
logs = api_log.output_logging()
