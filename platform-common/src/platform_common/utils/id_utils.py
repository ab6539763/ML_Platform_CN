"""ID 生成工具。"""

import uuid


def generate_trace_id() -> str:
    """生成链路追踪 ID。"""
    return str(uuid.uuid4())
