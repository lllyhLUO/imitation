"""读取和解析 YAML 格式的测试用例文件，将其转换为 Python 数据结构，供测试用例使用
这个函数是测试用例和测试执行之间的桥梁
:params file: 测试用例文件路径
"""
import os
import traceback

import yaml

from common.recordlog import logs
from conf.operationConfig import OperationConfig
from conf.setting import FILE_PATH


def get_testcase_yaml(file):
    # 初始化一个空列表，用于存储解析后的测试用例数据
    testcase_list = []
    try:
        with open(file, 'r', encoding='utf-8') as f:
            # 使用安全模式加载 YAML 文件，返回 Python 数据结构
            data = yaml.safe_load(f)
            # 如果 YAML 文件中只有一个测试场景
            if len(data) <= 1:
                yam_data = data[0]
                # 获取基础方法，如 url，请求方法
                base_info = yam_data.get('base_info')
                # 遍历测试用例，以[base_info, ts]作为参数，添加进testcase_list
                for ts in yam_data.get('test_case'):
                    param = [base_info, ts]
                    testcase_list.append(param)
                return testcase_list
            # 如果 YAML 文件中有多个测试场景
            else:
                return data
    except UnicodeDecodeError:
        logs.error(f"[{file}]文件编码格式错误，--尝试使用utf-8编码解码YAML文件时发生了错误，请确保你的yaml文件是UTF-8格式！")
        return []
    except FileNotFoundError:
        logs.error(f"[{file}]文件未找到，请检查路径是否正确")
        return []
    except Exception as e:
        logs.error(f'获取[{file}]文件数据时出现未知错误：{str(e)}')
        return []

class ReadYamlData:
    """读取接口的YAML格式测试数据"""
    def __init__(self, yaml_file=None):
        if yaml_file is None:
            self.yaml_file = yaml_file
        self.conf = OperationConfig()
        self.yaml_data = None

    # @property将方法伪装为一个属性
    @property
    def get_yaml_data(self):
        """
        获取测试用例YAML数据
        :return: 返回list
        """
        try:
            with open(self.yaml_file, 'r', encoding='utf-8') as f:
                self.yaml_data = yaml.safe_load(f)
                return self.yaml_data
        except FileNotFoundError:
            logs.error(f"文件[{self.yaml_file}]打开错误")
            return []
        except Exception as e:
            logs.error(str(traceback.format_exc()))
            return []

    def write_yaml_data(self, value):
        """
        写入YAML文件数据，主要用于接口关联
        :param value: 写入数据必须用dict
        :return:
        """
        file = None
        # 创建的extract.yaml文件路径
        file_path = FILE_PATH['EXTRACT']
        """为了满足持续集成/持续部署流程，创建YAML文件所在的目录
        :param exist_ok: 参数能够在目录已经存在时，也不会报错"""
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        try:
            with open(file_path, 'a', encoding='utf-8') as file:
                # 数据类型检查
                if isinstance(value, dict):
                    write_data = yaml.dump(value, allow_unicode=True, sort_keys=False)
                    file.write(write_data)
                else:
                    logs.info(f"写入[{file}]的内容必须为dict格式")
        except Exception:
            logs.error(str(traceback.format_exc()))
        finally:
            if file:
                file.close()

    def clear_yaml_data(self):
        """清空extract.yaml文件数据"""
        # 截断文件（清空内容），默认截断到 0 字节，即清空文件；也可以添加参数
        file_path = FILE_PATH['EXTRACT']
        with open(file_path, 'w') as f:
            f.truncate()

    def get_extract_yaml(self, node_name, second_node_name=None):
        """用于读取接口提取的变量值
        :param node_name: <UNK>
        :param second_node_name: <UNK>
        :return: <UNK>"""
        if os.path.exists(FILE_PATH['EXTRACT']):
            pass
        else:
            logs.error("extract.yaml不存在")
            file = open(FILE_PATH['EXTRACT'], 'w')
            file.close()
            logs.info("extract.yaml创建成功!")
        try:
            with open(FILE_PATH['EXTRACT'], 'r', encoding='utf-8') as rf:
                extract_data = yaml.safe_load(rf)
                if second_node_name is None:
                    return extract_data[node_name]
                else:
                    return extract_data[node_name][second_node_name]
        except Exception as e:
            logs.error(rf"[extract.yaml]没有找到：{node_name},--{e}")
            return []

    # def get_testCase_yaml(self, case_info):
    #     """获取testCase_yaml文件的baseinfo数据
    #     :param case_info: yaml数据，dict类型
    #     """
    #     pass

    def get_method(self):
        yaml_data = self.get_yaml_data()
        method = yaml_data[0].get('method')
        return method

    def get_request_param(self):
        """获取yaml测试文件中的测试用例的请求参数
        :return: 去除公共用例/前置用例的测试用例（浅拷贝）"""
        data_list =[]
        yaml_data = self.get_yaml_data()
        # 删除公共配置/前置用例（比如登录、环境配置），不需要作为业务请求的测试参数
        del yaml_data[0]
        for data in yaml_data:
            data_list.append(data)
        return data_list
