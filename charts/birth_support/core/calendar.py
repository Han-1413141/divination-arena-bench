"""只使用随包锁定的古历换算；没有网络与安装步骤。"""
from datetime import datetime, timedelta
from pathlib import Path
from functools import lru_cache
import hashlib, sys

@lru_cache(maxsize=1)
def solar_class():
    path = Path(__file__).resolve().parents[1] / "vendor" / "lunar_python_1_4_8.zip"
    if hashlib.sha256(path.read_bytes()).hexdigest() != "52f5a0e93d689bf026a92168f36cb8d2b98ea9eeb5d41ce3cf559ea1d7452f6a":
        raise ValueError("历算包摘要不符")
    if "lunar_python" in sys.modules:
        existing = getattr(sys.modules["lunar_python"], "__file__", "") or ""
        if not existing.startswith(str(path)):
            raise ValueError("当前进程已导入其他历算库，请从本包独立 CLI 启动")
    sys.path.insert(0, str(path))
    from lunar_python import Solar
    return Solar

def civil_calendar(clock):
    if not isinstance(clock, str) or 'T' not in clock:
        raise ValueError("civil_time须为带+08:00的日期及时分秒")
    local = datetime.fromisoformat(clock)
    if local.utcoffset() != timedelta(hours=8) or not 1901 <= local.year <= 2099:
        raise ValueError("此历算版本支持1901–2099年的UTC+08:00标准时，未换算地方真太阳时")
    Solar = solar_class()
    lunar = Solar.fromYmdHms(local.year, local.month, local.day, local.hour, local.minute, local.second).getLunar()
    prev_term = lunar.getPrevJieQi(False)
    return {"civil_time":clock, "time_basis":"UTC+08:00标准时，干支日23时换日，节气按交节时刻",
            "ganzhi":[lunar.getYearInGanZhiExact(), lunar.getMonthInGanZhiExact(),
                      lunar.getDayInGanZhiExact(), lunar.getTimeInGanZhi()],
            "lunar_year_branch":lunar.getYearZhi(), "lunar_month":lunar.getMonth(),
            "lunar_day":lunar.getDay(), "term":prev_term.getName(),
            "term_began":prev_term.getSolar().toYmdHms()}
