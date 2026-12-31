from asyncio import sleep
from datetime import datetime, timedelta, timezone
from itertools import count

from nonebot import get_bots, get_driver, get_plugin_config, logger
from nonebot.adapters.onebot.v11 import Bot, OneBotV11AdapterException
from nonebot.plugin import PluginMetadata

from .config import Config

__plugin_meta__ = PluginMetadata(
    name="全球跨年祝福",
    description="在各时区迎来元旦零点时，向指定 QQ 群发送新年祝福。",
    usage="在 .env 中设置 NEWYEAR_ENABLE_GROUPS 为群号列表，重启后自动发送。默认关闭。",
    type="application",
    homepage="https://github.com/MovFish/nonebot-plugin-newyear",
    config=Config,
    supported_adapters={"~onebot.v11"},
)

_driver = get_driver()
_enabled_groups = get_plugin_config(Config).newyear_enable_groups
_numbers = (*"零一二三四五六七八九十", "十一", "十二", "十三", "十四")
_fractional_places = {
    13.75: "新西兰查塔姆群岛",
    10.5: "澳大利亚南澳州和新南威尔士州布罗肯希尔地区",
    9.5: "澳大利亚北领地",
    8.75: "澳大利亚尤克拉、科克尔比迪、马杜拉、蒙德拉比拉和边境村",
    6.5: "缅甸和澳属科科斯群岛",
    5.75: "尼泊尔",
    5.5: "印度和斯里兰卡",
    4.5: "阿富汗",
    3.5: "伊朗",
    -3.5: "加拿大纽芬兰岛和拉布拉多东南部",
    -9.5: "法属波利尼西亚马克萨斯群岛",
}
_offsets = sorted([*range(-12, 15), *_fractional_places], reverse=True)


def _zone_name(offset: float) -> str:
    if offset == 0:
        return "零时区"
    if offset % 1:
        return _fractional_places[offset]
    direction = "东" if offset > 0 else "西"
    return f"{direction}{_numbers[abs(int(offset))]}区"


async def _broadcast(message: str) -> None:
    sent: set[int] = set()
    for bot in tuple(get_bots().values()):
        if not isinstance(bot, Bot):
            continue
        try:
            groups = await bot.get_group_list()
        except OneBotV11AdapterException as error:
            logger.warning("机器人 {} 获取群列表失败：{}", bot.self_id, error)
            continue

        for group in groups:
            group_id = int(group["group_id"])
            if group_id in sent or (
                "all" not in _enabled_groups and group_id not in _enabled_groups
            ):
                continue
            try:
                await bot.send_group_msg(group_id=group_id, message=message)
            except OneBotV11AdapterException as error:
                logger.warning("向群 {} 发送跨年祝福失败：{}", group_id, error)
            else:
                sent.add(group_id)


async def _schedule() -> None:
    for year in count(datetime.now(timezone.utc).year):
        midnight = datetime(year, 1, 1, tzinfo=timezone.utc)
        for offset in _offsets:
            target = midnight - timedelta(hours=offset)
            now = datetime.now(timezone.utc)
            if target < now:
                continue
            while now < target:
                await sleep(min((target - now).total_seconds(), 3600))
                now = datetime.now(timezone.utc)
            await _broadcast(f"{_zone_name(offset)}的群友们新年快乐🎉🎉🎉")


@_driver.on_startup
async def _start() -> None:
    if _enabled_groups:
        _driver.task_group.start_soon(_schedule)
