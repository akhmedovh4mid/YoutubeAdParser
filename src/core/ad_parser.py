import time
from typing import Optional
from uiautomator2 import Device

from src.configs.nodes import Nodes
from src.models.node_coords import NodeCoords
from src.utils.image_manager import ImageManager
from src.configs.node_selectors import Selectors
from src.configs.parser_config import ParserConfig
from src.core.content_handler import ContentHandler
from src.models.ad_parse_result import AdParseResult


class AdParser:
    """Парсер рекламных объявлений для извлечения URL, текста и изображений."""
    
    def __init__(self, device: Device) -> None:
        """
        Инициализация AdParser с экземпляром устройства.
        
        Args:
            device: Экземпляр устройства UIAutomator2 для взаимодействия с UI
        """
        self.device = device
        self.nodes = Nodes(device=self.device)
        self.content_handler = ContentHandler(device=self.device)

    def extract_ad_url(self) -> Optional[str]:
        """
        Извлечение URL из рекламного объявления.
        
        Returns:
            Optional[str]: URL рекламного объявления или None если не удалось извлечь
        """
        ad_block_node_children = self.content_handler.get_child_nodes(
            node=self.nodes.content_nodes.ad_block_node
        )
        if not ad_block_node_children:
            return None

        ad_block_node_children[0].click()

        try:
            self.nodes.chrome_nodes.action_button.click(
                timeout=ParserConfig.node_spawn_timeout
            )
        except:
            return None

        self.nodes.chrome_nodes.content_preview_text.wait(
            timeout=ParserConfig.node_spawn_timeout
        )

        url = self.nodes.chrome_nodes.content_preview_text.get_text()

        self.content_handler.navigate_back_to_watch_list()

        return url

    def extract_ad_text(self) -> str:
        """
        Извлечение текста из рекламного объявления.
        
        Returns:
            str: Текст рекламного объявления
        """
        content_desc = self.nodes.content_nodes.ad_block_node.info.get(
            "contentDescription"
        )
        text = "-".join(content_desc.split("-")[1:-1]).strip()
        text = text.replace("\n", " ")

        return text

    def parse_advertisement(self) -> Optional[AdParseResult]:
        """
        Парсинг рекламного объявления с извлечением всех данных.
        
        Returns:
            Optional[AdParseResult]: Результат парсинга или None если структура не подходит
        """
        # Проверка структуры рекламного блока
        view_count = self.nodes.content_nodes.ad_block_node.child(
            **Selectors.Class.view_group
        ).count
        image_count = self.nodes.content_nodes.ad_block_node.child(
            **Selectors.Class.image_view
        ).count

        if (view_count, image_count) not in ParserConfig.suitable_structures:
            return None

        # Получение дочерних элементов и координат
        ad_block_node_children = self.content_handler.get_child_nodes(
            node=self.nodes.content_nodes.ad_block_node
        )
        watch_list_coords = NodeCoords.from_node(
            node=self.nodes.content_nodes.watch_list_node
        )
        ad_block_coords = NodeCoords.from_node(
            node=self.nodes.content_nodes.ad_block_node
        )
        image_node_coords = NodeCoords.from_node(node=ad_block_node_children[0])

        # Создание скриншота текстового блока рекламы
        ad_text_block = self.content_handler.get_node_screenshot(
            ad_block_coords.bounds[0],
            image_node_coords.bounds[3],
            ad_block_coords.bounds[2],
            ad_block_coords.bounds[3],
        )

        # Репозиционирование контента если необходимо
        content_block_coords = self.content_handler.get_content_block_coordinates()
        if image_node_coords.bounds[1] <= content_block_coords.bounds[1]:
            self.content_handler.reposition_content(
                start_y=image_node_coords.bounds[3],
                end_y=watch_list_coords.bounds[3],
            )
            time.sleep(ParserConfig.action_timeout)
            
            ad_block_node_children = self.content_handler.get_child_nodes(
                node=self.nodes.content_nodes.ad_block_node
            )
            image_node_coords = NodeCoords.from_node(node=ad_block_node_children[0])

        # Создание скриншота изображения рекламы
        ad_image_block = self.content_handler.get_node_screenshot(
            *image_node_coords.bounds
        )

        # Извлечение текста и URL
        text = self.extract_ad_text()
        url = self.extract_ad_url()
        if url is None:
            return None

        # Комбинирование изображений
        image = ImageManager.combine_images_vertically(
            top_img=ad_image_block, bottom_img=ad_text_block
        )

        return AdParseResult(url=url, text=text, image=image)
