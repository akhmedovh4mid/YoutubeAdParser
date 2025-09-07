from PIL.Image import Image
from dataclasses import dataclass


@dataclass
class AdParseResult:
    """Результат парсинга рекламного объявления
    
    Attributes:
        url: URL рекламного объявления
        text: Текст рекламного объявления
        image: Изображение рекламного объявления
    """
    
    url: str
    text: str
    image: Image
