import json
import re
from json import JSONDecodeError

import allure
import jsonpath
import pytest

from common.assertions import Assertions
from common.debugtalk import DebugTalk
from common.readyaml import ReadYamlData
from common.recordlog import logs
from common.sendrequest import SendRequest
from conf.operationConfig import OperationConfig


class RequestBase:

    def __init__(self):
        self.run = SendRequest()
        self.conf = OperationConfig()
        self.read = ReadYamlData()
        self.asserts = Assertions()

    # 解析和替换 YAML 测试数据中的动态占位符，替换为实际计算结果
    def replace_load(self, data):
        # yaml数据替换解析
        str_data = data
        if not isinstance(data, str):
            str_data = json.dumps(data, ensure_ascii=False)
        for i in range(str_data.count('${')):
            if '${' in str_data and '}' in str_data:
                start_index = str_data.index('$')
                end_index = str_data.index('}', start_index)
                ref_all_params = str_data[start_index:end_index + 1]
                # 取出yaml文件的函数名
                func_name = ref_all_params[2:ref_all_params.index("(")]
                # 取出函数里面的参数
                func_params = ref_all_params[ref_all_params.index("(") + 1:ref_all_params.index(")")]
                extract_data = getattr(DebugTalk(), func_name)(*func_params.split(',') if func_params else "")

                if extract_data and isinstance(extract_data, list):
                    extract_data = ','.join(e for e in extract_data)
                str_data = str_data.replace(ref_all_params, str(extract_data))


        if data and isinstance(data, dict):
            data = json.loads(str_data)
        else:
            data = str_data
        return data

    @classmethod
    def allure_attach_response(cls, response):
        if isinstance(response, dict):
            allure_response = json.dumps(response, ensure_ascii=False)
        else:
            allure_response = response
        return allure_response

    def extract_data(self, testcase_extract, response):
        try:
            # 确保response是字符串
            if not isinstance(response, str):
                response = str(response)

            pattern_lst = ['(.*?)','(.+?)', r'(\d)', r'(\d*)']
            for key, value in testcase_extract.items():
                if not isinstance(value, str):
                    value = str(value)
                # 处理正则表达式提取
                for pattern in pattern_lst:
                    if pattern in value:
                        # 在响应字符串中搜索匹配正则表达式的内容
                        ext_lst = re.search(value, response)
                        if ext_lst and ext_lst.group(1):
                            # 检查匹配的内容是否与数字相关，相关转换为整数类型
                            if pattern in [r'(\d+)', r'(\d*)']:
                                extract_data = {key: int(ext_lst.group(1))}
                            else:
                                extract_data = {key: ext_lst.group(1)}
                            self.read.write_yaml_data(extract_data)

                # 处理json提取参数
                if '$' in value:
                    try:
                        ext_json = jsonpath.jsonpath(json.loads(response), value)[0]
                        if ext_json:
                            extract_data = {key: ext_json}
                            logs.info('提取接口的返回值：', extract_data)
                        else:
                            extract_data = {key: '未提取到数据，请检查接口返回值是否为空！'}
                        self.read.write_yaml_data(extract_data)
                    except Exception as e:
                        logs.error(f'JSON提取失败：{e}')
                        extract_data = {key: 'JSON提取失败'}
                        self.read.write_yaml_data(extract_data)
        except Exception as e:
            logs.error(e)

    def extract_data_list(self, testcase_extract_list, response):
        try:
            for key, value in testcase_extract_list.items():
                if "(.*?)" in value or "(.*?)" in value:
                    ext_list = re.findall(value, response, re.S)
                    if ext_list:
                        extract_data = {key: ext_list}
                        logs.info(f'正则提取到的参数：{extract_data}')
                        self.read.write_yaml_data(extract_data)
                if "$" in value:
                    # 增加提取判断，有些返回结果为空提取不到，给一个默认值
                    ext_json = jsonpath.jsonpath(json.loads(response), value)
                    if ext_json:
                        extract_data = {key: ext_json}
                    else:
                        extract_data = {key: "未提取到数据，该接口返回结果可能为空"}
                    logs.info(f"json提取到参数：{extract_data}")
                    self.read.write_yaml_data(extract_data)

        except:
            logs.error('接口返回值提取异常，请检查yaml文件extract_list表达式是否正确！')

    def specification_yaml(self, base_info, test_case):
        """
        接口请求处理基本方法
        :param base_info:yaml文件里面的baseInfo
        :param test_case: yam文件里面的testCase
        :return:
        """
        try:
            params_type = ['data', 'json', 'params']
            url_host = self.conf.get_section_for_data('api_envi', 'host')
            api_name = base_info['api_name']
            allure.attach(api_name, f'接口名称：{api_name}', allure.attachment_type.TEXT)
            url = url_host + base_info['url']
            allure.attach(api_name, f'接口地址：{url}', allure.attachment_type.TEXT)
            method = base_info['method']
            allure.attach(api_name, f'请求方法：{method}', allure.attachment_type.TEXT)
            """
            使用replace_load()支持请求头中的动态内容"""
            header = self.replace_load(base_info['header'])
            allure.attach(api_name, f'请求头：{header}', allure.attachment_type.TEXT)

            # 处理cookie
            cookie = None
            if base_info.get('cookies') is not None:
                cookie = eval(self.replace_load(base_info['cookies']))
            case_name = test_case.pop('case_name')
            allure.attach(api_name, f"测试用例名称：{case_name}", allure.attachment_type.TEXT)

            # 处理断言
            val = self.replace_load(test_case.get('validation'))
            test_case['validation'] = val
            validation = eval(test_case.pop('validation'))

            # 处理参数提取
            extract = test_case.pop('extract', None)
            extract_list = test_case.pop('extract_list', None)
            # 处理接口的请求参数
            for key, value in test_case.items():
                if key in params_type:
                    test_case[key] = self.replace_load(value)

            # 处理文件上传接口
            file, files = test_case.pop('files', None), None
            if file is not None:
                for fk, fv in file.items():
                    allure.attach(json.dumps(file), '导入文件')
                    files = {fk: open(fv, mode='rb')}

            res = self.run.run_main(name=api_name,
                                    url=url,
                                    case_name=case_name,
                                    header=header,
                                    method=method,
                                    file=files,
                                    cookies=cookie,
                                    **test_case)
            status_code = res.status_code
            allure.attach(self.allure_attach_response(res.json()), '接口响应信息', allure.attachment_type.TEXT)
            
            # 尝试将响应转换为JSON
            try:
                res_json = json.loads(res.text)
                if extract is not None:
                    self.extract_data(extract, res.text)
                if extract_list is not None:
                    self.extract_data_list(extract_list, res.text)
                # 处理断言
                self.asserts.assert_result(validation, res_json, status_code)
            except JSONDecodeError as js:
                logs.error('系统异常或接口未请求!')
                raise js
            except Exception as e:
                logs.error(e)
                raise e
        except Exception as e:
            raise e


