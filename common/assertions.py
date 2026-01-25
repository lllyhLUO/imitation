import operator

import allure
import jsonpath

from common.connection import ConnectMysql
from common.recordlog import logs


class Assertions:
    """接口断言模式，支持
    1) 响应文本字符串包含模式断言
    2) 响应结果相等断言
    4) 响应结果任意值断言
    5) 数据库断言"""

    def contains_assert(self, value, response, status_code):
        flag = 0
        for assert_key, assert_value in value.items():
            if assert_key == "status_code":
                if assert_value != status_code:
                    flag += 1
                    allure.attach(f"预期结果：[{assert_value}]\n实际结果：[{status_code}]", '响应代码断言结果：失败',
                                  attachment_type=allure.attachment_type.TEXT)
                    logs.error(f"contains断言失败：接口返回码[{status_code}]不等于[{assert_value}]")
            else:
                resp_list = jsonpath.jsonpath(response, f"$..{assert_key}")
                if isinstance(resp_list[0], str):
                    resp_list = ''.join(resp_list)
                if resp_list:
                    if isinstance(assert_value, str) and assert_value.upper() =='NONE':
                        assert_value = None
                    if assert_value in resp_list:
                        logs.info(f"字符串包含断言成功：预期结果[{assert_value}],实际结果[{resp_list}]")
                    else:
                        flag += 1
                        allure.attach(f"预期结果：[{assert_value}]\n实际结果：[{resp_list}]", '响应文本断言结果：失败',
                                      attachment_type=allure.attachment_type.TEXT)
                        logs.error(f"响应文本断言失败：预期结果为[{assert_value}],实际结果为[{resp_list}]")
        return flag

    # def equal_assert(self, expected_results, actual_results):
    #     """相等断言模式
    #     :param expected_results: 预期结果，yaml文件validation值
    #     :param actual_results: 接口实际响应结果
    #     :return: """
    #     flag = 0
    #     if isinstance(actual_results, dict) and isinstance(expected_results, dict):
    #         # 找出实际结果与预期结果共同的key
    #         common_keys = list(expected_results.keys() & actual_results.keys())[0]
    #         # 根据相同的key去实际结果中获取，并重新生成一个实际结果的字典
    #         # common_keys只是一个字符串（如："statu_code"),而new_actual_results是一个字典（如：{"code": 200}
    #         new_actual_results = {common_keys: actual_results[common_keys]}
    #         # operator.eq()是Python内置的相等比较器
    #         eq_assert = operator.eq(new_actual_results, expected_results)
    #         if eq_assert:
    #             logs.info(f"相等断言成功，接口实际结果：{new_actual_results},等于预期结果：" + str(expected_results))
    #             """附加到 Allure 报告的内容
    #             :param attachment_type=allure.attachment_type.TEXT: 附件的类型"""
    #             allure.attach(f"预期结果：{str(expected_results)}\n实际结果：{new_actual_results}", '相等断言结果:成功',
    #                           attachment_type=allure.attachment_type.TEXT)
    #         else:
    #             flag += 1
    #             logs.error(f"相等断言失败：接口实际结果{new_actual_results},不等于预期结果：" + str(expected_results))
    #             allure.attach(f"预期结果：{str(expected_results)}\n实际结果：{new_actual_results}", '相等断言结果：失败',
    #                           attachment_type=allure.attachment_type.TEXT)
    #     else:
    #         raise TypeError('相等断言---类型错误，预期结果和接口实际响应结果必须为字典类型！')
    #     return flag

    def compare_assert(self, expected_results, actual_results, compare_func, assert_type):
        """
        通用比较断言方法
        :param expected_results:预期结果，yaml文件validation值
        :param actual_results:接口实际响应结果
        :param compare_func:比较函数，如operator.eq或operator.ne
        :param assert_type:断言类型字符串，如“相等”或“不相等”
        :return:
        """
        flag = 0
        if isinstance(actual_results, dict) and isinstance(expected_results, dict):
            try:
                # 找出实际结果与预期结果共同的key
                common_keys = list(expected_results.keys() & actual_results.keys())[0]
                #根据相同的key去实际结果中获取，并重新生成一个实际结果的字典
                new_actual_results = {common_keys: actual_results[common_keys]}
                #执行比较操作
                compare_result = compare_func(new_actual_results, expected_results)
                if compare_result:
                    logs.info(f"{assert_type}断言成功：接口实际结果：{new_actual_results},{assert_type}于预期结果：{str(expected_results)}")
                    allure.attach(f"预期结果：{str(expected_results)}\n实际结果：{new_actual_results}", f'{assert_type}断言结果：成功',
                                  attachment_type=allure.attachment_type.TEXT)
                else:
                    flag += 1
                    logs.error(f"{assert_type}断言失败：接口实际结果{new_actual_results},不{assert_type}于预期结果：{str(expected_results)}")
                    allure.attach(f"预期结果：{str(expected_results)}\n实际结果：{new_actual_results}", f'{assert_type}断言结果：失败',
                                  attachment_type=allure.attachment_type.TEXT)
            except IndexError:
                flag += 1
                logs.error(f"{assert_type}断言失败：预期结果与实际结果没有共同的键")
                allure.attach(f"预期结果：{str(expected_results)}\n实际结果：{actual_results}", f'{assert_type}断言结果：失败',
                              attachment_type=allure.attachment_type.TEXT)
            except Exception as e:
                flag += 1
                logs.error(f"{assert_type}断言失败：{str(e)}")
                allure.attach(f"预期结果：{str(expected_results)}\n实际结果：{actual_results}\n错误信息：{str(e)}",
                              f'{assert_type}断言结果：失败',
                              attachment_type=allure.attachment_type.TEXT)
        else:
            raise TypeError(f'{assert_type}断言--类型错误，预期结果和接口实际响应结果必须为字典类型！')
        return flag

    def equal_assert(self, expected_results, actual_results, status_code):
        """
        相等断言模式
        :param expected_results:
        :param actual_results:
        :param status_code:
        :return:
        """
        return self.compare_assert(expected_results, actual_results, operator.eq, "相等")

    def not_equal_assert(self, expected_results, actual_results, status_code=None):
        return self.compare_assert(expected_results, actual_results,operator.ne, "不相等")



    def assert_response_any(self, actual_results, expected_results):
        flag = 0
        try:
            expected_key = list(expected_results.keys())[0]
            if expected_key in actual_results:
                actual_value = actual_results[expected_key]
                rv_assert = operator.eq(actual_value, list(expected_results.values())[0])
                if rv_assert:
                    logs.info("响应结果任意值断言成功")
                else:
                    flag += 1
                    logs.error("响应结果任意值断言失败")
        except Exception as e:
            logs.error(e)
            raise
        return flag

    def assert_response_time(self, request_time, expected_time):
        try:
            assert request_time < expected_time
            return True
        except Exception as e:
            logs.error(f"接口响应时间[{request_time}]大于预期时间[{expected_time}]")
            raise

    def assert_mysql_data(self, expected_results):
        """数据库断言
        :param expected_results: 预期结果，yaml文件的SQL语句
        :return: 返回flag标识，0表示正常，非0表示测试不通过"""

        flag = 0
        conn = ConnectMysql()
        db_value = conn.query_all(expected_results)
        if db_value is not None:
            logs.info("数据库断言成功")
        else:
            flag += 1
            logs.error("数据库断言失败，请检查数据库是否存在该数据！")
        return flag

    def assert_result(self, expected, response, status_code):
        """
        断言，通过断言all_flag标记，all_flag==0表示测试通过，否则为失败
        :param expected: 预期结果
        :param response: 实际响应结果
        :param status_code: 响应code码
        :return:
        """
        all_flag = 0
        try:
            logs.debug(f"yaml文件预期结果:{expected}")
            """yq 代表expected中的断言项
                           例如：- yq = {"contains": {"status": "success", "code": "200"}}
                                yq = {"eq": {"user_id": "12345"}}
                                yq = {"db": "SELECT extract_data = getattr(DebugTalk(), func_name)(*func_params.split(',') if func_params else "")* FROM users WHERE id = '12345'"}
                                key 代表断言方式，例如：contains、eq、ne、rv、db
                                value 代表断言值，例如：{"status": "success", "code": "200"}、{"user_id": "12345"}、"SELECT * FROM users WHERE id = '12345'"
                        """
            for yq in expected:
                for key, value in yq.items():
                    if key == "contains":
                        flag = self.contains_assert(value, response, status_code)
                        all_flag = all_flag + flag
                    elif key == 'eq':
                        flag = self.equal_assert(value, response, status_code)
                        all_flag = all_flag + flag
                    elif key == 'ne':
                        flag = self.not_equal_assert(value, response, status_code)
                        all_flag = all_flag + flag
                    elif key == 'rv':
                        flag = self.assert_response_any(actual_results=response, expected_results=value)
                        all_flag = all_flag + flag
                    elif key == 'db':
                        flag = self.assert_mysql_data(value)
                        all_flag = all_flag + flag
                    else:
                        logs.error("不支持此种断言方式")
        except Exception as exceptions:
            logs.error('接口断言异常，请检查yaml预期结果值是否正确填写！')
            raise exceptions

        if all_flag == 0:
            logs.info("测试成功")
            assert True
        else:
            logs.error("测试失败")
            assert False
