import unittest

from router import decide_strategy


# 路由测试用例
# 每条数据由用户问题和预期路由组成

ROUTE_CASES = [
    # 基础问候
    ("你好，今天辛苦啦", "Direct"),
    ("你是谁？", "Direct"),
    ("谢谢！", "Direct"),

    # 基础制度问题
    ("你好，异地出差怎么报销？", "Single"),
    ("公司有餐补制度吗？", "Single"),
    ("入职满一年有几天年假？", "Single"),

    # 范围外问题
    ("帮我写一个 Python 贪吃蛇游戏", "Refuse"),
    ("教我做红烧肉", "Refuse"),

    # 边界问题
    ("公司允许居家上班吗？", "Single"),
    ("我每个月能领多少饭补？", "Single"),
    ("你好，请问病假需要什么证明？", "Single"),
    ("你好，帮我写一首诗", "Refuse"),
    ("公司电脑坏了应该找谁？", "Single"),
    ("帮我写一篇关于出差的作文", "Refuse"),
]


class RouterTests(unittest.TestCase):

    def test_route_cases(self):

        # 遍历每一条测试用例
        for question, expected in ROUTE_CASES:

            # 将每个问题作为独立的子测试
            with self.subTest(question=question):

                # 调用真实的路由函数
                actual = decide_strategy(question)

                # 检查实际结果是否符合预期
                self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()