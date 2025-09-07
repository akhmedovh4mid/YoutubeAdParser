import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Literal
from multiprocessing import Process

from uiautomator2 import Device  # type: ignore

from src.configs.config import LOG_FILE
from src.utils.args_manager import ArgsManager
from src.core.youtube_parser import YoutubeParser
from src.utils.adb_manager import AdbDevicesManager
from src.utils.logger import get_logger, setup_logging

# Настраиваем логирование
setup_logging(log_file=LOG_FILE, console_output=True)
logger = get_logger(name="main.py")


class DeviceProcessLauncher:
    """Запускает процессы обработки для каждого устройства."""

    def __init__(self) -> None:
        self.args = ArgsManager().parse_args()
        self.device_manager = AdbDevicesManager()

    def _load_links_from_file(self) -> List[str]:
        """Загружает список ссылок из файла.

        Returns:
            List[str]: Список валидных ссылок или пустой список при ошибке
        """
        
        links_path = Path(self.args.links_file_path)

        if not links_path.exists():
            logger.warning("Файл %s не существует", links_path)
            return []

        if not links_path.is_file():
            logger.warning("%s не является файлом", links_path)
            return []

        try:
            with links_path.open("r", encoding="utf-8") as file:
                links = [link.strip() for link in file.readlines()]

            if not links:
                logger.warning("Файл %s не содержит валидных ссылок", links_path)
                return []

            logger.info("Загружено %s ссылок из %s", len(links), links_path)
            return links

        except UnicodeDecodeError:
            logger.error("Ошибка кодировки файла %s", links_path)
            return []
        except PermissionError:
            logger.error("Нет прав на чтение файла %s", links_path)
            return []
        except Exception as e:
            logger.error("Ошибка при чтении файла %s: %s", links_path, str(e))
            return []

    def _get_available_devices(self) -> List[str]:
        """Получает список доступных устройств по указанным серийным номерам.

        Returns:
            List[str]: Список доступных серийных номеров или пустой список
        """
        
        try:
            available_devices = self.device_manager.get_available_devices(
                target_serials=self.args.device_serials
            )

            if not available_devices:
                logger.warning(
                    "Не найдено устройств с серийными номерами: %s", self.args.device_serials
                )
                return []

            logger.info(
                "Найдено устройств: %s из %s. Доступные устройства: %s",
                len(available_devices),
                len(self.args.device_serials),
                available_devices
            )

            missing_serials = set(self.args.device_serials) - set(available_devices)
            if missing_serials:
                logger.warning("Не найдены устройства: %s", list(missing_serials))

            return available_devices

        except Exception as e:
            logger.error("Ошибка при получении устройств: %s", str(e))
            return []

    def _device_worker(
        self,
        device_serial: str,
        links: List[str],
        result_dir: str,
        processing_mode: Literal["local", "server"],
    ) -> None:
        """Рабочая функция для обработки устройства.

        Args:
            device_serial: Серийный номер устройства
            links: Список ссылок для обработки
            processing_mode: Режим обработки
        """
        
        start_time = datetime.now()

        try:
            logger.info(
                "[%s] Запуск worker процесса для устройства", device_serial
            )

            # Инициализация устройства
            device = Device(device_serial)
            logger.info("[%s] Устройство успешно инициализировано", device_serial)

            parser = YoutubeParser(device=device, result_dir=result_dir, processing_mode=processing_mode)
            parser.run(links=links)

        except Exception as e:
            logger.error(
                "[%s] Критическая ошибка в worker процессе: %s", device_serial, str(e), exc_info=True
            )
        finally:
            duration = datetime.now() - start_time
            logger.info(
                "[%s] Worker процесс завершен. Общее время работы: %s", device_serial, duration
            )

    def _create_device_process(
        self,
        device_serial: str,
        links: List[str],
        result_dir: str,
        processing_mode: Literal["local", "server"],
    ) -> Process:
        """Создает процесс для обработки устройства.

        Args:
            device_serial: Серийный номер устройства
            links: Список ссылок для обработки
            processing_mode: Режим обработки

        Returns:
            Process: Созданный процесс
        """
        
        return Process(
            name=f"Device-{device_serial}",
            target=self._device_worker,
            args=(device_serial, links, processing_mode, result_dir),
            daemon=True,
        )

    def run(self) -> None:
        """Запускает основной процесс обработки на всех доступных устройствах."""
        
        links = self._load_links_from_file()
        if not links:
            logger.error("Нет ссылок для обработки")
            sys.exit(1)

        available_devices = self._get_available_devices()
        if not available_devices:
            logger.error("Нет доступных устройств для обработки")
            sys.exit(1)

        processes = []
        start_time = datetime.now()

        logger.info("Запуск обработки на %s устройствах", len(available_devices))

        try:
            # Запускаем процессы для каждого устройства
            for device_serial in available_devices:
                process = self._create_device_process(
                    device_serial=device_serial,
                    links=links,
                    processing_mode=self.args.processing_mode,
                    result_dir=self.args.result_dir,
                )
                processes.append(process)
                process.start()
                logger.info("[%s] Запущен процесс для устройства", device_serial)

            # Ожидаем завершения всех процессов
            for process in processes:
                process.join()
                logger.info("[%s] Процесс завершен", process.name)

        except KeyboardInterrupt:
            logger.info("Получен сигнал прерывания, завершаем процессы...")
            for process in processes:
                if process.is_alive():
                    process.terminate()
                    logger.info("[%s] Процесс прерван", process.name)
        except Exception as e:
            logger.error("Критическая ошибка: %s", str(e), exc_info=True)
        finally:
            duration = datetime.now() - start_time
            logger.info("Общее время выполнения: %s", duration)

            # Завершаем программу
            sys.exit(0 if all(not p.is_alive() for p in processes) else 1)


if __name__ == "__main__":
    DeviceProcessLauncher().run()
