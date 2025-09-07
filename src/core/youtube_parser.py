import sys
import time
import signal
from types import FrameType
from uiautomator2 import Device
from datetime import datetime, timedelta
from typing import List, Literal, Optional

from src.configs.nodes import Nodes
from src.utils.logger import get_logger
from src.core.ad_parser import AdParser
from src.core.data_handler import DataHandler
from src.models.node_coords import NodeCoords
from src.core.video_handler import VideoHandler
from src.utils.phone_manager import PhoneManager
from src.configs.parser_config import ParserConfig
from src.core.content_handler import ContentHandler
from src.utils.youtube_app_manager import YoutubeApp

logger = get_logger(name="youtube_parser.py")


class YoutubeParser:
    """Основной класс для парсинга YouTube контента и рекламы.
    
    Attributes:
        device (Device): Экземпляр устройства для взаимодействия
        result_dir (str): Директория для сохранения результатов
        processing_mode (Literal["local", "server"]): Режим обработки данных
        _running (bool): Флаг выполнения парсинга
    """
    
    def __init__(
        self, 
        device: Device, 
        result_dir: str, 
        processing_mode: Literal["local", "server"]
    ) -> None:
        """Инициализация YouTube парсера.
        
        Args:
            device: Устройство для парсинга
            result_dir: Директория для сохранения результатов
            processing_mode: Режим обработки данных ("local" или "server")
        """
        
        self.device = device
        self.result_dir = result_dir
        self.processing_mode = processing_mode
        
        self._running = False

        # Регистрация обработчиков сигналов для graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        self._initialize_components()
        self._configure_device()
        
    def _signal_handler(self, signum: int, frame: Optional[FrameType]) -> None:
        """Обработчик сигналов для корректного завершения работы.
        
        Args:
            signum: Номер сигнала
            frame: Текущий stack frame
        """
        logger.warning("[%s] Получен сигнал %s, завершение работы...", self.device.serial, signum)
        self._running = False
        self._cleanup()
        sys.exit(0)
        
    def _initialize_components(self) -> None:
        """Инициализация всех компонентов парсера."""
        logger.debug("[%s] Инициализация компонентов парсера", self.device.serial)
        try:
            self.nodes = Nodes(device=self.device)
            self.app = YoutubeApp(device=self.device)
            self.parser = AdParser(device=self.device)
            self.phone = PhoneManager(device=self.device)
            self.video_handler = VideoHandler(device=self.device)
            self.content_handler = ContentHandler(device=self.device)
            self.data_handler = DataHandler(serial=self.device.serial, save_dir=self.result_dir)
            logger.debug("[%s] Компоненты парсера успешно инициализированы", self.device.serial)
        except Exception as e:
            logger.error("[%s] Ошибка инициализации компонентов: %s", self.device.serial, e)
            raise
        
    def _configure_device(self) -> None:
        """Настройка устройства перед началом работы."""
        # Можно добавить настройки rotation, brightness и т.д.
        pass
    
    def _cleanup(self) -> None:
        """Очистка ресурсов и завершение работы."""
        logger.info("[%s] Выполнение cleanup процедур", self.device.serial)
        try:
            if self.device.info.get("currentPackageName") == "com.android.chrome":
                self.content_handler.navigate_back_to_watch_list()

            self.app.close()
            logger.debug("[%s] YouTube приложение закрыто", self.device.serial)
        except Exception as e:
            logger.error("[%s] Ошибка при закрытии приложения: %s", self.device.serial, e)

    def run(self, links: List[str]) -> None:
        """Основной метод запуска парсинга.
        
        Args:
            links: Список YouTube ссылок для обработки
        """
        if not links:
            logger.warning("[%s] Получен пустой список ссылок для обработки", self.device.serial)
            return None
        
        self._running = True
        logger.info("[%s] Запуск парсинга %s ссылок", self.device.serial, len(links))
        
        try:
            self._start_youtube_app()
            
            for i, link in enumerate(links, 1):
                if not self._running:
                    logger.info("[%s] Парсинг прерван пользователем", self.device.serial)
                    break
                
                logger.info("[%s] Обработка ссылки %s/%s: %s", self.device.serial, i, len(links), link)
                self._process_link(link)
        
        except Exception as e:
            logger.critical("[%s] Критическая ошибка во время парсинга: %s", self.device.serial, e)
            raise
        finally:
            self._cleanup()
            logger.info("[%s] Парсинг завершен", self.device.serial)

    def _start_youtube_app(self) -> None:
        """Запуск YouTube приложения."""
        logger.debug("[%s] Запуск YouTube приложения", self.device.serial)
        try:            
            self.app.start()
            logger.info("[%s] YouTube приложение успешно запущено", self.device.serial)
        except Exception as e:
            logger.error("[%s] Ошибка запуска YouTube приложения: %s", self.device.serial, e)
            raise
            
    def _process_link(self, link: str) -> None:
        """Обработка отдельной YouTube ссылки.
        
        Args:
            link: YouTube ссылка для обработки
        """
        cleaned_link = link.strip()
        logger.debug("[%s] Обработка очищенной ссылки: %s", self.device.serial, cleaned_link)
        
        try:
            self.app.open_link(link=cleaned_link)
            logger.debug("[%s] Ссылка открыта в приложении", self.device.serial)
            
            if not self._prepare_video():
                logger.warning("[%s] Не удалось подготовить видео к воспроизведению", self.device.serial)
                return
            
            self._process_content()
        
        except Exception as e:
            logger.error("[%s] Ошибка обработки ссылки %s: %s", self.device.serial, cleaned_link, e)
        finally:
            logger.debug("[%s] Завершение обработки ссылки: %s", self.device.serial, cleaned_link)
            
    def _prepare_video(self) -> bool:
        """Подготовка видео к воспроизведению.
        
        Returns:
            bool: True если подготовка успешна, иначе False
        """
        logger.debug("[%s] Подготовка видео к воспроизведению", self.device.serial)
        try:
            result = self.video_handler.prepare_video_playback()
            if result:
                logger.debug("[%s] Видео успешно подготовлено", self.device.serial)
            else:
                logger.warning("[%s] Не удалось подготовить видео", self.device.serial)
            return result
        
        except Exception as e:
            logger.error("[%s] Ошибка подготовки видео: %s", self.device.serial, e)
            return False
        
    def _process_content(self) -> None:
        """Обработка контента на странице."""
        logger.debug("[%s] Начало обработки контента", self.device.serial)
        swipe_count = 0
        ad_swipe_count = 0
        start_time = datetime.now()
        time_limit = timedelta(minutes=ParserConfig.timeout)
        
        while (
            self._running and 
            swipe_count < ParserConfig.max_swipe_count and
            datetime.now() - start_time < time_limit and
            ad_swipe_count <= ParserConfig.ad_swipe_count
        ):
            try:
                logger.debug("[%s] Итерация обработки контента #%s", self.device.serial, swipe_count + 1)
                
                if self._process_ad_block():
                    logger.debug("[%s] Обнаружен и обработан блок рекламы", self.device.serial)
                    swipe_count += 3
                    ad_swipe_count = 0
                else:
                    logger.debug("[%s] Реклама не обнаружена, переход к следующему контенту", self.device.serial)
                    swipe_count += 1
                    ad_swipe_count += 1
                    self._swipe_to_next_content()
                    
                logger.debug("[%s] swipe_count=%s ad_swipe_count=%s", self.device.serial, swipe_count, ad_swipe_count)

            except Exception as e:
                logger.error("[%s] Ошибка во время обработки контента: %s", self.device.serial, e)
                break
        
        # Добавляем время обработки
        processing_time = datetime.now() - start_time
        logger.info("[%s] Обработка контента завершена:", self.device.serial)
        logger.info("[%s] Выполнено свайпов: %s", self.device.serial, swipe_count)
        logger.info("[%s] Время обработки: %s", self.device.serial, processing_time)        
        
    def _process_ad_block(self) -> bool:
        """Обработка блока рекламы.
        
        Returns:
            bool: True если реклама была обработана, иначе False
        """
        if not self.nodes.content_nodes.ad_block_node.exists:
            return False

        ad_block_coords = NodeCoords.from_node(self.nodes.content_nodes.ad_block_node)
        watch_block_coords = NodeCoords.from_node(self.nodes.content_nodes.watch_list_node)

        if ad_block_coords.bounds[3] == watch_block_coords.bounds[3]:
            logger.debug("[%s] Обнаружена реклама в текущей позиции", self.device.serial)
            self.content_handler.swipe_half_content()
            return True

        logger.debug("[%s] Обнаружен блок рекламы для детальной обработки", self.device.serial)
        self._handle_ad_block(ad_block_coords, watch_block_coords)
        return True
    
    def _handle_ad_block(self, ad_coords: NodeCoords, watch_coords: NodeCoords) -> None:
        """Обработка конкретного блока рекламы.
        
        Args:
            ad_coords: Координаты блока рекламы
            watch_coords: Координаты блока контента
        """
        logger.debug("[%s] Обработка рекламного блока с координатами: %s", self.device.serial, ad_coords.bounds)
        
        self.content_handler.reposition_content(
            start_y=ad_coords.bounds[3],
            end_y=watch_coords.bounds[3]
        )
        time.sleep(ParserConfig.action_timeout)
        
        self._parse_and_save_ad()
        self._swipe_to_next_content(swipes=3)
        
    def _parse_and_save_ad(self) -> None:
        """Парсинг и сохранение информации о рекламе."""
        logger.debug("[%s] Парсинг информации о рекламе", self.device.serial)
        try:
            result = self.parser.parse_advertisement()
            if result:
                logger.info("[%s] Успешно распарсена реклама: %s", self.device.serial, result.text[:50])
                
                if self.processing_mode == "server":
                    logger.debug("[%s] Отправка информации о рекламе на сервер", self.device.serial)
                    self.data_handler.send_ad_info(ad_info=result)
                
                self.data_handler.save_ad_info(ad_info=result)
                logger.debug("[%s] Информация о рекламе сохранена", self.device.serial)
            else:
                logger.warning("[%s] Не удалось распарсить рекламу", self.device.serial)
                self.content_handler.navigate_back_to_watch_list()
                
        except Exception as e:
            logger.error("[%s] Ошибка при парсинге рекламы: %s", self.device.serial, e)

    def _swipe_to_next_content(self, swipes: int = 1) -> None:
        """Переход к следующему контенту."""
        logger.debug("[%s] Выполнение %s свайпов для перехода к следующему контенту", self.device.serial, swipes)
        for i in range(swipes):
            self.content_handler.swipe_to_next_content()
            if i < swipes - 1:
                time.sleep(ParserConfig.action_timeout)
