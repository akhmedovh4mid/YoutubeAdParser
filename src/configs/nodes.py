from typing import Optional
from uiautomator2 import Device  # type: ignore

from src.configs.node_selectors import Selectors


class BaseNode:
    """Базовый класс для инициализации узлов интерфейса."""

    def __init__(self, device: Device) -> None:
        """
        Args:
            device: Экземпляр устройства uiautomator2 для поиска элементов
        """

        self.device = device
        self._init_nodes()

    def _init_nodes(self) -> None:
        """Инициализирует все узлы интерфейса. Должен быть переопределен в потомках."""

        raise NotImplementedError("Метод должен быть реализован в дочерних классах")


class MainNodes(BaseNode):
    """Основные узлы главного экрана приложения."""

    def _init_nodes(self) -> None:
        """Инициализирует основные узлы главного экрана."""

        self.main_node = self.device(**Selectors.Main.main_node)
        self.time_bar_node = self.main_node.child(**Selectors.Main.time_bar_node)
        self.video_player_node = self.main_node.child(
            **Selectors.Main.video_player_node
        )
        self.video_metadata_node = self.main_node.child(
            **Selectors.Main.video_metadata_node
        )
        self.engagement_panel_node = self.main_node.child(
            **Selectors.Main.engagement_panel_node
        )


class PlayerNodes(MainNodes):
    """Узлы видеоплеера."""

    def _init_nodes(self) -> None:
        """Инициализирует узлы видеоплеера."""

        super()._init_nodes()
        self.progress_bar = self.video_player_node.child(
            **Selectors.Player.progress_bar
        )
        self.control_button = self.video_player_node.child(
            **Selectors.Player.control_button
        )


class ContentNodes(MainNodes):
    """Узлы контента и метаданных видео."""

    def _init_nodes(self) -> None:
        """Инициализирует узлы контента видео."""

        super()._init_nodes()
        self.ad_block_node = self.video_metadata_node.child(
            **Selectors.Content.ad_block_node
        )
        self.watch_list_node = self.video_metadata_node.child(
            **Selectors.Content.watch_list_node
        )
        self.relative_container_node = self.video_metadata_node.child(
            **Selectors.Content.relative_container_node
        )


class AdNodes(MainNodes):
    """Узлы рекламных блоков."""

    def _init_nodes(self) -> None:
        """Инициализирует узлы рекламных блоков."""

        super()._init_nodes()
        self.close_button = self.engagement_panel_node.child(
            **Selectors.Ad.close_ad_button
        )
        self.header_panel_node = self.engagement_panel_node.child(
            **Selectors.Ad.header_panel_node
        )
        self.drag_handle_button = self.engagement_panel_node.child(
            **Selectors.Ad.drag_handle_button
        )


class ClassNodes(MainNodes):
    """Узлы для работы с классами элементов."""

    def _init_nodes(self) -> None:
        """Инициализирует узлы на основе классов элементов."""

        super()._init_nodes()
        self.relative_layouts = self.video_metadata_node.child(
            **Selectors.Class.relative_layout
        )


class ChromeNodes(BaseNode):
    """Узлы браузера Chrome."""

    def _init_nodes(self) -> None:
        """Инициализирует узлы браузера Chrome."""

        self.toolbar_node = self.device(**Selectors.Chrome.toolbar_node)
        self.action_button = self.toolbar_node.child(**Selectors.Chrome.action_button)
        self.content_preview_text = self.device(**Selectors.Chrome.content_preview_text)


class Nodes:
    """Фасадный класс для доступа ко всем узлам интерфейса."""

    _instance: Optional["Nodes"] = None
    _initialized: bool = False

    def __new__(cls, device: Device) -> "Nodes":
        """Реализация singleton паттерна.

        Args:
            device: Экземпляр устройства uiautomator2

        Returns:
            Единственный экземпляр класса Nodes
        """

        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._initialized = False
        return cls._instance

    def __init__(self, device: Device) -> None:
        """Инициализирует все узлы интерфейса.

        Args:
            device: Экземпляр устройства uiautomator2
        """

        if self._initialized:
            return

        self.device = device
        self._init_nodes()
        self._initialized = True

    def _init_nodes(self) -> None:
        """Инициализирует все группы узлов интерфейса."""

        self.ad_nodes = AdNodes(self.device)
        self.main_nodes = MainNodes(self.device)
        self.class_nodes = ClassNodes(self.device)
        self.chrome_nodes = ChromeNodes(self.device)
        self.player_nodes = PlayerNodes(self.device)
        self.content_nodes = ContentNodes(self.device)
