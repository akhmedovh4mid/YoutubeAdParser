import time
from typing import List, Optional

from PIL.Image import Image
from uiautomator2 import Device, UiObject

from src.configs.nodes import Nodes
from src.models.node_coords import NodeCoords
from src.configs.parser_config import ParserConfig


class ContentHandler:
    """Обработчик контента для управления прокруткой и навигацией в приложении."""

    def __init__(self, device: Device) -> None:
        """
        Инициализация ContentHandler с экземпляром устройства.

        Args:
            device: Экземпляр устройства UIAutomator2 для взаимодействия с UI
        """
        self.device = device
        self.nodes = Nodes(device=self.device)

    def get_content_block_coordinates(self) -> NodeCoords:
        """
        Получение координат блока контента для прокрутки.

        Returns:
            NodeCoords: Координаты блока контента
        """
        watch_list_node_coords = NodeCoords.from_node(
            node=self.nodes.content_nodes.watch_list_node
        )
        if self.nodes.content_nodes.relative_container_node.exists:
            relative_container_node_coords = NodeCoords.from_node(
                node=self.nodes.content_nodes.relative_container_node
            )
            return NodeCoords(
                bounds=(
                    relative_container_node_coords.bounds[0],
                    relative_container_node_coords.bounds[3],
                    watch_list_node_coords.bounds[2],
                    watch_list_node_coords.bounds[3],
                ),
                center=(
                    relative_container_node_coords.center[0],
                    (
                        watch_list_node_coords.center[1]
                        + relative_container_node_coords.center[1]
                    )
                    // 2,
                ),
            )
        return watch_list_node_coords

    def swipe_to_next_content(self) -> None:
        """Прокрутка к следующему элементу контента."""
        coords = self.get_content_block_coordinates()
        self.device.swipe_points(
            points=[
                (coords.center[0], coords.bounds[3] - ParserConfig.offset),
                (coords.center[0], coords.bounds[1] + ParserConfig.offset),
            ],
            duration=ParserConfig.next_content_swipe_duration,
        )

    def swipe_half_content(self) -> None:
        """Прокрутка на половину высоты контента."""
        coords = self.get_content_block_coordinates()
        distance = (coords.bounds[3] - coords.bounds[1]) // 2
        self.device.swipe_points(
            points=[
                (coords.center[0], coords.bounds[3] - ParserConfig.offset),
                (coords.center[0], coords.bounds[3] - ParserConfig.offset - distance),
            ],
            duration=ParserConfig.half_content_swipe_duration,
        )

    def reposition_content(self, start_y: int, end_y: int) -> None:
        """
        Перемещение контента по вертикали.

        Args:
            start_y: Начальная координата Y для свайпа
            end_y: Конечная координата Y для свайпа
        """
        coords = self.get_content_block_coordinates()
        self.device.swipe_points(
            points=[(coords.center[0], start_y), (coords.center[0], end_y)],
            duration=ParserConfig.reposition_content_swipe_duration,
        )

    def get_child_nodes(self, node: UiObject) -> List[Optional[UiObject]]:
        """
        Получение всех дочерних элементов узла.

        Args:
            node: Родительский узел для поиска дочерних элементов

        Returns:
            List[Optional[UiObject]]: Список дочерних элементов
        """
        childrens = []

        for child_index in range(node.info["childCount"]):
            childrens.append(node.child(index=child_index)[0])

        return childrens

    def get_child_nodes_by_class(
        self, node: UiObject, class_name: str
    ) -> List[Optional[UiObject]]:
        """
        Получение дочерних элементов узла по классу.

        Args:
            node: Родительский узел для поиска
            class_name: Название класса для фильтрации

        Returns:
            List[Optional[UiObject]]: Список дочерних элементов указанного класса
        """
        childrens = []

        for child_index in range(node.info["childCount"]):
            child = node.child(index=child_index)[0]
            if child.info.get("className") == class_name:
                childrens.append(child)

        return childrens

    def get_node_screenshot(
        self, left: int, top: int, right: int, bottom: int
    ) -> Image:
        """
        Получение скриншота области контента.

        Args:
            left: Левая координата области
            top: Верхняя координата области
            right: Правая координата области
            bottom: Нижняя координата области

        Returns:
            Image: Скриншот указанной области
        """
        coords = self.get_content_block_coordinates()
        if coords.bounds[1] >= top:
            return self.device.screenshot().crop(
                box=(left, coords.bounds[1], right, bottom)
            )
        return self.device.screenshot().crop(box=(left, top, right, bottom))

    def navigate_back_to_watch_list(self, max_attempts: int = 5) -> None:
        """
        Навигация назад к списку просмотра.

        Args:
            max_attempts: Максимальное количество попыток навигации назад
        """
        for _ in range(max_attempts):
            if self.nodes.content_nodes.watch_list_node.exists:
                break
            self.device.press("back")
            time.sleep(ParserConfig.video_load_timeout)
