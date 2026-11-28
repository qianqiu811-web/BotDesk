"""QQ 好友点赞：赞我、赞我👍🏻、/点赞。适配 BotDesk 2.2.8 的 OneBot 连接。"""

import re
import uuid
from datetime import date

from PySide6.QtCore import QObject, QTimer, Qt, Slot

meta = {
    "name": "好友点赞",
    "version": "1.0.0",
    "author": "BotDesk · QQ 334617587",
    "description": "回复「赞我👍🏻」触发好友赞，确认接口结果后回复；遵守每天 10 次上限",
}

LIKE_COUNT = 10
COMMAND = re.compile(r"(?:/)?(?:赞我|点赞我|给我点赞|给我点个赞|点赞)\s*(?:👍[\ufe0f🏻🏼🏽🏾🏿]?)?\s*[!！。]?")
STATE_KEY = "plugins.botdesk_like_daily"


class PendingLike(QObject):
    """Wait for only the matching response from the originating OneBot connection."""

    def __init__(self, ctx, client, event, qq):
        super().__init__(ctx._manager)
        self.ctx = ctx
        self.client = client
        self.source_event = dict(event)
        self.qq = qq
        self.echo = f"botdesk-like-{uuid.uuid4().hex}"
        self.done = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.timeout)
        client.action_result.connect(self.result, Qt.QueuedConnection)

    def start(self):
        self.timer.start(15000)
        if not self.client.send_action("send_like", {
            "user_id": int(self.source_event["user_id"]), "times": LIKE_COUNT,
        }, echo=self.echo):
            self.finish("点赞未发送：当前机器人已断开。")

    @Slot(dict)
    def result(self, payload):
        if self.done or payload.get("echo") != self.echo:
            return
        if payload.get("status") == "ok" and payload.get("retcode") == 0:
            self.finish(f"👍 点赞请求成功，已提交 {LIKE_COUNT} 个赞！实际到账以 QQ 显示为准。")
        else:
            self.finish("点赞未成功，可能已达每日上限、不是好友，或协议端不支持。")

    @Slot()
    def timeout(self):
        self.finish("点赞结果确认超时，实际结果请查看 QQ；今天不再重复提交。")

    def finish(self, message):
        if self.done:
            return
        self.done = True
        self.timer.stop()
        try:
            self.client.action_result.disconnect(self.result)
        except (RuntimeError, TypeError):
            pass
        manager = self.ctx._manager
        aid = self.source_event["_botdesk_account_id"]
        bot = manager.bot
        # Never switch to another bot or another logged-in QQ after a disconnect.
        if (bot._sessions.get(aid) is self.client and self.client.verified_qq == self.qq
                and bot.is_connected(aid) and not manager._is_disabled(self.ctx.key)):
            self.ctx.reply(self.source_event, message)
        self.deleteLater()


def setup(ctx):
    @ctx.on_message()
    def handle(event):
        if event.get("official") or not COMMAND.fullmatch(ctx.text(event).strip()):
            return
        aid = event.get("_botdesk_account_id")
        user = str(event.get("user_id") or "")
        if not aid or not user.isascii() or not user.isdecimal() or not 0 < int(user) < 2**64:
            return
        bot = ctx._manager.bot
        client = bot._sessions.get(aid)
        if not client or not bot.is_connected(aid):
            return
        qq = str(client.verified_qq)
        if not qq or user == qq:
            return
        # Enforce one daily request per actual bot QQ and requesting QQ, even across
        # different groups, plugin reloads and normal app restarts.
        today = date.today().isoformat()
        saved = ctx.config.get(STATE_KEY) or {}
        users = dict(saved.get("users") or {}) if isinstance(saved, dict) and saved.get("date") == today else {}
        key = f"{qq}:{user}"
        if key in users:
            ctx.reply(event, "👍 今天已经为你提交过点赞请求啦，明天再来吧！")
            return
        users[key] = True
        ctx.config.set(STATE_KEY, {"date": today, "users": users})
        PendingLike(ctx, client, event, qq).start()
