import os
import datetime
import json
import random
import string
import time
from functools import wraps
from hashlib import sha1

import flask
from flask import make_response, jsonify, request

from flask_jwt_extended import JWTManager, create_access_token, set_access_cookies

from common.recordlog import logs
from conf.setting import DIR_BASE

# __name__表示当前的python文件名，把该文件当做一个服务
api = flask.Flask(__name__)

api.config.from_object(__name__)
# 定义Flask app时，指定JSON_AS_ASCII的参数设置为False，阻止jsonify将json内容转为ASCII进行返回
api.config['JSON_AS_ASCII'] = False

global_params = {}

api.config["JWT_SECRET_KEY"] = "super-secret"
jwt = JWTManager(api)

mer_is = []
mock_server_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
data_dir = os.path.join(mock_server_dir, 'data', 'mockdata')
os.makedirs(data_dir, exist_ok=True)

def read_data(file_path):
    with open(file_path, 'r', encoding='GBK') as f:
        data = f.read()
        return data

def read_json_data(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        result = ''.join([line.strip() for line in f])
        mer = result.split(',')
        return mer

def write_data(file_path, data):
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(data)

def now_date():
    now_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    return now_time

def timestamp_thirteen():
    """获取当前时间戳，13位"""
    t = int(time.time()) * 1000

def start_time():
    # 获取当前时间的后一天标准时间
    now_time = datetime.datetime.now()
    one_day_delta = datetime.timedelta(days=1)
    day_before_time = (now_time + one_day_delta).strftime('%Y-%m-%d %H:%M:%S')
    return day_before_time

def end_time():
    # 获取当前时间的后三天标准时间
    now_time = datetime.datetime.now()
    three_day_delta = datetime.timedelta(days=3)
    day_before_time = (now_time + three_day_delta).strftime('%Y-%m-%d %H:%M:%S')
    return day_before_time

@api.route('/index', methods=['get'])
def index():
    res = {'msg': '成功访问首页', 'msg_code': 200 }
    return json.dumps(res, ensure_ascii=False)

def sha1_encryption(params):
    # 参数sha1加密
    enc_data = sha1()
    # 获取待输出数据
    enc_data.update(params.encode(encoding='utf-8'))
    return enc_data.hexdigest()

# 设置post表单json提交请求头装饰器
def set_headers(func):
    @wraps(func)
    def decorated_function(*args, **kwargs):
        response = make_response(func(*args, **kwargs))
        response.headers['Content-Type'] = 'application/json;charset=utf-8'
        response.headers['token'] = global_params['token']
        return response
    return decorated_function

@api.route('/login', methods=['get'])
def set_cookie():
    # 1.创建一个空的响应对象
    resp = make_response("")
    # 2.生成一个20位的随机字符串，每个字符从string.hexdigits(即0-9，a-f，A-F）中随机选择
    randoms = ''.join([random.choice(string.hexdigits) for i in range(20)])
    # 3.将这个随机字符用sha1_encryption函数加密，得到cookie_value
    cookie_value = sha1_encryption(randoms)
    # 4.使用resp.set_cookie设置Cookie，键为'Cookie',值为cookie_value,过期时间为24小时
    resp.set_cookie('Cookie', cookie_value, max_age=60 * 60 * 24)
    return resp

orgIds = ['4140913758110176843', '6140913758128971280']

@set_headers
@api.route('/dar/user/login', methods=['post'])
def user_login():
    user_info = {
        'user_name': 'test01',
        'password': 'admin'
    }
    user_name = flask.request.form.get('user_name')
    password = flask.request.form.get('password')
    token = ''.join([random.choice(string.hexdigits) for i in range(29)])
    global_params['token'] = token
    # 设置cookie在请求头
    acc_token = create_access_token(identity='example_user')
    if all([user_name, password]):
        if all([user_name == user_info['user_name'], password == user_info['password']]):
            response = jsonify({'msg': '登录成功', 'msg_code': 200 , 'error_code': None,
                                'token': token, 'orgId': random.choice(orgIds)})
            set_access_cookies(response, acc_token)
            return response
        else:
            response = jsonify({'msg': '登录失败，用户名或密码错误', 'msg_code': 9001,
                                'token': None})
            return response
    else:
        _ = {'msg': '参数错误', 'msg_code': -1}
        return jsonify(_)

@api.route('/dar/user/addUser', methods=['post'])
def add_user():
    get_token = {'token': global_params['token']}
    user_name = flask.request.form.get('user_name')
    password = flask.request.form.get('password')
    role_id = flask.request.form.get('role_id')
    dates = flask.request.form.get('dates')
    phone = flask.request.form.get('phone')
    token = flask.request.form.get('token')
    if all([user_name, password, role_id, dates, phone]) and token == get_token['token']:
        # 写入数据前创建目录（mock文件目录在全局变量）

        with open(os.path.join(data_dir, 'userManage.json'), 'a', encoding='utf-8') as f:
            add_user_info = {
                'id': ''.join([random.choice(string.digits) for i in range(11)]),
                'user_name': user_name,
                'password': password,
                'role_id': role_id,
                'dates': dates,
                'phone': phone
            }
            json.dump(add_user_info, f, ensure_ascii=False)
            f.write(',')
            f.write('\n')
        return jsonify({'msg': '新增成功', 'msg_code': 200, 'error_code': None})
    else:
        return jsonify({'msg': '新增失败', 'msg_code': 9001})

@api.route('/dar/user/deleteUser', methods=['post'])
def delete_user():
    # 预设用户ID列表
    user_id_lst = ['37278279616', '123839387391912']
    # 获取请求参数
    user_id = flask.request.form.get('user_id')
    logs.info(f"删除用户请求，user_id:{user_id}")
    # 1.参数验证
    if not user_id:
        logs.error("参数错误，缺少user_id!")
        return jsonify({'msg': '删除失败', 'msg_code': 9000})
    # 2.判断用户ID是否存在
    if user_id in user_id_lst:
        # 3.实际删除用户数据
        user_id_lst.remove(user_id)
        # 4.日志记录
        logs.info(f"用户：user_id {user_id}删除成功")

        return jsonify({'msg': '删除成功', 'msg_code': 200, 'error_code': None})
    else:
        logs.error("用户id不存在!")
        return jsonify({'msg': '删除失败', 'msg_code': 9001})

# 并没有实现修改逻辑，只是对比request的请求获得的和我写死的数据是否相同，要实现更新功能还有很多代码要写
@api.route('/dar/user/updateUser', methods=['post'])
def update_user():
    update_user_info = {
        'user_name': 'test_add_user',
        'password': 'test532456',
        'role_id': '89588181111112343',
        'dates': '2026-2-3',
        'phone': '13467583473'
    }
    user_name = flask.request.form.get('user_name')
    password = flask.request.form.get('password')
    role_id = flask.request.form.get('role_id')
    dates = flask.request.form.get('dates')
    phone = flask.request.form.get('phone')
    if not all([user_name, password, role_id, dates, phone]):
        logs.error("参数不完整")
        return jsonify({'msg': '更新失败', 'msg_code': 9001})
    if user_name == update_user_info['user_name'] and password == update_user_info['password'] \
            and role_id == update_user_info['role_id'] and dates == update_user_info['dates'] \
            and phone == update_user_info['phone']:
        return jsonify({'msg': '更新成功', 'msg_code': 200, 'error_code': None})
    else:
        return jsonify({'msg': '更新失败', 'msg_code': 9001})

@api.route('/dar/user/queryUser', methods=['post'])
def query_user():
    query_id_lst = ['37278279616', '123839387391912']

    user_id = flask.request.form.get('user_id')

    if user_id in query_id_lst:
        return jsonify({'msg': '查询成功', 'msg_code': 200, 'error_code': None})
    else:
        logs.error(f"用户id:{user_id}不存在")
        return jsonify({'msg': '查询失败', 'msg_code': 9001})

@api.route('/dar/user/addRole', methods=['post'])
def add_role():
    role_name = flask.request.json.get('role_name')
    organization_id = flask.request.json.get('organization_id')
    if all([role_name, organization_id]):
        if role_name == 'test' and organization_id == 123:
            result = {'msg': '添加角色成功', 'msg_code': 200}
        else:
            result = {'msg': '添加角色失败', 'msg_code': -1}
    else:
        result = {'msg': '参数错误', 'msg_code': 1001}
    return jsonify(result)

ids_lst = []

for j in range(5):
    phone = ''.join([random.choice(string.digits) for i in range(11)])
    ids_lst.append(phone)

good_id_list = ['18382788819', '33809635011', '56996760797', '82193785267', '74190550836']
cart_id_list = ['18382788819', '33809635011', '56996760797', '82193785267', '74190550836']
user_id = ''.join([random.choice(string.digits) for i in range(19)])

product_info = {
    'goodList': [
        {
        'goods_id': '18382788819',
        'goods_name': '【2件套】套装秋冬新款仿獭兔毛钉珠皮草毛毛短外套加厚大衣女装',
        'goods_image': 'https://omsproductionimg.yangkeduo.com/images/2017-12-12/bcf848aa71c6389607ae7a84b70f1543.jpeg',
        'unit_price': '￥99.00',
        'original_price': '',
        'goods_count': '223'
    },
        {
            'goods_id': '33809635011',
            'goods_name': '好奇小森林心钻装纸尿裤M22拉拉裤L18/XL14超薄透气裤型尿不湿 1件装',
            'goods_image': 'https://omsproductionimg.yangkeduo.com/images/2017-12-12/176019babfdecffa1d9f98f40b7e99b4.jpeg',
            'unit_price': '￥108.00',
            'original_price': '',
            'goods_count': '521'
        },
        {
            'goods_id': '56996760797',
            'goods_name': '冻干鸡小胸整块增肥营养发腮狗狗零食新手养猫零食幼猫零食100g',
            'goods_image': 'https://omsproductionimg.yangkeduo.com/images/2017-12-12/efb5db42397550bffd3211ca6f197498.jpeg',
            'unit_price': '￥17.80',
            'original_price': '',
            'goods_count': '1181'
        },
        {
            'goods_id': '82193785267',
            'goods_name': '【自营】ISB伊珊娜意大利水果系列宠物犬猫沐浴露除臭香波护毛素',
            'goods_image': 'https://omsproductionimg.yangkeduo.com/images/2017-12-12/efb5db42397550bffd3211ca6f197498.jpeg',
            'unit_price': '￥650.00',
            'original_price': '',
            'goods_count': '3000+'
        },
        {
            'goods_id': '74190550836',
            'goods_name': '【新品零0CM嵌入式】海尔电冰箱410L家用法式四门多门官方正品',
            'goods_image': 'https://omsproductionimg.yangkeduo.com/images/2017-12-12/efb5db42397550bffd3211ca6f197498.jpeg',
            'unit_price': '￥5746.00',
            'original_price': '',
            'goods_count': '1000+'
        }
    ],
    'secache': 'c98b29872e8a4b28859db207944ba817',
    'secache_time': timestamp_thirteen(),
    'secashe_data': now_date(),
    'reason': '',
    'error_code': '0000',
    'cache': 0,
    'api_info': 'today:21 max:10000 all[90=21+33+36];expires:2030-12-31',
    'translate_language': 'zh-CN',
    'request_id': 'request_id'
}

@api.route('/coupApply/cms/goodsList', methods=['GET'])
def product_list():
    """获取商品列表接口"""
    product_type = request.args.get('msgType')
    if product_type:
        if product_type == 'getHandsetListOfCus':
            return jsonify(product_info)
        else:
            return jsonify({'secache': 'c98b29872e8a4b28859db207944ba817',
                            'secache_time': timestamp_thirteen(),
                            'secache_date': now_date(),
                            'error_code': '4000',
                            'translate_language': 'zh-CN',
                            'goodsList': []})
    else:
        return jsonify({'msg': '参数错误', 'error_code': '9001'})

@api.route('/coupApply/cms/productDetail', methods=['post'])
def product_detail():
    """商品详情接口"""
    # with open(os.path.join(data_dir, 'productDetail.json'), 'a', encoding='utf-8') as f:
    data = read_data(data_dir + '/productDetail.json')
    response = json.loads(data)
    response['secache_date'] = now_date()
    response['goods_id'] = random.choice(['18382788819', '33809635011', '56996760797', '82193785267', '74190550836'])
    product_id = request.json.get('product_id')

    if product_id in ['18382788819', '33809635011', '56996760797', '82193785267', '74190550836']:
        return jsonify(response)
    else:
        logs.error(f"不存在该商品")
        return jsonify(
            {'error_msg': '获取失败', 'goods_id': '', 'error_code': '4000', 'translate_language': 'zh-CN', 'item': {},
             'secache_date': now_date()}
        )

@api.route('/coupApply/cms/shoppingJoinCart', methods=['post'])
def add_cart():
    """商品加入购物车"""
    goods_id = request.json.get('goods_id')
    count = request.json.get('count')
    price = request.json.get('price')
    if all([goods_id, count, price]):
        if goods_id in good_id_list:
            response = {
                "create_time": now_date(),
                "error_code": "0000",
                "message": "success",
                "translate_language": "zh-CN",
                "user_id": user_id,
                "cart_list": [{
                    "cid": random.sample(range(0, 1000), 1)[0],
                    "product_id": "18382788819",
                    "price": "99.00",
                    "totalPrice": "239.00",
                    "productName": "【2件套】套装秋冬新款仿獭兔毛钉珠皮草毛毛短外套加厚大衣女装",
                    "productImage": "https://omsproductionimg.yangkeduo.com/images/2017-12-12/bcf848aa71c6389607ae7a84b70f1543.jpeg"
                },{
                    "cid": random.sample(range(0, 1000), 1)[0],
                    "productId": "33809635011",
                    "price": "108.00",
                    "totalPrice": "347.00",
                    "productName": "好奇小森林心钻装纸尿裤M22拉拉裤L18/XL14超薄透气裤型尿不湿 1件装",
                    "productImage": "https://omsproductionimg.yangkeduo.com/images/2017-12-12/bcf848aa71c6389607ae7a84b70f1543.jpeg"
                }, {
                    "cid": random.sample(range(0, 1000), 1)[0],
                    "productId": "56996760797",
                    "price": "17.80",
                    "totalPrice": "364.80",
                    "productName": "冻干鸡小胸整块增肥营养发腮狗狗零食新手养猫零食幼猫零食100g",
                    "productImage": "https://omsproductionimg.yangkeduo.com/images/2017-12-12/efb5db42397550bffd3211ca6f197498.jpeg"
                }
                ]
            }
            return jsonify(response)
        else:
            return jsonify({
                "create_time": now_date(),
                "error": "4000",
                "message": "",
                "translate_language": "zh-CN",
                "cart_list": []
            })
    else:
        return jsonify({
            'error': '参数错误或缺少必填参数',
            'error_code': '9001',
        })

if __name__ == '__main__':
    api.run(host='127.0.0.1', port=8787, debug=True)
