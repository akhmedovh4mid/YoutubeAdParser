from typing import Tuple
from dataclasses import dataclass


@dataclass(frozen=True)
class ParserConfig:
    """Конфигурация парсера с настройками таймаутов и параметров работы."""

    # Количество прокруток и лимиты
    offset: int = 25
    swipe_count: int = 9
    ad_swipe_count: int = 10
    max_swipe_count: int = 100
    max_consecutive_ads: int = 3
    screenshot_similarity_threshold: int = 60

    # Таймауты ожидания (в секундах)
    timeout: int = 7
    ad_wait_timeout: float = 5
    action_timeout: float = 0.25
    video_load_timeout: float = 1
    player_hide_timeout: float = 5
    node_spawn_timeout: float = 2.5

    # Длительности операций (в секундах)
    hidden_ad_duration: float = 0.1
    next_content_swipe_duration: float = 0.5
    half_content_swipe_duration: float = 0.5
    reposition_content_swipe_duration: float = 0.5

    suitable_structures: Tuple[Tuple[int, int]] = (
        (7, 3),
        (7, 4),
        (8, 3),
        (8, 4),
        (17, 8),
        (18, 7),
        (18, 8),
        (18, 9),
    )

    def __post_init__(self) -> None:
        """Валидация конфигурационных параметров."""

        self._validate_positive_values()
        self._validate_threshold_range()

    def _validate_positive_values(self) -> None:
        """Проверяет, что числовые значения положительные."""

        positive_fields = [
            "offset",
            "action_timeout",
            "max_swipe_count",
            "ad_wait_timeout",
            "video_load_timeout",
            "node_spawn_timeout",
            "hidden_ad_duration",
            "player_hide_timeout",
            "suitable_structures",
            "max_consecutive_ads",
            "next_content_swipe_duration",
            "half_content_swipe_duration",
            "reposition_content_swipe_duration",
        ]

        for field in positive_fields:
            value = getattr(self, field)
            if value <= 0:
                raise ValueError(
                    f"Поле {field} должно быть положительным числом, получено: {value}"
                )

    def _validate_threshold_range(self) -> None:
        """Проверяет, что порог схожести скриншотов в допустимом диапазоне."""

        if not (0 <= self.screenshot_similarity_threshold <= 100):
            raise ValueError(
                f"Порог схожести скриншотов должен быть между 0 и 100, "
                f"получено: {self.screenshot_similarity_threshold}"
            )
