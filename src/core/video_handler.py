import time
from uiautomator2 import Device, UiObjectNotFoundError

from src.configs.nodes import Nodes
from src.models.node_coords import NodeCoords
from src.configs.node_selectors import Selectors
from src.configs.parser_config import ParserConfig


class VideoHandler:
    """Обработчик операций воспроизведения видео: загрузка, остановка и управление рекламой."""

    def __init__(self, device: Device) -> None:
        """
        Инициализация VideoHandler с экземпляром устройства.

        Args:
            device: Экземпляр устройства UIAutomator2 для взаимодействия с UI
        """
        self.device = device
        self.nodes = Nodes(device=self.device)

    def wait_for_video_load(self, max_attempts: int = 15) -> bool:
        """
        Ожидание завершения загрузки видео.

        Args:
            max_attempts: Максимальное количество попыток проверки статуса загрузки

        Returns:
            bool: True если видео успешно загрузилось, False в противном случае
        """
        for _ in range(max_attempts):
            if (self.nodes.class_nodes.relative_layouts.count == 0) and (
                not self.nodes.player_nodes.progress_bar.exists
            ):
                return True
            time.sleep(ParserConfig.video_load_timeout)
        return False

    def stop_video_playback(self) -> bool:
        """
        Остановка текущего воспроизведения видео.

        Returns:
            bool: True если видео было успешно остановлено, False в противном случае
        """
        try:
            control_btn = self.nodes.player_nodes.control_button
            if not control_btn.exists:
                self.nodes.main_nodes.video_player_node.click()
                control_btn.wait(timeout=ParserConfig.action_timeout)

            if control_btn.exists:
                if control_btn.info.get("contentDescription") != "Play video":
                    control_btn.click()
                    control_btn.wait(timeout=ParserConfig.action_timeout)
                return control_btn.info.get("contentDescription") == "Play video"
            return False
        except UiObjectNotFoundError:
            return False

    def ensure_video_stopped(self, max_attempts: int = 3) -> bool:
        """
        Гарантированная остановка видео с механизмом повторных попыток.

        Args:
            max_attempts: Максимальное количество попыток остановки видео

        Returns:
            bool: True если видео подтверждено остановленным, False в противном случае
        """
        control_btn = self.nodes.player_nodes.control_button
        if control_btn.exists:
            control_btn.wait_gone(timeout=ParserConfig.action_timeout)

        for _ in range(max_attempts):
            if self.stop_video_playback():
                return True
            time.sleep(ParserConfig.action_timeout)
        return False

    def _handle_drag_handle_case(self) -> bool:
        """
        Обработка рекламы с drag handle с помощью жеста свайпа.

        Returns:
            bool: True если реклама с drag handle была обработана успешно
        """
        drag_button_coords = NodeCoords.from_node(
            node=self.nodes.ad_nodes.drag_handle_button
        )
        main_node_coords = NodeCoords.from_node(node=self.nodes.main_nodes.main_node)

        start_point = (
            drag_button_coords.center[0],
            drag_button_coords.bounds[3] + ParserConfig.offset,
        )
        end_point = (
            drag_button_coords.center[0],
            main_node_coords.bounds[3] - ParserConfig.offset,
        )

        self.device.swipe_points(
            points=[start_point, end_point], duration=ParserConfig.hidden_ad_duration
        )
        time.sleep(ParserConfig.action_timeout)

        return not self.nodes.ad_nodes.drag_handle_button.exists

    def _handle_close_button_case(self) -> bool:
        """
        Обработка рекламы с кнопкой закрытия через клик по соответствующим элементам.

        Returns:
            bool: True если реклама с кнопкой закрытия была обработана успешно
        """
        try:
            button = self.nodes.ad_nodes.header_panel_node.child(
                **Selectors.Ad.close_ad_button
            )
            if button.exists and button.click_exists(timeout=1):
                time.sleep(ParserConfig.action_timeout)
                return not button.exists

            buttons = self.nodes.ad_nodes.header_panel_node.child(
                **Selectors.Class.image_view
            )
            if buttons.count > 0 and buttons[-1].click_exists(timeout=1):
                time.sleep(ParserConfig.action_timeout)
                try:
                    return not buttons[-1].exists
                except AssertionError:
                    return True
        except UiObjectNotFoundError:
            return False

        return False

    def _close_advertisement(self) -> bool:
        """
        Внутренний метод для обработки различных типов рекламных объявлений.

        Returns:
            bool: True если реклама была успешно закрыта, False в противном случае
        """
        if not self.nodes.ad_nodes.header_panel_node.exists:
            return False

        if self.nodes.ad_nodes.drag_handle_button.exists:
            return self._handle_drag_handle_case()

        return self._handle_close_button_case()

    def hide_advertisements(self) -> bool:
        """
        Попытка скрыть рекламные объявления с механизмом повторных попыток.

        Returns:
            bool: True если реклама была успешно скрыта, False в противном случае
        """
        success = self._close_advertisement()
        if not success:
            time.sleep(ParserConfig.ad_wait_timeout)
            success = self._close_advertisement()

        if not success and self.nodes.ad_nodes.header_panel_node.exists:
            return False
        return True

    def prepare_video_playback(self) -> bool:
        """
        Подготовка видео к воспроизведению путем выполнения всех необходимых шагов.

        Returns:
            bool: True если видео готово к воспроизведению, False в противном случае
        """
        if not self.wait_for_video_load():
            return False
        time.sleep(ParserConfig.action_timeout)

        watch_list_node = self.nodes.content_nodes.watch_list_node
        if watch_list_node.exists and watch_list_node.child().count == 0:
            return False

        if not self.ensure_video_stopped():
            return False
        time.sleep(ParserConfig.action_timeout)

        if not self.hide_advertisements():
            return False
        time.sleep(ParserConfig.action_timeout)

        return True
