import traceback
from turtle import pd

import clickhouse_sqlalchemy
import pymongo
import pymysql
import redis
from clickhouse_sqlalchemy import make_session
from sqlalchemy import create_engine

from common.recordlog import logs
from conf.operationConfig import OperationConfig

conf = OperationConfig()

class ConnectMysql:
    def __init__(self):
        mysql_conf = {
            'host': conf.get_section_mysql('host'),
            'port': int(conf.get_section_mysql('port')),
            'user': conf.get_section_mysql('username'),
            'passwd': conf.get_section_mysql('password'),
            'database': conf.get_section_mysql('database')
        }

        try:
            """创建并建立与MySQL的连接对象，保存在实例属性self.conn
            :function_name pymysql.connect():是pymysql库提供的核心函数，用于发起数据库连接，调用成功返回一个数据库连接对象
            :param **mysql_conf: Python的关键字参数解包语法。**会把字典里面的键值对拆解成host='xxx',port=3306这种形式传给connect()函数，避免手动写一大堆参数"""
            self.conn = pymysql.connect(**mysql_conf, charset='utf-8')
            """基于已建立的数据库连接，创建一个游标对象（Cursor),并保存为实例属性self.cursor,后续用这个对象执行SQL语句
            :function_name self.conn.cursor: 调用连接对象的cursor()方法，创建游标对象，所有的SQL增删改查都需要通过游标对象来执行
            :param cursor=pymysql.cursors.DictCursor: 指定游标返回结果的格式
                                                     默认返回的是元组格式，DictCursor让游标返回字典格式"""
            self.cursor = self.conn.cursor(cursor=pymysql.cursors.DictCursor)
            logs.info("""成功连接到mysql---
            host:{host}
            port:{port}
            db:{database}
            """.format(**mysql_conf))
        except Exception as e:
            logs.error(f"except:{e}")

    def close(self):
        if self.conn and self.cursor:
            self.cursor.close()
            self.conn.close()
        return True

    def query_all(self, sql):
        """执行传入的SQL查询语句，获取所有查询结果，将结果从字典格式转换成纯值列表的格式，最后返回单条结果的列表"""
        try:
            # 调用之前创建的游标对象执行传入的SQL语句
            self.cursor.excute(sql)
            # 提交数据库事务，commit用于提交增/删/改操作事务，而查询不需要提交
            # self.conn.commit()
            # 获取SQL执行后返回的所有结果，因为之前游标指定了DictCursor，所以result是一个列表套字典
            result = self.cursor.fetchall()

            if not result:
                return []

            # 初始化空列表，用于存放转换后的值
            values = []

            for item in result:
                # 把每个字典的value转换为列表，添加到values中
                item_values = list(item.values())
                values.append(item_values)

            return values
        except Exception as e:
            logs.error(f"执行SQL查询失败:{e}")
        finally:
            self.close()

    def delete(self, sql):
        try:
            self.cursor.execute(sql)
            self.conn.commit()
            logs.info('删除成功')
        except Exception as e:
            logs.error(f"删除失败:{e}")
        finally:
            self.close()

class ConnectRedis:
    """Redis操作封装，主要负责连接Redis服务器并提供常用的Redis操作方法。
    核心功能：
            通过连接池方式连接Redis，提供键值对操作、哈希操作等常用方法，并处理异常情况"""

    def __init__(self,
                 ip=conf.get_section_redis("host"),
                 port=conf.get_section_redis("port"),
                 username=None,
                 password=None,
                 db=conf.get_section_redis("db")):
        self.host = ip
        self.port = port
        self.username = username
        self.password = password
        self.db = db
        # 使用连接池方式，decode_responses=True可自动转为字符串
        logs.info(f"连接Reds---host:{ip},port:{port},user:{username},password:{password},db:{db}")
        try:
            pool = redis.ConnectionPool(host=self.host, port=int(self.port), password=self.password)
            self.first_conn = redis.Redis(connection_pool=pool, decode_responses=True)
        except Exception:
            logs.error(str(traceback.format_exc()))

    def set_kv(self, key, value, ex=None):
        """
        Redis键值对设置的封装方法
        :param key:要设置的Redis键名（字符串类型）
        :param value:要设置的键对应的值
        :param ex:过期时间（单位：秒，可选参数，默认None表示永不过期）
        :return:Redis原生返回值（通常设置成功返回True，失败返回False或抛出异常）
        """
        try:
            return self.first_conn.set(name=key, value=value, ex=ex)
        except Exception:
            logs.error(str(traceback.format_exc()))
            return []

    def get_kv(self, name):
        try:
            return self.first_conn.get(name)
        except Exception:
            logs.error(str(traceback.format_exc()))
            return []

    # 哈希操作
    def hash_set(self, key, value, ex=None):
        """
        设置哈希表字段
        :param key:字段名
        :param value: 字段值
        :param ex: 过期时间
        :return:
        """
        try:
            return self.first_conn.set(name=key, value=value, ex=ex)
        except Exception:
            logs.error(str(traceback.format_exc()))
            return []

    # 参数验证，验证keys参数类型
    def hash_hget(self, names, keys):
        """在name对应的hash中获取根据key获取value"""
        try:
            data = self.first_conn.hget(names, keys).decode()
            return data
        except Exception:
            logs.error(str(traceback.format_exc()))

    def hash_hmget(self, name, keys, *args):
        """在name对应的hash中获取多个key的值"""
        if not isinstance(keys, list):
            raise ("keys应为列表")
        try:
            return self.first_conn.hmget(name, keys, *args)
        except Exception:
            logs.error(str(traceback.format_exc()))

class ConnectClickHouse:
    """
    ClickHouse数据库连接封装，主要负责连接ClickHouse数据库并准备会话。
    核心功能：
            从配置文件获取连接信息，构建连接字符串，创建数据库引擎和会话
    clickhouse有两个端口：8123和9000，分别用于接收http协议和tcp协议请求，管理后台登录用的8123（jdbc连接），
    而程序连接clickhouse（drive连接）则需要使用9000端口。如果在程序中使用8123端口连接就会报错"""
    def __init__(self):
        config = {
            'server_host': conf.get_section_clickhouse('host'),
            'port': conf.get_section_clickhouse('port'),
            'user': conf.get_section_clickhouse('username'),
            'password': conf.get_section_clickhouse('password'),
            'db': conf.get_section_clickhouse('db'),
            'send_receive_timeout': conf.get_section_clickhouse('timeout')
        }
        try:
            connection = 'clickhouse://{user}:{password}@{server_host}:{port}/{db}'.format(**config)
            engine = create_engine(connection, pool_size=100, pool_recycle=3600, pool_timeout=20)
            self.session = make_session(engine)
            logs.info("""成功连接到clickhouse---
            server_host:{server_host}
            port:{port}
            database:{db}
            timeout:{send_receive_timeout}
            """.strip().format(**config))
        except Exception:
            logs.error(str(traceback.format_exc()))

    def sql(self, sql):
        """
        :param sql: sql语句后面不要带分号;,有时带上会报错
        :return:
        """
        cursor = self.session.execute(sql)
        try:
            fields = cursor._metadata.keys
            df = pd.DataFrame([dict(zip(fields, item)) for item in cursor.fetchall()])
            return df
        except clickhouse_sqlalchemy.exceptions.DatabaseError:
            logs.error('SQL语法错误，请检查SQL语句')
        except Exception as e:
            logs.error(e)
        finally:
            cursor.close()
            self.session.close()
class ConnectMongo(object):
    def __init__(self):

        mg_conf = {
            'host': conf.get_section_mongodb('host'),
            'port': int(conf.get_section_mongodb('port')),
            'user': conf.get_section_mongodb('username'),
            'password': conf.get_section_mongodb('password'),
            'db': conf.get_section_mongodb('database')
        }

        try:
            client = pymongo.MongoClient(
                'mongodb://{user}:{password}@{host}:{port}/{db}'.format(**mg_conf)
            )
            self.db = client[mg_conf['db']]
            logs.info("连接到MongoDB,ip:{host},port:{port},database:{db}".format(**mg_conf))
        except Exception as e:
            logs.error(e)

    def use_collection(self, collection):
        try:
            collect_table = self.db[collection]
        except Exception as e:
            logs.error(e)
        else:
            return collect_table

    def query_one_data(self, query_param, collection):
        """
        查询单条数据
        :param query_param: 查询参数，dict类型，如：{'entId':'2192087652225949165'}
        :param collection: Mongo集合，数据存放路径，集合存储在database，集合类似mysql的表
        :return:
        """
        if not isinstance(query_param, dict):
            raise TypeError("查询参数必须为dict类型")
        try:
            result = self.use_collection(collection=collection).find_one(query_param)
            return result
        except Exception as e:
            logs.error(e)