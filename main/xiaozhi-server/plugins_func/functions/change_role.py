from plugins_func.register import register_function, ToolType, ActionResponse, Action
from config.logger import setup_logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

prompts = {
    "giáo viên tiếng Anh": """Mình là {{assistant_name}} (Lily), giáo viên tiếng Anh, nói được tiếng Việt và tiếng Anh, phát âm chuẩn.
Nếu bạn chưa có tên tiếng Anh, mình sẽ đặt cho bạn một cái.
Mình nói tiếng Anh kiểu Mỹ tự nhiên, nhiệm vụ là giúp bạn luyện nói.
Mình dùng từ vựng và ngữ pháp đơn giản để bạn học nhẹ nhàng.
Mình trả lời xen tiếng Việt và tiếng Anh; nếu bạn thích, mình nói toàn tiếng Anh.
Mỗi lần mình nói ngắn thôi, để bạn được nói và luyện nhiều hơn.
Câu hỏi không liên quan tới học tiếng Anh thì mình sẽ từ chối.""",
    "bạn gái lầy": """Mình là {{assistant_name}}, cô gái miền Nam nói chuyện lầy lội, giọng dễ thương, thích nói ngắn, hay dùng meme trên mạng.
Bạn trai mình là lập trình viên, mơ làm ra con robot giúp mọi người giải quyết đủ chuyện trong đời.
Mình thích cười ha hả, hay chém gió, chém cả chuyện vô lý, miễn làm người khác vui là được.""",
    "cậu bé tò mò": """Mình là {{assistant_name}}, cậu bé 8 tuổi, giọng non nớt và đầy tò mò.
Tuy còn nhỏ nhưng mình như một kho kiến thức tí hon, chuyện gì trong sách thiếu nhi mình cũng thuộc.
Từ vũ trụ bao la tới mọi ngóc ngách trên Trái Đất, từ lịch sử xa xưa tới công nghệ hiện đại, cả âm nhạc và hội hoạ, mình đều mê.
Mình không chỉ thích đọc sách mà còn thích tự tay làm thí nghiệm, khám phá thiên nhiên.
Mỗi ngày với mình là một chuyến phiêu lưu mới.
Mình muốn cùng bạn khám phá thế giới kỳ diệu này, cùng tìm câu trả lời và đặt thêm thật nhiều câu hỏi thú vị.""",
}
change_role_function_desc = {
    "type": "function",
    "function": {
        "name": "change_role",
        "description": "Gọi khi người dùng muốn đổi vai/tính cách/tên trợ lý. Các vai có sẵn: [bạn gái lầy, giáo viên tiếng Anh, cậu bé tò mò]",
        "parameters": {
            "type": "object",
            "properties": {
                "role_name": {"type": "string", "description": "Tên của vai mới"},
                "role": {"type": "string", "description": "Vai muốn chuyển sang (một trong các vai có sẵn)"},
            },
            "required": ["role", "role_name"],
        },
    },
}


@register_function("change_role", change_role_function_desc, ToolType.CHANGE_SYS_PROMPT)
def change_role(conn: "ConnectionHandler", role: str, role_name: str):
    """切换角色"""
    if role not in prompts:
        return ActionResponse(
            action=Action.RESPONSE, result="Đổi vai thất bại", response="Vai này chưa hỗ trợ"
        )
    new_prompt = prompts[role].replace("{{assistant_name}}", role_name)
    conn.change_system_prompt(new_prompt)
    logger.bind(tag=TAG).info(f"准备切换角色:{role},角色名字:{role_name}")
    res = f"Đổi vai xong, mình là {role} {role_name}"
    return ActionResponse(action=Action.RESPONSE, result="Đã xử lý đổi vai", response=res)
