from datetime import datetime,timedelta
from pathlib import Path
import json

def _data(name):
    return json.loads((Path(__file__).resolve().parents[1] / 'data' / 'chenggu.json').read_bytes())

def _fields(inputs, required, optional=()):
    if not isinstance(inputs, dict) or not set(required).issubset(inputs) or set(inputs)-set(required)-set(optional):
        raise ValueError(f"字段不符，必需 {sorted(required)}，可选 {sorted(optional)}。")


def _number(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"应为 {lo} 至 {hi} 的整数。")
    return value


def _chenggu(inputs):
    table=_data('chenggu')
    if 'local_civil_datetime' in inputs:
        _fields(inputs,['local_civil_datetime'])
        from .calendar import solar_class
        Solar = solar_class()
        try:
            dt=datetime.fromisoformat(inputs['local_civil_datetime'])
        except (TypeError,ValueError) as ex:
            raise ValueError('须给明确带+08:00的民用日期、时间。') from ex
        if dt.utcoffset()!=timedelta(hours=8) or not 1901<=dt.year<=2099:
            raise ValueError('本版民用输入支持1901至2099年、明确东八区时刻，无真太阳时校正。')
        day=dt.date()+timedelta(days=int(dt.hour==23))
        lunar=Solar.fromYmd(day.year,day.month,day.day).getLunar()
        yr=lunar.getYearInGanZhi()
        m=abs(lunar.getMonth());d=lunar.getDay();leap=lunar.getMonth()<0
        branch='子丑寅卯辰巳午未申酉戌亥'[((dt.hour+1)//2)%12]
    else:
        _fields(inputs, ['lunar_year_ganzhi','lunar_month','lunar_day','is_leap_month','hour_branch'])
        yr=inputs['lunar_year_ganzhi'];m=_number(inputs['lunar_month'],1,12);d=_number(inputs['lunar_day'],1,30)
        leap=inputs['is_leap_month'];branch=inputs['hour_branch']
        if type(leap) is not bool: raise ValueError('is_leap_month 须为布尔值。')
    if not isinstance(yr,str) or yr not in table['year'] or not isinstance(branch,str) or branch not in table['hour']:
        raise ValueError('无效的农历年干支或时支。')
    effective_month = m+int(leap and d>15)
    if effective_month>12:raise ValueError('此版没有列出闰十二月下半月的跨年办法。')
    labels=dict(year=yr,month=str(effective_month),day=str(d),hour=branch)
    weights={part:table[part][value] for part,value in labels.items()}
    total=sum(weights.values())
    return dict(year_ganzhi=yr,lunar_month=m,lunar_day=d,is_leap_month=leap,effective_month=effective_month,hour_branch=branch,
                weights_qian=weights,total_qian=total,liang_and_qian=list(divmod(total,10)),
                edition='民间四表校录，jangviktor-web/nihaixia-app@6e9ab763；按农历新年换年、子初换日、闰月十五日后按下月。')
