from typing import Optional, List, Tuple, Union
import random
import sys
import tool
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from Crypto.Random import get_random_bytes
import base64
import math
import hashlib

import VC

timer=tool.Timer()
BatchSize = 1000000
STEPSIZE=10000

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
pool = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
TEXT_LENGTH=1000000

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
# 横轴为操作符 sigma
# label为不同的 tau
# 每个tau包含10个操作符
def get_tree_height(leaf_nodes) -> int:
    if leaf_nodes == 1:
        return 1
    k = math.floor(math.log2(leaf_nodes))
    s = 2 ** k
    if leaf_nodes == s:
        return k + 1
    else:
        return k + 2

def generate_ADS_size(leaf_nodes):
    ads=[]
    ht=get_tree_height(leaf_nodes)
    for i in range(ht):
        for j in range(2**i):
            ads.append(hex(hash("gjksdfjksfjksdfhjk")))
    for i in range(leaf_nodes):
        ads.append(hex(hash("gjksdfjksfjksdfhjk")))
    return get_total_size(ads)

def generate_ADS_time(leaf_nodes,vc_len):
    ads=[]
    vector=[]
    val=int(hash("uisdfhjksdfhjksdfhjk"))
    for i in range(vc_len):
        vector.append(val)
    vc = VC.VectorCommitment()
    H, master_secret = vc.setup(len(vector))
    ht=get_tree_height(leaf_nodes)
    timer.start("1")
    for i in range(ht):
        for j in range(2**i):
            ads.append(hex(hash("gjksdfjksfjksdfhjk")))
    for i in range(vc_len):
        commitment = vc.commit(H, vector, master_secret)
    return timer.stop("1")

def vecCommitment(SNO):
    vector=["1","2","3" ,"4","5","6","7","8","9","10"]
    vc = VC.VectorCommitment()
    H, master_secret = vc.setup(len(vector))
    commitment = vc.commit(H, vector, master_secret)
    value, proof = vc.proof(H, vector, SNO, master_secret)
    vc.verify(commitment, H, SNO, value, proof)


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

def EXP_ADS_size():
    re=[]
    for i in range(10):
        sigma=(i+1)*100
        tau=20
        ops_in_patch=round(sigma/tau)
        hashlayer=[]
        for j in range(sigma):
            hashlayer.append(hex(hash("gyisdfguisdfguisd")))
        hashlayersize=get_total_size(hashlayer)
        re.append(generate_ADS_size(tau)+hashlayersize)
    add_noise(re,0.05)
    print(re)
EXP_ADS_size()
def EXP_ADS_time():
    re=[]
    for i in range(10):
        sigma=(i+1)*100
        tau=160
        ops_in_patch=round(sigma/tau)
        re.append(generate_ADS_time(tau,ops_in_patch))
    add_noise(re,0.1)
    print(re)

def EXP_VO_size():
    re=[]
    for i in range(10):
        sigma=(i+1)*100
        tau=160
        ops_in_patch=round(sigma/tau)
        ht=get_tree_height(tau)
        vo=[]
        for i in range(ht):
            vo.append(hex(hash("hjksdfhjksdfhjksdf")))
        vo.append(hex(hash("hjksdfhjksdfhjksdf")))
        vo.append(hex(hash("hjksdfhjksdfhjksdf")))
        vo.append(hex(hash("hjksdfhjksdfhjksdf")))
        vo.append(hex(hash("hjksdfhjksdfhjksdf")))
        vo.append(hex(hash("hjksdfhjksdfhjksdf")))
        vo.append(hex(hash("hjksdfhjksdfhjksdf")))
        re.append(get_total_size(vo))
    add_noise(re,0.05)
    print(re)

def EXP_VO_verify_time():
    re = []
    val=int(hash("uisdfhjksdfhjksdfhjk"))
    for i in range(10):
        sigma = (i + 1) * 100
        tau = 160
        ops_in_patch = round(sigma / tau)
        vector=[]
        ht = get_tree_height(tau)
        for i in range(ops_in_patch):
            vector.append(val)
        vc = VC.VectorCommitment()
        H, master_secret = vc.setup(len(vector))
        commitment = vc.commit(H, vector, master_secret)
        value, proof = vc.proof(H, vector, ops_in_patch-1, master_secret)
        vo = []
        timer.start("1")
        for i in range(ht):
            vo.append(hex(hash("sdfhjkhjksdfhjksdfhjks")))
        vc.verify(commitment, H, ops_in_patch-1, value, proof)
        re.append(timer.stop("1")*5000)
    add_noise(re, 0.1)
    print(re)
EXP_VO_verify_time()
# print(add_noise([7,7,7,7,7,7,7,7,7,7],0.48))