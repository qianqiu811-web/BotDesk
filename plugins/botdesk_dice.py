"""掷骰子：/骰子 或 /骰子 2d6。"""

import random
import re

meta = {
    "name": "掷骰子",
    "version": "1.0.0",
    "author": "BotDesk 插件示例",
    "description": "/骰子 或 /骰子 2d6",
}


def setup(ctx):
    @ctx.on_message()
    def handle(event):
        words = ctx.text(event).split(maxsplit=1)
        if not words or words[0] != "/骰子":
            return
        spec = words[1] if len(words) == 2 else "1d6"
        match = re.fullmatch(r"([0-9]{1,2})[dD]([0-9]{1,4})", spec)
        if match:
            count, sides = map(int, match.groups())
            if 1 <= count <= 10 and 2 <= sides <= 1000:
                rolls = [random.randint(1, sides) for _ in range(count)]
                ctx.reply(event, f"🎲 {count}d{sides}：{' + '.join(map(str, rolls))} = {sum(rolls)}")
                return
        ctx.reply(event, "用法：/骰子 2d6（1–10 颗骰子，每颗 2–1000 面）")
