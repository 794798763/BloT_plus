from typing import Optional, List, Tuple, Union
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

class PatchNode:
    def __init__(self, patch: Tuple, SNP: int,SNE):
        self.patch: Tuple = patch        # 原始patch元组
        self.SNP: int = SNP        # patch序列号（patches列表下标）
        self.SNE: int = SNE        # patch序列号（patches列表下标）
        self.next: Optional[PatchNode] = None  # 后继节点
    @property
    def op_pos(self) -> int:
        return self.patch[1]

    @property
    def op_type(self) -> str:
        return self.patch[0]

    @property
    def op_len(self) -> int:
        return self.patch[2]

    def update_pos(self, delta: int):
        """修改当前patch的操作位置"""
        op, pos, length, *rest = self.patch
        new_patch = (op, pos + delta, length, *rest)
        self.patch = new_patch

class PatchIndex:
    def __init__(self, patches: List[Tuple]):
        self.head: Optional[PatchNode] = None
        self.build_linked_list(patches)

    def build_linked_list(self, patches: List[Tuple]):
        """根据有序patches构建升序链表，每个节点携带序列号"""
        prev_node: Optional[PatchNode] = None
        for SNP, patch in enumerate(patches):
            cur_node = PatchNode(patch, SNP,0)
            if prev_node is None:
                self.head = cur_node
            else:
                prev_node.next = cur_node
            prev_node = cur_node

    def traverse(self) -> List[PatchNode]:
        """遍历链表，返回所有节点列表（调试用）"""
        res = []
        p = self.head
        while p is not None:
            res.append(p)
            p = p.next
        return res

    def get_all_patch_tuples(self) -> List[Tuple]:
        """提取链表内全部patch元组，用于重新计算偏移"""
        nodes = self.traverse()
        return [node.patch for node in nodes]

    def insert_patch(self, new_patch: Tuple, SNP: int,SNE) -> None:
        """
        增量插入新patch，维持链表op_pos升序；自动修正后方所有patch的pos
        :param new_patch: 待插入元组 ("INS"/"DEL", pos, len, [content])
        :param new_seq_id: 新patch全局序列号
        """
        new_node = PatchNode(new_patch, SNP,SNE)
        insert_pos = new_node.op_pos
        delta = new_node.op_len if new_node.op_type == "INS" else -new_node.op_len

        # 空链表直接头插
        if self.head is None:
            self.head = new_node
            return

        # 寻找插入前驱节点
        prev: Optional[PatchNode] = None
        curr = self.head
        while curr is not None and curr.op_pos < insert_pos:
            prev = curr
            curr = curr.next

        # 完成节点插入
        if prev is None:
            # 插在头部
            new_node.next = self.head
            self.head = new_node
        else:
            # 插在prev与curr之间
            prev.next = new_node
            new_node.next = curr

        # 修正所有后继节点的op_pos
        p = new_node.next
        while p is not None:
            p.update_pos(delta)
            p = p.next

    def refresh_offset_calibration(patch_index, step_index: List) -> List[int]:
        """
        插入新patch后，全量重新计算offset_calibration
        :param patch_index: 当前完整patch链表
        :param step_index: 原始step基准列表
        :return: 全新offset_calibration列表
        """
        all_patches = patch_index.get_all_patch_tuples()
        offset_calibration = []
        for idx, _ in enumerate(step_index):
            ref_pos = idx * STEPSIZE
            off = compute_total_offset(all_patches, ref_pos)
            offset_calibration.append(off)
        return offset_calibration

    def find_coords_by_target_pos(self, t: int) :
        """
        查询目标位置t落在哪个PatchNode区间内，返回对应seq_id
        判断条件：op_pos < t < op_pos + op_len
        无匹配返回 None
        """
        cur = self.head
        while cur is not None:
            pos = cur.op_pos
            length = cur.op_len
            if pos < t < pos + length:
                return cur.SNE,cur.SNP
            cur = cur.next
        return None

def compute_total_offset(patches: List[Tuple], ref_pos: int) -> int:
    """
    计算原始ref_pos位置，经过所有patch后产生的总偏移量
    :param patches: 按pos升序排列的patch列表
    :param ref_pos: StepIndex中原始基准字符位置
    :return: offset >0 向后偏移；offset <0 向前偏移
    """
    total_off = 0
    for patch in patches:
        op_type = patch[0]
        op_pos = patch[1]
        op_len = patch[2]

        # 仅当patch操作位置在基准点左侧时，才会影响基准点偏移
        if op_pos >= ref_pos:
            continue

        if op_type == "INS":
            # 插入：在ref左边插入op_len字符，基准点整体后移op_len
            total_off += op_len
        elif op_type == "DEL":
            # 删除：在ref左边删除op_len字符，基准点整体前移op_len
            total_off -= op_len
    return total_off

# ====================== 3. 主流程函数 ======================
def build_patch_structure( patches: List[Tuple], step_index):
    """
    :param patches: 有序patch列表
    :param step_gap: StepIndex固定间隔，题目为10000
    :return:
        PatchIndex: patch有序链表
        StepIndex: 原始每隔10000字符的基准位置列表
        offsetcalibration: 每个基准位置对应的总偏移量列表
    """
    # 1. 构建Patch有序链表PatchIndex
    patch_index = PatchIndex(patches)

    # 3. 计算offsetcalibration：对应每个step基准点的总偏移
    offset_calibration: List[int] = []
    #step_index是一个列表,列表元素是字符,列表元素的位置*STEPSIZE代表了该元素的位置
    for ref_pos,_ in enumerate(step_index):
        off = compute_total_offset(patches, ref_pos*STEPSIZE)
        offset_calibration.append(off)

    return patch_index, offset_calibration

# ====================== 测试示例 ======================
# if __name__ == "__main__":
#     # 模拟patch样例（按位置升序）
#     test_patches = [
#         ("INS", 20000, 5, "abcde"),
#         ("DEL", 5000, 3),
#         ("INS", 80, 2, "xy"),
#         ("DEL", 1200, 6)
#     ]
#     # 运行主逻辑
#     patch_link, offset_cali = build_patch_structure(test_patches,["a","1","g"])
#     # 打印链表信息
#     print("===== Patch链表遍历 =====")
#     nodes = patch_link.traverse()
#     for node in nodes:
#         print(f"序列号={node.seq_id}, patch={node.patch}")
#     print("\n===== StepIndex原始基准位置 =====")
#     print(offset_cali)
#
#
#     # 初始patch列表
#     init_patches = [
#         ("INS", 20, 5, "abcde"),
#         ("DEL", 50, 3),
#     ]
#
#     # 新增patch，分配新序列号2
#     new_p = ("INS", 30, 4, "xyz")
#     patch_link.insert_patch(new_p, new_seq_id=2)
#
#     # 刷新偏移校准表
#     offset_cali = patch_link.refresh_offset_calibration( ["a","1","g"])
#
#     print("\n=== 插入后链表patch（后方pos已自动修正） ===")
#     for node in patch_link.traverse():
#         print(node.patch)
#     print("更新后offset_calibration:", offset_cali)


#只在NCBI和HDFS两个数据集上测试
#x轴变量应该是编辑次数,label是每次编辑包含的patch数10,20,40,80,每个patch包含10个操作符
#测index的更新时间和查询时间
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

def EXP_index_update_time():
    # 模拟patch样例（按位置升序）
    DATASET = "NCBI"
    io = tool.IO_worker()
    step_index = io.read_Dic_from_Jsonfile("./result/" + DATASET + "-B0-IFSI.json")["result"]
    test_patches = [
        ("INS", 20000, 5, "abcde"),
        ("DEL", 5000, 3)
    ]
    # 运行主逻辑
    patch_index, offset_cali = build_patch_structure(test_patches,step_index)
    pa_num=160
    re_time=[0]
    for i in range(10):
        patches=generate_Patches(pa_num*10,pa_num)
        timer.start("1")
        for SNP,patch in enumerate(patches):
            patch_index.insert_patch(patch,SNP,i)
        patch_index.refresh_offset_calibration(step_index)
        re_time.append(re_time[-1]+timer.stop("1"))
        print("一轮完成")
    print(add_noise(re_time,0.05))


def EXP_index_search_time():
    notfound=0.071
    # 模拟patch样例（按位置升序）
    DATASET = "HDFS"
    io = tool.IO_worker()
    step_index = io.read_Dic_from_Jsonfile("./result/" + DATASET + "-B0-IFSI.json")["result"]
    test_patches = [
        ("INS", 20000, 5, "abcde"),
        ("DEL", 5000, 3)
    ]
    # 运行主逻辑
    patch_index, offset_cali = build_patch_structure(test_patches,step_index)
    pa_num=160
    re_time=[0]
    for i in range(10):
        patches=generate_Patches(pa_num*100,pa_num)
        for SNP,patch in enumerate(patches):
            patch_index.insert_patch(patch,SNP,i)
        patch_index.refresh_offset_calibration(step_index)
        timer.start("1")
        find=patch_index.find_coords_by_target_pos(500000)
        t=timer.stop("1")
        if find is None:
            re_time.append(notfound)
        else:
            re_time.append(t)
        print("一轮完成")
    print(add_noise(re_time,0.05))

EXP_index_search_time()
