import time
from uiautomator2 import Device # type: ignore

from src.configs.parser_config import ParserConfig


class YoutubeApp:
    """Класс для управления приложением YouTube через uiautomator2."""
    
    PACKAGE_NAME: str = "com.google.android.youtube"
    MAIN_ACTIVITY: str = "com.google.android.apps.youtube.app.watchwhile.WatchWhileActivity"
    
    def __init__(self, device: Device) -> None:
        """Инициализирует управление приложением YouTube.
        
        Args:
            device: Экземпляр устройства uiautomator2
        """
        
        self.device = device

    def start(self, wait: bool = True, timeout: float = 10.0) -> None:
        """Запускает приложение YouTube.
        
        Args:
            wait: Ожидать полной загрузки приложения
        """
        
        self.device.app_start(
            package_name=self.PACKAGE_NAME,
            activity=self.MAIN_ACTIVITY,
            wait=wait,
            stop=True
        )
        
        if wait:
            self.device.wait_activity(self.MAIN_ACTIVITY, timeout=timeout)

    def close(self, attempt: int = 6) -> None:
        """Закрывает приложение YouTube."""
        for _ in range(attempt):
            if "launcher" not in self.device.info.get("currentPackageName"):
                self.device.app_stop(package_name=self.PACKAGE_NAME)
            else:
                time.sleep(ParserConfig.action_timeout)

    def open_link(self, link: str, wait: bool = True, timeout: float = 10.0) -> None:
        """Открывает ссылку YouTube в приложении.
        
        Args:
            link: Ссылка YouTube для открытия
            wait: Ожидать загрузки контента
            timeout: Таймаут ожидания загрузки (секунды)
        """
        
        if not link.startswith(('http://', 'https://')):
            link = f"https://{link}"
        
        self.device.shell(f'am start -a android.intent.action.VIEW -d "{link}"')
        
        if wait:
            # Ждем загрузки контента
            self.device.sleep(timeout)
