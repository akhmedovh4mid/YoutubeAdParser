from datetime import time
from dataclasses import dataclass


@dataclass
class ScheduleItem:
    """Элемент расписания с временным интервалом для региона.
    
    Attributes:
        region_name: Название региона
        start_time: Время начала интервала
        end_time: Время окончания интервала
    """
    
    region_name: str
    start_time: time
    end_time: time
