import numpy as np
from PIL import Image, ImageChops
from typing import Optional, Tuple
from PIL.Image import Image as PILImage


class ImageManager:
    """Утилиты для работы с изображениями: комбинирование и сравнение."""

    @staticmethod
    def combine_images_vertically(
        top_img: PILImage,
        bottom_img: PILImage,
        output_path: Optional[str] = None,
        background_color: Tuple[int, int, int] = (255, 255, 255),
    ) -> Optional[PILImage]:
        """Комбинирует два изображения вертикально с центрированием.

        Args:
            top_img: Верхнее изображение
            bottom_img: Нижнее изображение
            output_path: Путь для сохранения результата (если None - возвращает изображение)
            background_color: Цвет фона для областей без изображения

        Returns:
            Combined image if output_path is None, otherwise None

        Raises:
            ValueError: Если изображения имеют несовместимые режимы
        """

        # Проверка режимов изображений
        if top_img.mode not in ["RGB", "RGBA"] or bottom_img.mode not in [
            "RGB",
            "RGBA",
        ]:
            raise ValueError("Изображения должны быть в режиме RGB или RGBA")

        # Конвертируем в RGB если нужно
        if top_img.mode != "RGB":
            top_img = top_img.convert("RGB")
        if bottom_img.mode != "RGB":
            bottom_img = bottom_img.convert("RGB")

        width = max(top_img.width, bottom_img.width)
        height = top_img.height + bottom_img.height

        combined = Image.new("RGB", (width, height), background_color)

        # Центрируем верхнее изображение
        x_offset_top = (width - top_img.width) // 2
        combined.paste(top_img, (x_offset_top, 0))

        # Центрируем нижнее изображение
        x_offset_bottom = (width - bottom_img.width) // 2
        combined.paste(bottom_img, (x_offset_bottom, top_img.height))

        if output_path:
            combined.save(output_path)
            return None
        return combined

    @staticmethod
    def compare_images(image1: PILImage, image2: PILImage, tolerance: int = 5) -> float:
        """Сравнивает два изображения и возвращает процент схожести.

        Args:
            image1: Первое изображение для сравнения
            image2: Второе изображение для сравнения
            tolerance: Допустимое отклонение по каждому каналу RGB (0-255)

        Returns:
            Процент схожести изображений (0.0 - 100.0)

        Raises:
            ValueError: Если tolerance вне допустимого диапазона
        """

        if not (0 <= tolerance <= 255):
            raise ValueError("Допуск должен быть в диапазоне от 0 до 255")

        # Приводим изображения к одинаковому размеру и режиму
        if image1.size != image2.size:
            width = min(image1.width, image2.width)
            height = min(image1.height, image2.height)
            image1 = image1.resize((width, height), Image.Resampling.LANCZOS)
            image2 = image2.resize((width, height), Image.Resampling.LANCZOS)

        # Конвертируем в RGB для единообразия
        if image1.mode != "RGB":
            image1 = image1.convert("RGB")
        if image2.mode != "RGB":
            image2 = image2.convert("RGB")

        # Вычисляем разницу между изображениями
        diff = ImageChops.difference(image1, image2)
        diff_array = np.array(diff)

        # Считаем пиксели, где разница меньше или равна допуску
        similar_pixels = np.sum(np.all(diff_array <= tolerance, axis=2))
        total_pixels = diff_array.shape[0] * diff_array.shape[1]

        similarity_percent = (similar_pixels / total_pixels) * 100

        return round(similarity_percent, 2)

    @staticmethod
    def calculate_exact_similarity(image1: PILImage, image2: PILImage) -> float:
        """Вычисляет точную схожесть изображений (без допуска).

        Args:
            image1: Первое изображение
            image2: Второе изображение

        Returns:
            Процент идентичных пикселей (0.0 - 100.0)
        """

        return ImageManager.compare_images(image1, image2, tolerance=0)

    @staticmethod
    def are_images_identical(image1: PILImage, image2: PILImage) -> bool:
        """Проверяет, идентичны ли два изображения.

        Args:
            image1: Первое изображение
            image2: Второе изображение

        Returns:
            True если изображения идентичны, иначе False
        """

        similarity = ImageManager.calculate_exact_similarity(image1, image2)
        return similarity == 100.0
