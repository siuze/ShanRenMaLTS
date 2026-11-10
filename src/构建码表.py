import collections
import math
import os
import re
from datetime import datetime

try:
	import marisa_trie
except ImportError:
	marisa_trie = None
import pandas as pd
try:
	import pytz
	UTC8 = pytz.timezone("Asia/Shanghai")
except ImportError:
	try:
		from zoneinfo import ZoneInfo
		UTC8 = ZoneInfo("Asia/Shanghai")
	except ImportError:
		from datetime import timedelta, timezone
		UTC8 = timezone(timedelta(hours=8))

# build_path = '../tmp'
build_path = "build"
if not os.path.exists(build_path):
	os.makedirs(build_path)
# pipreqs . --encoding=utf8 --force
编码计数字典 = {}


def 添加已用编码(编码):
	编码 = 编码.lower()
	编码计数字典[编码] = (编码计数字典[编码][0] + 1,) if (编码 in 编码计数字典) else (1,)


print("1. 获取字根词典")
字根词典 = {}
with open("data/字根码表.csv", "r", encoding="utf8") as f:
	for 字根项 in f:
		字根项_m = re.match(r"(.)\t([A-Za-z]+)\t([A-Za-z]*)\t.*\n", 字根项)
		if 字根项_m:
			字根词典[字根项_m.group(1)] = {"code": 字根项_m.group(2), "扩展特设码": 字根项_m.group(3)}
print(f"共获取{len(字根词典)}个字根\n")

print("2. 获取单字拆分与词频")
单字词典 = pd.read_csv("data/单字表.csv", sep="\t", encoding="utf8")
单字词典 = 单字词典.set_index("单字", drop=False)
print(单字词典.head(5))
print(单字词典.shape)
print()

print("3. 获取特设码")
短特设码词典 = {}
长特设码词典 = {}
with open("data/特设码.csv", "r", encoding="utf8") as f:
	for 特设码项 in f:
		特设码项_m = re.match(r"(.*)\t([A-Za-z]+)\t(.*)\n", 特设码项)
		if 特设码项_m:
			if len(特设码项_m.group(2)) == 1:
				短特设码词典[特设码项_m.group(1)] = 特设码项_m.group(2)
			else:
				长特设码词典[特设码项_m.group(1)] = 特设码项_m.group(2)
print(f"共获取{len(短特设码词典)}个短特设码，{len(长特设码词典)}个长特设码\n")


print("4. 生成全息码、常用码")
已使用的全息码集 = set(())
已使用的常用码集 = set(())

全息码_list = []
全主码_list = []
常用码_list = []

words = 单字词典["单字"].tolist()
splits = 单字词典["拆分"].tolist()

for i, (单字, 拆分) in enumerate(zip(words, splits)):
	if i % 5000 == 0:
		print(f"{i} {单字} {拆分}")
	字根数 = len(拆分)
	全息码 = ""
	全主码 = ""
	if 字根数 == 1:  # 单字根字
		字根 = 字根词典[拆分]
		全息码 = 字根["code"]  # 字根码
		全主码 = 全息码[0]
	else:  # 多字根字
		for 字根 in 拆分:
			全息码 += 字根词典[字根]["code"][:2]  # 全息码：依次取每个字根的主码和该字根第一个小码
			全主码 += 字根词典[字根]["code"][0]
	已使用的全息码集.add(全息码.lower())
	全息码_list.append(全息码)
	全主码_list.append(全主码)

	常用码 = ""
	if 字根数 > 1:
		for 字根 in 拆分:
			常用码 += 字根词典[字根]["code"][0]  # 常用码：依次取每个字根的主码
		if 字根数 < 5:
			常用码 += 字根词典[拆分[-1]]["code"][1:2]  # 再取尾字根小码
			常用码 += 字根词典[拆分[0]]["code"][1:2]  # 再取首字根小码
		elif 字根数 == 5:
			末尾小码 = 字根词典[拆分[-1]]["code"][1:2]
			if 末尾小码 != "":
				常用码 += 末尾小码
			else:
				常用码 += 字根词典[拆分[0]]["code"][1:2]  # 再取首字根小码
		elif 字根数 > 5:
			常用码 += 字根词典[拆分[-1]]["code"][1:2]  # 再取尾字根小码
		已使用的常用码集.add(常用码.lower())
		添加已用编码(常用码)
	常用码_list.append(常用码)

单字词典["全息码"] = 全息码_list
单字词典["常用码"] = 常用码_list
单字词典["全主码"] = 全主码_list
print(单字词典.head(5))
print()

print("5. 生成特设码")
已使用的快速码集 = set(())

# 字根扩展特设码，这部分字不再生成快速码，但是字根扩展特设码参与查重
有扩展特设码的字根 = set(())
字根扩展特设码词典 = {}
for 字根, item in 字根词典.items():
	扩展特设码 = item["扩展特设码"]
	if 扩展特设码 is not None and 扩展特设码 != "":
		字根扩展特设码词典[字根] = 扩展特设码
		已使用的快速码集.add(扩展特设码.lower())
		添加已用编码(扩展特设码)
		有扩展特设码的字根.add(字根)

# 1码长特设码,同时也参与快速码生成和查重
for 单字, 短特设码 in 短特设码词典.items():
	已使用的快速码集.add(短特设码.lower())
	添加已用编码(短特设码)

# 其余码长特设码，这部分字不再生成快速码，但是参与查重
有长特设码的单字 = set(())
for 单字, 长特设码 in 长特设码词典.items():
	已使用的快速码集.add(长特设码.lower())
	添加已用编码(长特设码)
	有长特设码的单字.add(单字)

# 批量赋予短特设码与长特设码
单字词典["短特设码"] = [短特设码词典.get(w, "") for w in words]
单字词典["长特设码"] = [长特设码词典.get(w, 字根扩展特设码词典.get(w, "")) for w in words]
print(单字词典.head(5))
print()

print("6. 生成快速码")
单字词典 = 单字词典.rename(columns={"单字": "word"})
单字词典.sort_values(by=["编码权重", "word"], ascending=[False, True], inplace=True)

快速码_list = []
sorted_words = 单字词典["word"].tolist()
sorted_weights = 单字词典["编码权重"].tolist()
sorted_common = 单字词典["常用码"].tolist()

for i, (单字, 编码权重, 常用码) in enumerate(zip(sorted_words, sorted_weights, sorted_common)):
	if i % 5000 == 0:
		print(f"{i} {单字}")
	# 生僻字，已经有扩展码的单字根字，已经有长特设码的多字根字不参与快速码编码
	if 编码权重 < -999 or 单字 in 有扩展特设码的字根 or 单字 in 有长特设码的单字:
		快速码_list.append(None)
		continue
	快速码 = 常用码[:2]
	剩余常用码 = 常用码[2:]
	快速码生成成功 = False
	while len(剩余常用码) > 0:
		if 快速码.lower() not in 已使用的快速码集:
			已使用的快速码集.add(快速码.lower())
			添加已用编码(快速码)
			快速码_list.append(快速码)
			快速码生成成功 = True
			break
		快速码 += 剩余常用码[0]
		剩余常用码 = 剩余常用码[1:]
	if not 快速码生成成功:
		快速码_list.append(None)

单字词典["快速码"] = 快速码_list
print(单字词典.head(5))
print()


print("6+. 获取单字兼容拆分")
兼容拆分 = pd.read_csv("data/兼容拆分表.csv", sep="\t", encoding="utf8")
兼容拆分 = 兼容拆分.set_index("单字", drop=False)
print(兼容拆分.head(5))
print(兼容拆分.shape)
print()

print("6++. 生成兼容拆分码")
兼容全息码_list = []
兼容全主码_list = []
兼容码_list = []

for i, (单字, 拆分) in enumerate(zip(兼容拆分["单字"], 兼容拆分["拆分"])):
	if i % 5000 == 0:
		print(f"{i} {单字} {拆分}")
	字根数 = len(拆分)
	全息码 = ""
	全主码 = ""
	if 字根数 == 1:  # 单字根字
		字根 = 字根词典[拆分]
		全息码 = 字根["code"]  # 字根码
		全主码 = 全息码[0]
	else:  # 多字根字
		for 字根 in 拆分:
			全息码 += 字根词典[字根]["code"][:2]
			全主码 += 字根词典[字根]["code"][0]
	兼容全息码_list.append(全息码)
	兼容全主码_list.append(全主码)

	兼容码 = ""
	if 字根数 > 1:
		for 字根 in 拆分:
			兼容码 += 字根词典[字根]["code"][0]
		if 字根数 < 5:
			兼容码 += 字根词典[拆分[-1]]["code"][1:2]
			兼容码 += 字根词典[拆分[0]]["code"][1:2]
		elif 字根数 == 5:
			末尾小码 = 字根词典[拆分[-1]]["code"][1:2]
			if 末尾小码 != "":
				兼容码 += 末尾小码
			else:
				兼容码 += 字根词典[拆分[0]]["code"][1:2]
		elif 字根数 > 5:
			兼容码 += 字根词典[拆分[-1]]["code"][1:2]
	兼容码_list.append(兼容码)
	添加已用编码(兼容码)

兼容拆分["全息码"] = 兼容全息码_list
兼容拆分["全主码"] = 兼容全主码_list
兼容拆分["兼容码"] = 兼容码_list
print(兼容拆分.head(5))
print()

print("6++++.记录无重码位置")
# 使用前缀计数表 O(1) 替代字典树全量前缀 keys 列表搜索，消除超大循环瓶颈
已用编码前缀计数 = collections.Counter()
for code in 编码计数字典:
	for k in range(1, len(code) + 1):
		已用编码前缀计数[code[:k]] += 1

常用码无重位_list = []
for i, (单字, 常用码) in enumerate(zip(单字词典["word"], 单字词典["常用码"])):
	if i % 5000 == 0:
		print(f"{i} {单字}")
	常用码无重位 = -1
	full_code = 常用码.lower()
	c_val = 编码计数字典.get(full_code)
	if not (c_val and c_val[0] > 1):
		for pos in range(len(常用码), 0, -1):
			if 已用编码前缀计数[full_code[:pos]] > 1:
				break
			常用码无重位 = pos
	常用码无重位_list.append(常用码无重位)

单字词典["常用码无重位"] = 常用码无重位_list
print(单字词典.head(5))
print()

print("7.打印单字码表")
单字词典.to_csv(f"./{build_path}/单字词典.csv", encoding="utf8", index=None, sep="\t", lineterminator="\n")
tmp = []
for 单字, 词库权重, 拆分, 全息码, 常用码, 短特设码, 长特设码, 快速码 in zip(
	单字词典["word"],
	单字词典["词库权重"],
	单字词典["拆分"],
	单字词典["全息码"],
	单字词典["常用码"],
	单字词典["短特设码"],
	单字词典["长特设码"],
	单字词典["快速码"],
):
	词库权重 = math.ceil(词库权重)
	if 长特设码 is not None and 长特设码 != "":
		tmp.append([单字, 长特设码, 0, 词库权重])
	if 短特设码 is not None and 短特设码 != "":
		tmp.append([单字, 短特设码, 1, 词库权重])
	if 快速码 is not None and 快速码 != "" and 快速码 != 短特设码:
		tmp.append([单字, 快速码, 2, 词库权重])
	if 常用码 is not None and 常用码 != "" and 常用码 != 短特设码 and 常用码 != 快速码:
		tmp.append([单字, 常用码, 3, 词库权重])
	if len(拆分) == 1 and 全息码 is not None and 全息码 != "" and 全息码 != 短特设码 and 全息码 != 快速码 and 全息码 != 常用码:
		tmp.append([单字, 全息码, 4, 词库权重])

兼容拆分.to_csv(f"./{build_path}/兼容拆分.csv", encoding="utf8", index=None, sep="\t", lineterminator="\n")
for 单字, 词库权重, 拆分, 兼容码 in zip(
	兼容拆分["单字"],
	兼容拆分["词库权重"],
	兼容拆分["拆分"],
	兼容拆分["兼容码"],
):
	词库权重 = math.ceil(词库权重)
	tmp.append([单字, 兼容码, 5, 词库权重])

码表 = pd.DataFrame(columns=["单字", "编码", "编码类别", "词库权重"], data=tmp)
码表["统一小写编码"] = 码表["编码"].str.lower()
码表.sort_values(by=["统一小写编码", "词库权重", "编码类别", "单字"], ascending=[True, False, True, True], inplace=True)
单字码表路径 = f"./{build_path}/ShanRenMaLTS.words.dict.yaml"
旧码表内容 = None  # 不包含文件头
旧码表全文 = None
if os.path.isfile(单字码表路径):
	with open(单字码表路径, "r", encoding="utf8") as f:
		旧码表全文 = f.read()
		idx = 旧码表全文.find("\n...\n")
		if idx != -1:
			旧码表内容 = 旧码表全文[idx + 5 :]

新码表内容 = 码表.to_csv(index=None, header=False, sep="\t", columns=["单字", "统一小写编码", "词库权重"], lineterminator="\n")

timenow = datetime.now(UTC8).strftime("%Y-%m-%d %H:%M:%S")

if 旧码表内容 == 新码表内容:
	print(f"{单字码表路径} 新旧码表内容相同，不需要更新")
	if 旧码表全文 is not None:
		with open(单字码表路径, "w", encoding="utf8") as f:
			f.write(旧码表全文)
else:
	码表文件头 = f'# 山人码LTS单字码表\n# encoding: utf-8\n---\nname: ShanRenMaLTS.words\nversion: "{timenow}"\nsort: by_weight\nuse_preset_vocabulary: false\ncolumns:\n  - text #字词\n  - code #编码\n  - weight #权重\n...\n'
	with open(单字码表路径, "w", encoding="utf8") as f:
		f.write(码表文件头)
		f.write(新码表内容)


print("8. 生成词组码表")
table码表构词码词典 = {}
script码表构词码词典 = {}
for 单字, 常用码, 全息码, 长特设码 in zip(
	单字词典["word"],
	单字词典["常用码"],
	单字词典["全息码"],
	单字词典["长特设码"],
):
	script码表构词码 = []
	常用码_lower = 常用码.lower()
	长特设码_lower = 长特设码.lower()
	全息码_lower = 全息码.lower()
	if not 常用码_lower.startswith(长特设码_lower):
		script码表构词码.append(长特设码)
	if 常用码 != "" and 常用码 is not None:
		script码表构词码.append(常用码)
	elif not 长特设码_lower.startswith(全息码_lower):
		script码表构词码.append(全息码)
	script码表构词码词典[单字] = script码表构词码

# 映射英文字母及符号
for letter in "QWERTYUIOPASDFGHJKLZXCVBNM":
	script码表构词码词典[letter] = [letter]
	script码表构词码词典[letter.lower()] = [letter]

for symbol in ["＋", "+", "/", "-", ".", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "#", "－", ":", " ", "　", "_", '"', "—"]:
	script码表构词码词典[symbol] = ["V"]
script码表构词码词典["ノ"] = ["PI"]


def 生成词组所有编码(词组):
	char_codes = [script码表构词码词典.get(c) for c in 词组]
	if any(codes is None for codes in char_codes):
		return []

	# 与旧生成编码逻辑严格一致的展开顺序，迭代列表推导替代低效递归
	current = [""]
	for codes in char_codes:
		current = [prefix + c + " " for c in codes for prefix in current]

	if len(词组) > 5:
		tail_codes = script码表构词码词典.get(词组[-1])
		if tail_codes:
			prefix4_codes = [script码表构词码词典.get(c) for c in 词组[:4]]
			if not any(codes is None for codes in prefix4_codes):
				abbr_curr = [""]
				for codes in prefix4_codes:
					abbr_curr = [prefix + c + " " for c in codes for prefix in abbr_curr]
				abbr = [prefix + tail for tail in tail_codes for prefix in abbr_curr]
				current.extend(abbr)

	return [c[:-1].lower() if c.endswith(" ") else c.lower() for c in current if len(c) > 0]


def 生成词库编码(词库文件, 码表文件, 写入方式):
	lines_out = []
	cnt = 0
	print(f"读取 {词库文件}")
	with open(词库文件, "r", encoding="utf8") as f:
		for line in f:
			line = line.rstrip("\r\n")
			if not line:
				continue
			parts = line.split("\t")
			词组 = parts[0]
			if not 词组:
				continue
			词组权重_raw = parts[1] if len(parts) > 1 else ""
			if not 词组权重_raw:
				词组权重 = 9100000
			else:
				词组权重 = math.ceil(float(词组权重_raw))

			if cnt % 50000 == 0:
				print(cnt, 词组)
			cnt += 1

			词组编码列表 = 生成词组所有编码(词组)
			for 词组编码 in 词组编码列表:
				lines_out.append(f"{词组}\t{词组编码}\t{词组权重}\n")

	return "".join(lines_out)


def 生成并写入(词库路径, 码表路径, 码表名):
	print(f"将 {词库路径} 生成为 {码表路径}")
	新码表内容 = 生成词库编码(词库路径, 码表路径, "w+")
	旧码表内容 = None  # 不包含文件头
	if os.path.isfile(码表路径):
		with open(码表路径, "r", encoding="utf8") as f:
			旧码表全文 = f.read()
			idx = 旧码表全文.find("\n...\n")
			if idx != -1:
				旧码表内容 = 旧码表全文[idx + 5 :]
		if 旧码表内容 == 新码表内容:
			print(f"{码表名} 新旧码表内容相同，不需要更新")
			return
	timenow = datetime.now(UTC8).strftime("%Y-%m-%d %H:%M:%S")
	码表文件头 = f'# 山人码LTS词库码表\n# encoding: utf-8\n---\nname: {码表名}\nversion: "{timenow}"\nsort: by_weight\nuse_preset_vocabulary: false\ncolumns:\n  - text #字词\n  - code #编码\n  - weight #权重\n...\n'
	with open(码表路径, "w", encoding="utf8") as f:
		f.write(码表文件头)
		f.write(新码表内容)
	print(f"{码表名} 已写入到 {码表路径}")


生成并写入("./data/反查词库.csv", f"./{build_path}/ShanRenMaLTS.reverse.dict.yaml", "ShanRenMaLTS.reverse")
生成并写入("./data/核心词库.csv", f"./{build_path}/ShanRenMaLTS.phrases_CORE.dict.yaml", "ShanRenMaLTS.phrases_CORE")
生成并写入("./data/扩展词库0.csv", f"./{build_path}/ShanRenMaLTS.phrases_EXT01.dict.yaml", "ShanRenMaLTS.phrases_EXT01")
生成并写入("./data/扩展词库1.csv", f"./{build_path}/ShanRenMaLTS.phrases_EXT02.dict.yaml", "ShanRenMaLTS.phrases_EXT02")
生成并写入("./data/扩展词库2.csv", f"./{build_path}/ShanRenMaLTS.phrases_EXT03.dict.yaml", "ShanRenMaLTS.phrases_EXT03")
生成并写入("./data/扩展词库3.csv", f"./{build_path}/ShanRenMaLTS.phrases_EXT04.dict.yaml", "ShanRenMaLTS.phrases_EXT04")
生成并写入("./data/扩展词库4.csv", f"./{build_path}/ShanRenMaLTS.phrases_EXT05.dict.yaml", "ShanRenMaLTS.phrases_EXT05")
生成并写入("./data/扩展词库5.csv", f"./{build_path}/ShanRenMaLTS.phrases_EXT06.dict.yaml", "ShanRenMaLTS.phrases_EXT06")
