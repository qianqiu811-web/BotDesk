import unittest
from unittest.mock import patch

from plugins import botdesk_choose, botdesk_dice, botdesk_poll


class Context:
    def __init__(self, module):
        module.setup(self)

    def on_message(self):
        def decorate(handler):
            self.handler = handler
            return handler
        return decorate

    def text(self, event):
        return event["text"]

    def reply(self, event, answer):
        self.replies.append(answer)

    def run(self, text, *, account="a", group=1, voter=1):
        self.replies = []
        self.handler({"text": text, "_botdesk_account_id": account, "group_id": group,
                      "user_id": voter, "message_type": "group" if group else "private"})
        return self.replies[0] if self.replies else None


class PluginsTest(unittest.TestCase):
    def test_dice(self):
        ctx = Context(botdesk_dice)
        with patch.object(botdesk_dice.random, "randint", side_effect=(2, 3, 4)):
            self.assertIn("2 + 3 = 5", ctx.run("/骰子 2D6"))
            self.assertIn("1d6：4", ctx.run("/骰子"))
        self.assertIn("用法", ctx.run("/骰子 99d9"))
        self.assertIn("用法", ctx.run("/骰子 1d1"))
        self.assertIsNone(ctx.run("看看 /骰子"))

    def test_choose(self):
        ctx = Context(botdesk_choose)
        with patch.object(botdesk_choose.random, "choice", side_effect=lambda options: options[0]):
            self.assertEqual(ctx.run("/选择 米饭｜面条"), "这次选：米饭")
            self.assertIn("&#91;CQ:at,qq=all&#93;", ctx.run("/选择 [CQ:at,qq=all] | 面条"))
        self.assertIn("用法", ctx.run("/选择 米饭 | 米饭"))
        self.assertIn("用法", ctx.run("/选择 " + "|".join(map(str, range(13)))))
        self.assertIsNone(ctx.run("/选择器"))

    def test_poll_changes_vote_and_only_owner_can_end(self):
        ctx = Context(botdesk_poll)
        self.assertIn("已发起", ctx.run("/投票 发起 晚饭 | 米饭 | 面条"))
        self.assertIn("1. 米饭", ctx.run("/投票 1", voter=2))
        self.assertIn("2. 面条", ctx.run("/投票 2", voter=2))
        self.assertIn("米饭 · 0 票\n2. 面条 · 1 票", ctx.run("/投票 结果"))
        self.assertIn("只有发起人", ctx.run("/投票 结束", voter=2))
        self.assertIn("最终结果", ctx.run("/投票 结束"))
        self.assertIn("没有进行中", ctx.run("/投票 结果"))

    def test_poll_isolates_accounts_and_groups_and_expires(self):
        ctx = Context(botdesk_poll)
        with patch.object(botdesk_poll, "monotonic", return_value=10) as clock:
            self.assertIn("已发起", ctx.run("/投票 发起 晚饭 | 米饭 | 面条"))
            self.assertIn("没有进行中", ctx.run("/投票 1", account="b"))
            self.assertIn("没有进行中", ctx.run("/投票 1", group=2))
            self.assertIn("只用于群聊", ctx.run("/投票 1", group=None))
            self.assertIn("已发起", ctx.run("/投票 发起 明天 | 小雨 | 晴天", account="b"))
            self.assertIn("晚饭", ctx.run("/投票 结果", account="a"))
            clock.return_value += botdesk_poll.TTL
            self.assertIn("没有进行中", ctx.run("/投票 结果"))

    def test_poll_validates_options_and_escapes_user_text(self):
        ctx = Context(botdesk_poll)
        self.assertIn("用法", ctx.run("/投票 发起 A | X | X"))
        result = ctx.run("/投票 发起 [CQ:at,qq=all] | 咖啡 | 茶")
        self.assertIn("&#91;CQ:at,qq=all&#93;", result)
        self.assertIn("没有这个选项", ctx.run("/投票 8"))


if __name__ == "__main__":
    unittest.main()
