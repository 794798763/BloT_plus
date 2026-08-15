
# print("1差旅费:"+str(953+180))
# print("2差旅费:"+str(11520+13100+5642+4320))
# print("3住宿费:"+str(391.246*7+357.14*7+362*3+400*12+400*2+350*2+380*10+400*11+363*3+250*2+312.5*8))
# print("4印刷费:"+str(0.3*7200+0.8*4580+75*60+3*563+0.15*9169+0.8*264+25*7+470.1+178.5+240*27))
# print("5出版及知识产权:"+str(3115+135))
# print("6出版及知识产权:"+str(100000))
# print("7劳务费:"+str(3*3000*7+2500*2*7+2*1500*7+1000*7))
# print("8审计费:"+str(75000))
#
# print("合计："+str(1133+34582+24913.7+20903.15+3250+100000+126000+75000))
import tool
DATASET="HDFS"
BatchSize = 1000000


# 单位KB，hash使用的sha256 32bytes
def ADS_size(num_leaf_node,hash_size,Ciphertext_size):
    count=2*num_leaf_node*hash_size
    print(count/1024+Ciphertext_size)

def count_rule(num_of_charcters):
    io = tool.IO_worker()
    cfg = io.read_Dic_from_Jsonfile("./result/"+DATASET+"-B0-cfg.json")
    num_of_rules=len(cfg)
    num_of_all_rules=(num_of_charcters/BatchSize)*num_of_rules
    return num_of_all_rules

n=count_rule(1566807277)
print(n)
ADS_size(n,32,0.27*1024*1024)
