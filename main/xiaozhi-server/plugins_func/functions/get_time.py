from datetime import datetime
import cnlunar
from plugins_func.register import register_function, ToolType, ActionResponse, Action

get_lunar_function_desc = {
    "type": "function",
    "function": {
        "name": "get_lunar",
        "description": (
            "Tra âm lịch và lịch vạn sự cho một ngày cụ thể. "
            "Người dùng có thể hỏi: ngày âm lịch, can chi, tiết khí, con giáp, cung hoàng đạo, bát tự, việc nên/kiêng... "
            "Nếu không nói rõ thì mặc định trả năm can chi và ngày âm lịch. "
            "Với câu hỏi đơn giản như 'hôm nay âm lịch ngày mấy', dùng luôn thông tin trong context, đừng gọi công cụ này."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Ngày cần tra, định dạng YYYY-MM-DD, ví dụ 2024-01-01. Bỏ trống thì dùng ngày hôm nay",
                },
                "query": {
                    "type": "string",
                    "description": "Nội dung cần tra, ví dụ ngày âm lịch, can chi, ngày lễ, tiết khí, con giáp, cung hoàng đạo, bát tự, việc nên/kiêng...",
                },
            },
            "required": [],
        },
    },
}


@register_function("get_lunar", get_lunar_function_desc, ToolType.WAIT)
def get_lunar(date=None, query=None):
    """
    用于获取当前的阴历/农历，和天干地支、节气、生肖、星座、八字、宜忌等黄历信息
    """
    from core.utils.cache.manager import cache_manager, CacheType

    # 如果提供了日期参数，则使用指定日期；否则使用当前日期
    if date:
        try:
            now = datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return ActionResponse(
                Action.REQLLM,
                f"Sai định dạng ngày, dùng YYYY-MM-DD, ví dụ: 2024-01-01",
                None,
            )
    else:
        now = datetime.now()

    current_date = now.strftime("%Y-%m-%d")

    # 如果 query 为 None，则使用默认文本
    if query is None:
        query = "mặc định: năm can chi và ngày âm lịch"

    # 尝试从缓存获取农历信息
    lunar_cache_key = f"lunar_info_{current_date}"
    cached_lunar_info = cache_manager.get(CacheType.LUNAR, lunar_cache_key)
    if cached_lunar_info:
        return ActionResponse(Action.REQLLM, cached_lunar_info, None)

    response_text = f"Dựa vào thông tin dưới đây (giá trị gốc tiếng Trung, hãy diễn đạt lại bằng tiếng Việt) để trả lời, tập trung vào: {query}\n"

    lunar = cnlunar.Lunar(now, godType="8char")
    response_text += (
        "Âm lịch:\n"
        "năm %s, %s %s\n" % (lunar.lunarYearCn, lunar.lunarMonthCn[:-1], lunar.lunarDayCn)
        + "Can chi: năm %s, tháng %s, ngày %s\n" % (lunar.year8Char, lunar.month8Char, lunar.day8Char)
        + "Con giáp: tuổi %s\n" % (lunar.chineseYearZodiac)
        + "Bát tự: %s\n"
        % (
            " ".join(
                [lunar.year8Char, lunar.month8Char, lunar.day8Char, lunar.twohour8Char]
            )
        )
        + "Ngày lễ hôm nay: %s\n"
        % (
            ",".join(
                filter(
                    None,
                    (
                        lunar.get_legalHolidays(),
                        lunar.get_otherHolidays(),
                        lunar.get_otherLunarHolidays(),
                    ),
                )
            )
        )
        + "Tiết khí hôm nay: %s\n" % (lunar.todaySolarTerms)
        + "Tiết khí kế tiếp: %s (năm %s, tháng %s, ngày %s)\n"
        % (
            lunar.nextSolarTerm,
            lunar.nextSolarTermYear,
            lunar.nextSolarTermDate[0],
            lunar.nextSolarTermDate[1],
        )
        + "Bảng tiết khí năm nay: %s\n"
        % (
            ", ".join(
                [
                    f"{term}({date[1]}/{date[0]})"
                    for term, date in lunar.thisYearSolarTermsDic.items()
                ]
            )
        )
        + "Xung sát con giáp: %s\n" % (lunar.chineseZodiacClash)
        + "Cung hoàng đạo: %s\n" % (lunar.starZodiac)
        + "Nạp âm: %s\n" % lunar.get_nayin()
        + "Bành Tổ bách kỵ: %s\n" % (lunar.get_pengTaboo(delimit=", "))
        + "Trực: %s\n" % lunar.get_today12DayOfficer()[0]
        + "Thần trực: %s(%s)\n"
        % (lunar.get_today12DayOfficer()[1], lunar.get_today12DayOfficer()[2])
        + "Nhị thập bát tú: %s\n" % lunar.get_the28Stars()
        + "Hướng cát thần: %s\n" % " ".join(lunar.get_luckyGodsDirection())
        + "Thai thần hôm nay: %s\n" % lunar.get_fetalGod()
        + "Nên: %s\n" % "、".join(lunar.goodThing[:10])
        + "Kiêng: %s\n" % "、".join(lunar.badThing[:10])
        + "(Mặc định chỉ nói năm can chi và ngày âm lịch; chỉ nói việc nên/kiêng khi được hỏi)"
    )

    # 缓存农历信息
    cache_manager.set(CacheType.LUNAR, lunar_cache_key, response_text)

    return ActionResponse(Action.REQLLM, response_text, None)
