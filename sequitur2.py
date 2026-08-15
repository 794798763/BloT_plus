
class Character:

    def __init__(self,c):
        self.data=c
        self.pre_character=None
        self.next_character=None

class Sequitur2:
    def __init__(self):
        #ruleHeads，key是rule代码，value是链表的第一个元素
        self.ruleHeads=dict()
        #指向R0的最新一个插上去的charactor
        self.R0Tail=None
        self.ruleNumber=0
        #key是字符对，value是指针
        self.digrams_to_char=dict()
        self.digrams_to_rule_name=dict()
        #key是rule名，value是使用的次数
        self.ruleUsageCount=dict()

    def get_rules_in_dict(self):
        #使用次数为1的Rule要被消掉,目前还没消
        re=dict()
        for i in self.ruleHeads.keys():
            node=self.ruleHeads[i]
            templist=[]
            while node is not None:
                templist.append(node.data)
                node=node.next_character
            re[i]=templist
        return re

    #删掉所有使用次数为1的rule
    #使用次数为1的rule要想上合并
    #还要更新rules的使用次数
    #先重组链表，再改引用
    #wash后就只能输出不能新增了
    #不用递归
    def wash_rules_by_usage(self):
        self.digrams_to_char=dict()
        self.digrams_to_rule_name=dict()
        for rule_name in self.ruleHeads.keys():
            if self.ruleUsageCount[rule_name]<2:
                continue
            node=self.ruleHeads[rule_name]
            while True:
                c=node.data
                if len(c)>1:
                    if self.ruleUsageCount[c]<2:
                        pre=node.pre_character
                        next=node.next_character
                        head=self.ruleHeads[c]
                        tail=head.next_character
                        while tail.next_character is not None:
                            tail=tail.next_character
                        #链接head和pre tail和next
                        if pre is None:
                            self.ruleHeads[rule_name]=head
                        else:
                            pre.next_character=head
                        if next is not None:
                            next.pre_character = tail
                        head.pre_character=pre
                        tail.next_character=next
                        #把node定位到新插入的rule上
                        node = head
                        continue
                if node.next_character is None:
                    break
                node=node.next_character
        for rule_name in self.ruleUsageCount.keys():
            if self.ruleUsageCount[rule_name]<2:
                self.ruleHeads.pop(rule_name)
                self.ruleNumber-=1
        self.ruleUsageCount=dict()
        temp_count=0
        mapdict=dict()
        new_ruleHeads=dict()
        for old_ruleName in self.ruleHeads.keys():
            new_ruleName='R'+str(temp_count)
            temp_count+=1
            node=self.ruleHeads[old_ruleName]
            new_ruleHeads[new_ruleName]=node
            mapdict[old_ruleName]=new_ruleName
        self.ruleHeads=new_ruleHeads
        for ruleName in self.ruleHeads.keys():
            node=self.ruleHeads[ruleName]
            while node is not None:
                c=node.data
                if c in mapdict.keys():
                    node.data=mapdict[c]
                node=node.next_character
        del mapdict



            


    # 最后要检查是不是有rule的使用次数变为了1，这个在导出时检查
    def run_new_string(self,symbol_list):
        if symbol_list=="":
            return True
        #第一个字符一定是直接加到R0里去
        tempC = Character(symbol_list[0])
        if 'R0' not in self.ruleHeads.keys():
            #创建R0
            self.ruleHeads['R0'] = tempC
            self.R0Tail = tempC
            self.ruleUsageCount['R0']=100
        else:
            self.R0Tail.next_character=tempC
            tempC.pre_character=self.R0Tail
            self.R0Tail=tempC
        pre_char = self.R0Tail
        for c in symbol_list[1:]:
            # print(self.get_rules_in_dict())
            # print(c)
            curr_char=Character(c)
            char_pair=pre_char.data+curr_char.data
            #新的字符对已经不是第一次出现
            while char_pair in self.digrams_to_char.keys():
                old_first_char = self.digrams_to_char[char_pair]
                old_second_char = old_first_char.next_character
                old_zero_char=None
                if old_first_char.pre_character is not None:
                    old_zero_char=old_first_char.pre_character
                old_third_char=None
                if old_second_char.next_character is not None:
                    old_third_char=old_second_char.next_character
                # 先检查是不是三个连号,如果是三联号那么直接跳出循环，把最后一个字符直接插入R0
                if old_second_char is pre_char:
                    break
                # 先排除pre的前置为空的错误
                if pre_char.pre_character is None:
                    break

                #检查是不是有一个专门的rule指代这个字符对
                if old_zero_char is None and old_third_char is None:
                    # 有直接指代，直接替换为这个rule即可
                    rule_name=self.digrams_to_rule_name[char_pair]
                    new_rule_in_R0 = Character(rule_name)
                    self.ruleUsageCount[rule_name] = self.ruleUsageCount[rule_name] + 1
                    # 截断pre和pre of pre之间的链表
                    pre_of_pre = pre_char.pre_character
                    pre_of_pre.next_character = None
                    if self.digrams_to_char.get(str(pre_of_pre.data) + str(pre_char.data)) is pre_of_pre:
                        self.digrams_to_char.pop(str(pre_of_pre.data) + str(pre_char.data), None)
                        self.digrams_to_rule_name.pop(str(pre_of_pre.data) + str(pre_char.data), None)
                    # 替换时如果有rule被替换了，使用次数要减一
                    if len(curr_char.data) > 1:
                        self.ruleUsageCount[curr_char.data] = self.ruleUsageCount[curr_char.data] - 1
                    if len(pre_char.data) > 1:
                        self.ruleUsageCount[pre_char.data] = self.ruleUsageCount[pre_char.data] - 1
                    self.R0Tail = pre_of_pre
                    #digrams也要变更，删除消失了的字符对(此处没有)
                #没有专门的rule指代这个字符对
                #要创建一个新的rule

                else:
                    #x需要新建一条rule
                    self.ruleNumber=self.ruleNumber+1
                    new_rule_name='R'+str(self.ruleNumber)
                    #旧rule中的占位符
                    new_rule = Character(new_rule_name)
                    #生成新rule
                    old_first_char.pre_character = None
                    old_first_char.next_character = old_second_char
                    old_second_char.pre_character = old_first_char
                    old_second_char.next_character = None
                    self.ruleHeads[new_rule_name] = old_first_char

                    #R0中的占位符
                    # 操作R0
                    new_rule_in_R0 = Character(new_rule_name)
                    self.R0Tail = new_rule_in_R0
                    if old_zero_char is None:
                        #操作旧rule
                        #重新链接旧rule的链
                        new_rule.next_character=old_third_char
                        old_third_char.pre_character=new_rule
                        #修改到旧rule的引用
                        self.ruleHeads[self.digrams_to_rule_name[char_pair]]=new_rule
                        #操作digram,删除消失的字符对
                        out_dig=str(old_second_char.data)+str(old_third_char.data)
                        if self.digrams_to_char.get(out_dig) is old_second_char:
                            self.digrams_to_rule_name.pop(out_dig,None)
                            self.digrams_to_char.pop(out_dig,None)
                        #添加产生的新字符对
                        new_dig=new_rule_name+str(old_third_char.data)
                        self.digrams_to_rule_name[new_dig]=self.digrams_to_rule_name[char_pair]
                        self.digrams_to_char[new_dig]=new_rule
                        # 截断pre和pre of pre之间的链表
                        pre_of_pre = pre_char.pre_character
                        pre_of_pre.next_character = None
                        if self.digrams_to_char.get(str(pre_of_pre.data) + str(pre_char.data)) is pre_of_pre:
                            self.digrams_to_char.pop(str(pre_of_pre.data) + str(pre_char.data), None)
                            self.digrams_to_rule_name.pop(str(pre_of_pre.data) + str(pre_char.data), None)
                        # 替换时如果有rule被替换了，使用次数要减一
                        if len(curr_char.data) > 1:
                            self.ruleUsageCount[curr_char.data] = self.ruleUsageCount[curr_char.data] - 1
                        if len(pre_char.data) > 1:
                            self.ruleUsageCount[pre_char.data] = self.ruleUsageCount[pre_char.data] - 1
                        #操作引用次数
                        # 新生成的rule的引用次数一定是2
                        self.ruleUsageCount[new_rule_name] = 2
                        #旧rule的引用次数不变
                    else:
                        #前面不空但是后面空
                        if old_third_char is None:
                            # 操作旧rule
                            # 重新链接rule的链
                            new_rule.pre_character = old_zero_char
                            old_zero_char.next_character = new_rule
                            # 修改到该rule的引用,，不需要
                            # 操作digram,删除消失的字符对
                            out_dig = str(old_zero_char.data) + str(old_first_char.data)
                            if self.digrams_to_char.get(out_dig) is old_zero_char:
                                self.digrams_to_rule_name.pop(out_dig, None)
                                self.digrams_to_char.pop(out_dig, None)
                            # 添加产生的新字符对
                            new_dig =str(old_zero_char.data)+ new_rule_name
                            self.digrams_to_rule_name[new_dig] = self.digrams_to_rule_name[char_pair]
                            self.digrams_to_char[new_dig] = old_zero_char
                            # 操作引用次数
                            # 新生成的rule的引用次数一定是2
                            # 截断pre和pre of pre之间的链表
                            pre_of_pre = pre_char.pre_character
                            pre_of_pre.next_character = None
                            if self.digrams_to_char.get(str(pre_of_pre.data) + str(pre_char.data)) is pre_of_pre:
                                self.digrams_to_char.pop(str(pre_of_pre.data) + str(pre_char.data), None)
                                self.digrams_to_rule_name.pop(str(pre_of_pre.data) + str(pre_char.data), None)
                            # 替换时如果有rule被替换了，使用次数要减一
                            if len(curr_char.data) > 1:
                                self.ruleUsageCount[curr_char.data] = self.ruleUsageCount[curr_char.data] - 1
                            if len(pre_char.data) > 1:
                                self.ruleUsageCount[pre_char.data] = self.ruleUsageCount[pre_char.data] - 1

                            self.ruleUsageCount[new_rule_name] = 2
                            # 旧rule的引用次数不变
                        else:
                            #前后都不空
                            # 操作旧rule
                            # 重新链接rule的链
                            new_rule.pre_character = old_zero_char
                            old_zero_char.next_character = new_rule
                            new_rule.next_character=old_third_char
                            old_third_char.pre_character=new_rule
                            # 修改到该rule的引用,不需要改
                            # 操作digram,删除消失的字符对
                            out_dig1 = str(old_zero_char.data) + str(old_first_char.data)
                            if self.digrams_to_char.get(out_dig1) is old_zero_char:
                                self.digrams_to_rule_name.pop(out_dig1, None)
                                self.digrams_to_char.pop(out_dig1, None)
                            out_dig2 = str(old_second_char.data) + str(old_third_char.data)
                            if self.digrams_to_char.get(out_dig2) is old_second_char:
                                self.digrams_to_rule_name.pop(out_dig2, None)
                                self.digrams_to_char.pop(out_dig2, None)
                            # 添加产生的新字符对
                            new_dig1 = str(old_zero_char.data) + new_rule_name
                            new_dig2 = new_rule_name +str(old_third_char.data)
                            self.digrams_to_rule_name[new_dig1] = self.digrams_to_rule_name[char_pair]
                            self.digrams_to_rule_name[new_dig2] = self.digrams_to_rule_name[char_pair]
                            self.digrams_to_char[new_dig1] = old_zero_char
                            self.digrams_to_char[new_dig2] = new_rule
                            # 操作引用次数
                            # 截断pre和pre of pre之间的链表
                            pre_of_pre = pre_char.pre_character
                            pre_of_pre.next_character = None
                            if self.digrams_to_char.get(str(pre_of_pre.data) + str(pre_char.data)) is pre_of_pre:
                                self.digrams_to_char.pop(str(pre_of_pre.data) + str(pre_char.data), None)
                                self.digrams_to_rule_name.pop(str(pre_of_pre.data) + str(pre_char.data), None)
                            # 替换时如果有rule被替换了，使用次数要减一
                            if len(curr_char.data) > 1:
                                self.ruleUsageCount[curr_char.data] = self.ruleUsageCount[curr_char.data] - 1
                            if len(pre_char.data) > 1:
                                self.ruleUsageCount[pre_char.data] = self.ruleUsageCount[pre_char.data] - 1

                            # 新生成的rule的引用次数一定是2
                            self.ruleUsageCount[new_rule_name] = 2
                            # 旧rule的引用次数不变
                    # 当前字符对所在的rule变化
                    self.digrams_to_rule_name[char_pair] = new_rule_name
                pre_char = pre_of_pre
                curr_char = new_rule_in_R0
                char_pair = pre_char.data + curr_char.data
            # 字符对第一次出现
            if char_pair not in self.digrams_to_char.keys():
                # 更新到digrams和R0里即可
                pre_char.next_character = curr_char
                curr_char.pre_character = pre_char
                self.R0Tail = curr_char
                self.digrams_to_char[char_pair] = pre_char
                self.digrams_to_rule_name[char_pair] = 'R0'
                pre_char = curr_char
            else:
                pre_char.next_character = curr_char
                curr_char.pre_character = pre_char
                self.R0Tail = curr_char
                pre_char = curr_char



    def resort(self,cfg_dict):
        re_dict=dict()
        l=len(cfg_dict)
        for k,vs in cfg_dict.items():
            new_rule_name=rule_name_to_new(l,k)
            new_chars=[]
            for v in vs:
                if len(v)>1:
                    new_chars.append(rule_name_to_new(l,v))
                else:
                    new_chars.append(v)
            re_dict[new_rule_name]=new_chars
        return re_dict

def rule_id_to_name(node_id):
    return "R"+str(node_id)


def rule_name_to_id(rule_name):
    return int(rule_name[1:])

def rule_name_to_new(length,rule_name):
    if rule_name == "R0":
        return "R0"
    else:
        old_id = rule_name_to_id(rule_name)
        new_id = length - old_id
        new_name=rule_id_to_name(new_id)
        return new_name






def test():
    s1='abcabdabcabdaba'
    s2='abcabdassdgsdgsdgsdgbcabdaba'
    seq=Sequitur2()
    seq.run_new_string(s1)
    seq.run_new_string(s2)
    print(seq.get_rules_in_dict())
    print(seq.ruleUsageCount)
    seq.wash_rules_by_usage()
    print(seq.get_rules_in_dict())


def test1():
    s = 'abcabdassdgsdgsdgsdgbcabdaba'
    seq = Sequitur2()
    seq.run_new_string(s)
    d=seq.get_rules_in_dict()
    print(d)
    seq.wash_rules_by_usage()
    d=seq.get_rules_in_dict()
    print(d)
    d=seq.resort(d)
    print(d)