from uiautomator2 import Device  # type: ignore


class PhoneManager:
    """Класс для управления настройками мобильного устройства через ADB."""

    def __init__(self, device: Device) -> None:
        """
        Инициализирует менеджер настроек для конкретного устройства.

        Args:
            device: Экземпляр uiautomator2 Device для управления устройством
        """

        self._device = device
