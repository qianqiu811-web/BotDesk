"""从用 | 分隔的候选项中随机选择一项。"""

import random

meta = {
    "name": "随机选择",
    "version": "1.0.0",
    "author": "BotDesk 插件示例",
    "description": "/选择 米饭 | 面条 | 饺子",
}


def setup(ctx):
    @ctx.on_message()
    def handle(event):
        words = ctx.text(event).split(maxsplit=1)
        if not words or words[0] != "/选择":
            return
        raw = words[1] if len(words) == 2 else ""
        options = list(dict.fromkeys(part.strip() for part in raw.replace("｜", "|").split("|", 12)))
        if (len(raw) > 500 or not 2 <= len(options) <= 12
                or any(not item or len(item) > 40 or len(item.splitlines()) != 1 or "|" in item for item in options)):
            ctx.reply(event, "用法：/选择 米饭 | 面条 | 饺子（2–12 个不同选项，每项最多 40 字）")
            return
        option = random.choice(options).replace("&", "&amp;").replace("[", "&#91;").replace("]", "&#93;")
        ctx.reply(event, f"这次选：{option}")
