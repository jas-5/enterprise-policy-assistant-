import re #正则表达式
# 企业制度相关的关键词
POLICY_KEYWORDS = (

    # 差旅与报销
    "报销", "报账", "出差", "差旅",
    "住宿", "交通", "飞机", "舱位",
    "公务出行", "费用申请",

    # 请假与考勤
    "年假", "病假", "请假", "休假",
    "考勤", "加班", "报备",

    # 薪资与福利
    "餐补", "饭补", "工资", "薪资",

    # 办公制度
    "制度", "审批", "远程办公",
    "居家办公", "居家上班",

    # 内部设备与维修咨询
    "公司电脑坏了", "电脑报修",
    "设备报修", "设备维修",
)
# 可以直接回答的日常问候
DIRECT_MESSAGES = {
    "你好",
    "您好",
    "早上好",
    "晚上好",
    "谢谢",
    "再见",
    "你是谁",
    "你能做什么",
    "你好今天辛苦啦",
}

# 明确超出业务范围的关键词
OUT_OF_SCOPE = (
    "写游戏",
    "贪吃蛇",
    "做菜",
    "红烧肉",
)

# 识别创作类请求
CREATIVE_PATTERNS = (
    r"写.*作文",
    r"写.*诗",
    r"写.*小说",
    r"写.*故事",
)

def decide_strategy(question: str) -> str:
    """根据用户问题选择处理策略。"""

    # 1. 清理首尾空格
    text = question.strip()

    # 2. 处理空输入
    if not text:
        return "Refuse"

    # 3. 判断是否命中范围外关键词
    if any(word in text for word in OUT_OF_SCOPE):
        return "Refuse"

    # 4. 使用正则表达式判断创作类请求
    if any(
        re.search(pattern, text)
        for pattern in CREATIVE_PATTERNS
    ):
        return "Refuse"

    # 5. 判断是否属于企业制度咨询
    if any(word in text for word in POLICY_KEYWORDS):
        return "Single"

    # 6. 去除标点和空格
    clean_text = text

    for char in "，。！？、,.!? ":
        clean_text = clean_text.replace(char, "")

    # 7. 判断是否为日常问候
    if clean_text in DIRECT_MESSAGES:
        return "Direct"

    # 8. 默认拒绝当前无法识别的问题
    return "Refuse"

if __name__ == "__main__":

    questions = [
        "你好，今天辛苦啦",
        "你好，异地出差怎么报销？",
        "公司有餐补制度吗？",
        "帮我写一个 Python 贪吃蛇游戏",
        "你是谁？",
        "入职满一年有几天年假？",
        "教我做红烧肉",
        "谢谢！",
        "公司允许居家上班吗？",
        "我每个月能领多少饭补？",
        "你好，请问病假需要什么证明？",
        "你好，帮我写一首诗",
        "公司电脑坏了应该找谁？",
        "帮我写一篇关于出差的作文",
    ]

    for question in questions:

        strategy = decide_strategy(question)

        print(f"{question} → {strategy}")