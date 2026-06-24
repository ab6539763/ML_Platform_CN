"""通用工具函数。"""

from platform_common.utils.datetime_utils import utc_now
from platform_common.utils.id_utils import generate_trace_id

__all__ = ["generate_trace_id", "utc_now"]
