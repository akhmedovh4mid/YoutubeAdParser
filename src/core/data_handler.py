import time
import json
import datetime
import requests
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional

from src.models.schedule_item import ScheduleItem
from src.models.ad_parse_result import AdParseResult
from src.configs.config import SCHEDULE_FILE, API_FILE


class DataHandler:
    """Обработчик данных для сохранения и отправки рекламной информации."""
    
    def __init__(self, serial: str, save_dir: str = "results") -> None:
        """
        Инициализация обработчика данных.
        
        Args:
            serial: Серийный номер устройства
            save_dir: Директория для сохранения результатов
        """
        self.serial = serial
        self.save_dir = Path(save_dir) / self.serial
        
        self.api_url: Optional[str] = None
        self.api_key: Optional[str] = None
        self.schedule: List[ScheduleItem] = []
        
        self.load_api_config()
        self.load_schedule_config()
        
    @staticmethod
    def str_to_time(time_str: str) -> datetime.time:
        """
        Преобразует строку времени в объект datetime.time.
        
        Args:
            time_str: Строка времени в формате "HH:MM"
            
        Returns:
            datetime.time: Объект времени
        """
        hours, minutes = map(int, time_str.split(":"))
        return datetime.time(hour=hours, minute=minutes)

    def load_schedule_config(self) -> List[Optional[ScheduleItem]]:
        """Загружает конфигурацию расписания из файла."""
        if not SCHEDULE_FILE.exists():
            self.schedule = []
            return

        with SCHEDULE_FILE.open("r", encoding="utf-8") as f:
            config: Dict[str, Dict[str, Dict[str, str]]] = json.load(f)
        
        items_list: List[ScheduleItem] = []
        schedule_config = config.get(self.serial)

        if schedule_config:
            for region, time in schedule_config.items():
                items_list.append(
                    ScheduleItem(
                        region_name=region.lower(), 
                        start_time=self.str_to_time(time["start_time"]), 
                        end_time=self.str_to_time(time["end_time"])
                    )
                )
        self.schedule = items_list
    
    def load_api_config(self) -> Dict[str, str]:
        """Загружает конфигурацию API из файла."""
        if not API_FILE.exists():
            self.api_key = None
            self.api_url = None
            return
        
        with API_FILE.open("r", encoding="utf-8") as f:
            config: Dict[str, str] = json.load(f)
            
        self.api_key = config.get("api_key")
        self.api_url = config.get("api_url")
    
    def get_current_region(self) -> Optional[str]:
        """
        Определяет текущий регион based on schedule.
        
        Returns:
            Optional[str]: Название региона или None если вне расписания
        """
        now = datetime.datetime.now().time()

        for item in self.schedule:
            if item.start_time <= item.end_time:
                if item.start_time <= now <= item.end_time:
                    return item.region_name

            else:
                if now >= item.start_time or now <= item.end_time:
                    return item.region_name

        return None
    
    def _get_save_path(self) -> Path:
        """Определяет путь для сохранения based on текущего региона."""
        if not self.schedule:
            return self.save_dir.joinpath("all")
        
        region_name = self.get_current_region()
        return self.save_dir.joinpath(region_name if region_name else "all")
    
    def save_ad_info(self, ad_info: AdParseResult) -> None:
        """
        Сохраняет информацию о рекламе локально.
        
        Args:
            ad_info: Результат парсинга рекламы
        """
        self.save_dir.mkdir(parents=True, exist_ok=True)
        
        save_path = self._get_save_path()
        save_path.mkdir(parents=True, exist_ok=True)
        
        unique_name = str(int(time.time()))
        ad_save_folder = save_path.joinpath(unique_name)
        ad_save_folder.mkdir(parents=True, exist_ok=True)

        with ad_save_folder.joinpath("info.txt").open("w", encoding="utf-8") as file:
            file.write(f"URL: {ad_info.url}\n")
            file.write(f"Text: {ad_info.text}\n")
            file.write(f"Timestamp: {datetime.datetime.now()}\n")

        ad_info.image.save(ad_save_folder.joinpath("image.png"))

    def send_ad_info(self, ad_info: AdParseResult) -> bool:
        """
        Отправляет информацию о рекламе на сервер.
        
        Args:
            ad_info: Результат парсинга рекламы
            
        Returns:
            bool: Успех
        """
        if not self.api_url or not self.api_key:
            return False

        region_name = self.get_current_region()
        if not region_name:
            return False
        
        image_buffer = BytesIO()
        ad_info.image.save(
            image_buffer,
            format="WEBP",
            quality=75,
            optimize=True
        )
        image_buffer.seek(0)
        
        headers = {"X-API-KEY": self.api_key}
        files = {"image": ("image.webp", image_buffer, "image/webp")}
        data = {
            "device_id": self.serial,
            "country_iso": region_name.upper(),
            "url": ad_info.url,
            "title": ad_info.text
        }
        
        try:
            response = requests.post(
                url=self.api_url,
                headers=headers,
                files=files,
                data=data,
                timeout=30
            )
            
            response.raise_for_status()
            
            return True
            
        except requests.exceptions.RequestException as e:
            return False

        finally:
            image_buffer.close()
        
        
