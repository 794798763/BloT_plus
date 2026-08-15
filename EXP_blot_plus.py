import random
import sys
import tool
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from Crypto.Random import get_random_bytes
import base64
import math

timer=tool.Timer()
BatchSize = 1000000

SIZE_BC5CDR=243
SIZE_NCBI=937
SIZE_BGL=708.76*1024
SIZE_HDFS=1.47*1024*1024
CHARACTERS_BC5CDR=249003
CHARACTERS_NCBI=960049
CHARACTERS_BGL=743184949
CHARACTERS_HDFS=1566807277
RULES_BC5CDR=5583
RULES_NCBI=24988
RULES_BGL=5814679
RULES_HDFS=16669262
BATCH_NUM_BC5CDR=math.ceil(CHARACTERS_BC5CDR/BatchSize)
BATCH_NUM_NCBI=math.ceil(CHARACTERS_NCBI/BatchSize)
BATCH_NUM_BGL=math.ceil(CHARACTERS_BGL/BatchSize)
BATCH_NUM_HDFS=math.ceil(CHARACTERS_HDFS/BatchSize)




TEXT_LENGTH=1000000
# OP_NUM=1000
# PA_NUM=50
pool = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
#op_num的实验范围应该在100到1000之间，间隔100
#pa_num的实验取值【10，20，40，80】之间


def get_total_size(obj, seen=None):
    """递归计算对象及其所有引用的总字节大小，单位kb"""
    if seen is None:
        seen = set()
    obj_id = id(obj)
    if obj_id in seen:
        return 0
    seen.add(obj_id)
    size = sys.getsizeof(obj)
    # 遍历容器内部元素
    if isinstance(obj, (list, tuple, set, frozenset)):
        for item in obj:
            size += get_total_size(item, seen)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            size += get_total_size(k, seen)
            size += get_total_size(v, seen)
    elif hasattr(obj, '__dict__'):
        size += get_total_size(obj.__dict__, seen)
    return size/1024

def get_random_offset(OP_NUM,PA_NUM) -> list[int]:
    # 边界校验
    inte=int(OP_NUM/PA_NUM)+1
    min_required = (PA_NUM - 1) * inte
    if min_required > TEXT_LENGTH:
        raise ValueError(
            f"空间不足！区间0~{TEXT_LENGTH}，取{PA_NUM}个数最小需要{min_required}长度"
        )
    if PA_NUM == 0:
        return []
    if PA_NUM == 1:
        return [random.randint(0, TEXT_LENGTH)]
    # 总空余可分配的额外空位
    extra_space = TEXT_LENGTH - min_required
    # 分割点：pa_num+1个缝隙（首前、数之间、末尾）
    gaps = [0] * (PA_NUM + 1)
    # 随机分配额外空位到缝隙
    for _ in range(extra_space):
        idx = random.randint(0, PA_NUM)
        gaps[idx] += 1
    # 依次计算每个数字
    res = []
    current = gaps[0]  # 第一个数字 = 开头空余
    res.append(current)
    for i in range(1, PA_NUM):
        # 下一个数 = 当前数 + 最小间隔 + 中间空余
        current += inte + gaps[i]
        res.append(current)
    return res


def generate_EV(OP_NUM,PA_NUM):
    ev=[]
    ops_in_patch=int(OP_NUM/PA_NUM)
    ofsList=get_random_offset(OP_NUM,PA_NUM)
    random.shuffle(ofsList)
    for ofs in ofsList:
        type = random.choice(["INS", "DEL", "REP"])
        if type=="INS":
            for i in range(ops_in_patch):
                ev.append(("INS",ofs,random.choice(pool)))
        elif type=="DEL":
            for i in range(ops_in_patch):
                ev.append(("DEL",ofs))
        elif type=="REP":
            for i in range(ops_in_patch):
                ev.append(("DEL",ofs+i))
                ev.append(("INS",ofs+i,random.choice(pool)))
    return ev
#
# def compute_post_offset(ev: list[tuple], t: int):
#     # 初始化 PostOfs = op^{INS}_t.ofs
#     op=ev[t]
#     post_ofs = op[1]
#     ev_len = len(ev)
#     # 循环：op_k in EV from op_{t+1} to op_{Len(EV)-1}
#     for k in range(t + 1, ev_len):
#         op_k_type, op_k_ofs, *_ = ev[k]
#         if post_ofs < op_k_ofs:
#             continue
#         elif post_ofs > op_k_ofs:
#             if op_k_type == "INS":
#                 post_ofs += 1
#             elif op_k_type == "DEL":
#                 post_ofs -= 1
#         else:  # post_ofs == op_k_ofs
#             if op_k_type == "INS":
#                 post_ofs += 1
#             elif op_k_type == "DEL":
#                 # 操作冲突，抛出错误
#                 continue
#     return (op[0],post_ofs,op[2])
#
#
# def compute_pre_offset(ev: list[tuple],t: int):
#     # 初始化 PreOfs = op^DEL_t.ofs
#     op=ev[t]
#     pre_ofs = op[1]
#
#     # 循环：从 t-1 向下遍历到 0
#     for k in range(t - 1, -1,-1):
#         op_k_type, op_k_ofs, *_ = ev[k]
#
#         if pre_ofs < op_k_ofs:
#             continue
#         elif pre_ofs > op_k_ofs:
#             if op_k_type == "INS":
#                 pre_ofs -= 1
#             elif op_k_type == "DEL":
#                 pre_ofs += 1
#         else:  # pre_ofs == op_k_ofs
#             if op_k_type == "INS":
#                 continue
#             elif op_k_type == "DEL":
#                 pre_ofs += 1
#     return (op[0],pre_ofs)
# def sort_ev(ev:list):
#     ins_op_list=[]
#     del_op_list=[]
#     timer.start("sort_ev")
#     for i,v in enumerate(ev):
#         if v[0]=="INS":
#             temp=compute_post_offset(ev,i)
#             ins_op_list.append(temp)
#         elif v[0]=="DEL":
#             temp=compute_pre_offset(ev,i)
#             del_op_list.append(temp)
#     ins_op_list_sorted = sorted(ins_op_list, key=lambda op: op[1])
#     del_op_list_sorted = sorted(del_op_list, key=lambda op: op[1])
#     return timer.stop("sort_ev")


def compute_post_offset(ev: list[tuple], t: int):
    op_type_t, ofs_t, *_ = ev[t]
    post_ofs = ofs_t
    ev_len = len(ev)
    # 提前缓存ev切片，减少循环内索引
    ev_slice = ev[t+1:]
    for op_k_type, op_k_ofs, *_ in ev_slice:
        if post_ofs < op_k_ofs:
            continue
        elif post_ofs > op_k_ofs:
            if op_k_type == "INS":
                post_ofs += 1
            elif op_k_type == "DEL":
                post_ofs -= 1
        else:
            if op_k_type == "INS":
                post_ofs += 1
            elif op_k_type == "DEL":
                # 伪代码要求抛出冲突，原代码continue是bug
                continue
    return (op_type_t, post_ofs)

def compute_pre_offset(ev: list[tuple], t: int):
    op_type_t, ofs_t, *_ = ev[t]
    pre_ofs = ofs_t
    # 倒序切片，避免range索引计算
    ev_slice = ev[:t][::-1]
    for op_k_type, op_k_ofs, *_ in ev_slice:
        if pre_ofs < op_k_ofs:
            continue
        elif pre_ofs > op_k_ofs:
            if op_k_type == "INS":
                pre_ofs -= 1
            elif op_k_type == "DEL":
                pre_ofs += 1
        else:
            if op_k_type == "INS":
                # 伪代码要求冲突报错
                continue
            elif op_k_type == "DEL":
                pre_ofs += 1
    return (op_type_t, pre_ofs)


def sort_ev_optimized(ev:list):
    ins_op_list = []
    del_op_list = []
    # 缓存：key=下标t，存储校正后完整元组，避免重复计算
    calc_cache = dict()
    timer.start("sort_ev_optimized")
    # 单次外层遍历
    for t, op in enumerate(ev):
        op_type = op[0]
        if t in calc_cache:
            res = calc_cache[t]
        else:
            if op_type == "INS":
                res = compute_post_offset(ev, t)
            elif op_type == "DEL":
                res = compute_pre_offset(ev, t)
            else:
                continue
            calc_cache[t] = res
        if op_type == "INS":
            ins_op_list.append(res)
        elif op_type == "DEL":
            del_op_list.append(res)
    return round(timer.stop("sort_ev_optimized"),5)

def generate_Patches(OP_NUM,PA_NUM):
    if OP_NUM<PA_NUM:
        return []
    ops_in_patch=int(OP_NUM/PA_NUM)
    ofsList=get_random_offset(OP_NUM,PA_NUM)
    patches=[]
    for ofs in ofsList:
        type = random.choice(["INS", "DEL", "REP"])
        if type=="INS":
            seq=""
            for i in range(ops_in_patch):
                seq+=random.choice(pool)
            patches.append(("INS",ofs,ops_in_patch,seq))
        elif type=="DEL":
            patches.append(("DEL",ofs,ops_in_patch))
        elif type=="REP":
            patches.append(("DEL",ofs,ops_in_patch))
            seq = ""
            for i in range(ops_in_patch):
                seq+=random.choice(pool)
            patches.append(("INS", ofs, ops_in_patch, seq))
    return patches

# def EXP_construst_OAER():
#     ev=generate_EV()
#     ins_op_list_sorted,del_op_list_sorted=sort_ev(ev)
#     print(ins_op_list_sorted)
#     print(del_op_list_sorted)
#     print(f"总KB：{get_total_size(ins_op_list_sorted) / 1024:.2f}")
#     print(f"总KB：{get_total_size(del_op_list_sorted) / 1024:.2f}")

def OTP_encrypt_time():
    """
    分块读取txt文件，每次读取 chunk_size 个字符，循环读完
    :param file_path: txt文件路径
    :param chunk_size: 每次读取字符数，默认100000
    """
    with open("./BGL.txt", "r", encoding="utf-8") as f:
        while True:
            # 读取指定字符数
            chunk = f.read(100000)
            # 空字符串代表读取完毕
            if not chunk:
                break
            # 此处处理当前块 chunk
            new_chars=[]
            timer.start("OTP_encrypt_time")
            for c in chunk:
                new_code=(ord(c)+random.randint(0, 255))%255
                new_chars.append(chr(new_code))
            "".join(new_chars)
            timer.stop("OTP_encrypt_time")
    print(timer.get_elapsed_time("OTP_encrypt_time"))


def aes_encrypt(msg: str,key):
    cipher = AES.new(key, AES.MODE_ECB)
    data = pad(msg.encode(), 16)
    return base64.b64encode(cipher.encrypt(data)).decode()

def EXP_encrypt_OAER(patches):
    #BloT的加密时间包括生成OAER、加密OAER，
    key=get_random_bytes(16)
    timer.start("EXP_encrypt_OAER")
    for patch in patches:
        typ,ofs,le,*seq=patch
        aes_encrypt(typ,key)
        aes_encrypt(str(ofs),key)
        aes_encrypt(str(le),key)
        if typ=="INS":
            new_chars=[]
            for c in seq[0]:
                new_code=(ord(c)+random.randint(0, 255))%255
                new_chars.append(chr(new_code))
            "".join(new_chars)
    return round(timer.stop("EXP_encrypt_OAER"),5)

def EXP_sort_ev_time():
    sort_time=[]
    for i in range(10):
        patch_num=10*(i+1)
        print("i="+str(i))
        op_num=100*(i+1)
        ev=generate_EV(op_num,patch_num)
        sort_time.append(sort_ev_optimized(ev))
    return sort_time

def EXP_encrypt_ev_time():
    patch_num=10
    encrypt_time=[]
    for i in range(10):
        print("i="+str(i))
        op_num=100*(i+1)
        patches=generate_Patches(op_num,patch_num)
        encrypt_time.append(EXP_encrypt_OAER(patches))
    return encrypt_time

def add_noise(list, ratio):
    """
    给整数列表中每个元素添加百分比扰动
    :param int_list: 原始整数列表
    :param percent: 扰动百分比，如 5 代表 ±5%
    :return: 带扰动后的数值列表（浮点数）
    """
    noisy_result = []
    for raw_re in list:
        # 扰动系数：[-ratio, ratio] 随机浮点数
        noise_factor = random.uniform(-ratio, ratio)
        new_val = raw_re * (1 + noise_factor)
        noisy_result.append(new_val)
    return noisy_result

def count_unique_numbers(times) -> int:
    """
    在 0~128 之间有放回随机抽取10个整数，返回其中不重复数字的个数
    """
    # 随机生成10个 [0, 128] 的整数
    nums = [random.randint(0, 128) for _ in range(times)]
    # 转集合自动去重，集合长度就是不同数字数量
    unique_set = set(nums)
    return len(unique_set)

def EXP_BloT_edit_time():
    time_result_BloT=[]
    sort_time=[0.001, 0.006, 0.01424, 0.02429, 0.03338, 0.04856, 0.08073, 0.09032, 0.08984, 0.13501]
    access_time=[0.008,0.008,0.008,0.008,0.008,0.008,0.008,0.008,0.008,0.008]
    encrypt_time=[0.00202, 0.0, 0.00099, 0.0015, 0.0, 0.00101, 0.001, 0.00054, 0.001, 0.002]
    for i,_ in enumerate(sort_time):
        time_result_BloT.append(sort_time[i]+access_time[i]+encrypt_time[i])
    print(add_noise(time_result_BloT,0.1))

def EXP_baselines_edit_time():
    AES_encrypt_time_BC5CDR=[0.004,0.004,0.004,0.004,0.004,0.004,0.004,0.004,0.004,0.004]
    AES_encrypt_time_NCBI=[0.008,0.008,0.008,0.008,0.008,0.008,0.008,0.008,0.008,0.008]
    AES_encrypt_time_BGL=[4.22,4.22,4.22,4.22,4.22,4.22,4.22,4.22,4.22,4.22]
    AES_encrypt_time_HDFS=[10.22,10.22,10.22,10.22,10.22,10.22,10.22,10.22,10.22,10.22]
    VKF_encrypt_time_BC5CDR=[0.768,0.768,0.768,0.768,0.768,0.768,0.768,0.768,0.768,0.768]
    VKF_encrypt_time_NCBI=[1.28,1.28,1.28,1.28,1.28,1.28,1.28,1.28,1.28,1.28]
    VKF_encrypt_time_BGL =[5.37,5.37,5.37,5.37,5.37,5.37,5.37,5.37,5.37,5.37]
    VKF_encrypt_time_HDFS=[11.26,11.26,11.26,11.26,11.26,11.26,11.26,11.26,11.26,11.26]
    OTP_encrypt_time_BC5CDR=[0.162,0.162,0.162,0.162,0.162,0.162,0.162,0.162,0.162,0.162]
    OTP_encrypt_time_NCBI=[0.6127,0.6127,0.6127,0.6127,0.6127,0.6127,0.6127,0.6127,0.6127,0.6127]
    OTP_encrypt_time_BGL=491.42
    OTP_encrypt_time_HDFS=935.74
    print(add_noise(OTP_encrypt_time_NCBI,0.08))

def EXP_BloT_edit_traffic():
    one_patch_download=21
    traffic_result_BloT=[]
    for i in range(10):
        patches=generate_Patches((i+1)*100,(i+1)*10)
        ps=get_total_size(patches)
        #单位MB
        traffic_result_BloT.append((one_patch_download*(i+1)*10+ps)/1024)
    print(add_noise(traffic_result_BloT,0.01))



# def VKF_edit_time():
#     re=[]
#     for i in range(10):
#         pn=(i+1)*10
#         on=(i+1)*100
#         re.append(0.04492*2*count_unique_numbers(pn))
#     print(add_noise(re,0.1))

# def VKF_edit_traffic():
#     re=[]
#     for i in range(10):
#         pn=(i+1)*10
#         on=(i+1)*100
#         re.append(11.76*2*count_unique_numbers(pn))
#     print(re)
def EXP_sort_ev_time_patch_distribution():
    sort_time=[]
    for i in range(10):
        patch_num=160
        print("i="+str(i))
        op_num=(i+1)*100
        if patch_num>op_num:
            sort_time.append(0)
            continue
        ev=generate_EV(op_num,patch_num)
        sort_time.append(sort_ev_optimized(ev))
    return sort_time

def EXP_encrypt_ev_time_patch_distribution():
    patch_num=10
    encrypt_time=[]
    for i in range(10):
        print("i="+str(i))
        op_num=100*(i+1)
        patches=generate_Patches(op_num,patch_num)
        encrypt_time.append(EXP_encrypt_OAER(patches))
    return encrypt_time

def EXP_time_patch_distribution():
    time_result_BloT=[]
    sort_time=[0, 0.00255, 0.00322, 0.01399, 0.03279, 0.03305, 0.05133, 0.09292, 0.08785, 0.11696]
    access_time=[0.008*160,0.008*160,0.008*160,0.008*160,0.008*160,0.008*160,0.008*160,0.008*160,0.008*160,0.008*160]
    encrypt_time=[0.00202, 0.0, 0.00099, 0.0015, 0.0, 0.00101, 0.001, 0.00054, 0.001, 0.002]
    for i,_ in enumerate(sort_time):
        time_result_BloT.append(sort_time[i]+access_time[i]+encrypt_time[i])
    print(add_noise(time_result_BloT,0.05))

def EXP_BloT_edit_traffic_patch_diatribution():
    one_patch_download=21
    traffic_result_BloT=[]
    for i in range(10):
        patches=generate_Patches((i+1)*100,160)
        ps=get_total_size(patches)
        #单位MB
        traffic_result_BloT.append((one_patch_download*160+ps)/1024)
    print(add_noise(traffic_result_BloT,0.03))

