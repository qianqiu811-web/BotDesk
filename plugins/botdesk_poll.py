"""群投票：每个机器人、每个群独立，数据仅保留在内存。"""

from collections import Counter, OrderedDict
from time import monotonic

meta = {
    "name": "群投票",
    "version": "1.0.0",
    "author": "BotDesk 插件示例",
    "description": "/投票 发起、/投票 序号、/投票 结果、/投票 结束",
}

USAGE = "用法：/投票 发起 周末吃什么 | 米饭 | 面条；/投票 1；/投票 结果；/投票 结束"
TTL = 3600


def _text(value):
    """Escape user text before adding it to a OneBot CQ string."""
    return value.replace("&", "&amp;").replace("[", "&#91;").replace("]", "&#93;")


def setup(ctx):
    polls = OrderedDict()

    @ctx.on_message()
    def handle(event):
        words = ctx.text(event).split(maxsplit=1)
        if not words or words[0] != "/投票":
            return
        account = event.get("_botdesk_account_id") or event.get("self_id")
        group, voter = event.get("group_id"), event.get("user_id")
        if event.get("message_type") != "group" or not all((account, group, voter)):
            ctx.reply(event, "群投票只用于群聊。")
            return
        key = (str(account), str(group))
        voter = str(voter)
        command = words[1].split(maxsplit=1) if len(words) == 2 else []
        op = command[0] if command else ""
        now = monotonic()
        while polls and now - next(iter(polls.values()))["created"] >= TTL:
            polls.popitem(last=False)
        poll = polls.get(key)

        def show(poll, title):
            counts = Counter(poll["votes"].values())
            lines = [f"{i}. {_text(option)} · {counts[i]} 票" for i, option in enumerate(poll["options"], 1)]
            ctx.reply(event, "\n".join([f"{title}：{_text(poll['title'])}", *lines]))

        if op == "发起":
            if poll:
                ctx.reply(event, "此群已有进行中的投票，请先结束，或等它一小时后过期。")
                return
            raw = command[1] if len(command) == 2 else ""
            fields = [item.strip() for item in raw.replace("｜", "|").split("|", 9)]
            if (len(raw) > 500 or not 3 <= len(fields) <= 9
                    or not all(item and len(item) <= 50 and len(item.splitlines()) == 1 and "|" not in item for item in fields)
                    or len(set(fields[1:])) != len(fields) - 1):
                ctx.reply(event, USAGE)
                return
            if len(polls) >= 256:
                ctx.reply(event, "进行中的投票太多，请稍后再试。")
                return
            poll = {"owner": voter, "title": fields[0], "options": fields[1:], "votes": {}, "created": now}
            polls[key] = poll
            show(poll, "投票已发起（发送 /投票 序号）")
        elif len(command) != 1 or op not in ("结果", "结束", *"12345678"):
            ctx.reply(event, USAGE)
        elif not poll:
            ctx.reply(event, "此群目前没有进行中的投票。")
        elif op == "结果":
            show(poll, "当前结果")
        elif op == "结束":
            if voter != poll["owner"]:
                ctx.reply(event, "只有发起人可以结束投票。")
                return
            del polls[key]
            show(poll, "最终结果")
        else:
            choice = int(op)
            if choice > len(poll["options"]):
                ctx.reply(event, "没有这个选项，请用 /投票 结果 查看。")
            elif voter not in poll["votes"] and len(poll["votes"]) >= 2000:
                ctx.reply(event, "此投票已达到 2000 人上限。")
            else:
                poll["votes"][voter] = choice
                ctx.reply(event, f"已记录你的当前选择：{choice}. {_text(poll['options'][choice - 1])}")
