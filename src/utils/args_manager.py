from typing import List, Literal
from dataclasses import dataclass
from argparse import ArgumentParser


@dataclass
class ArgsResult:
    """Результат парсинга аргументов командной строки."""

    device_serials: List[str]
    processing_mode: Literal["local", "server"]
    links_file_path: str
    result_dir: str


class ArgsManager:
    """Менеджер для обработки аргументов командной строки."""

    def __init__(self) -> None:
        self.parser = ArgumentParser(description="Парсер рекламы YouTube")
        self._add_arguments()

    def _add_arguments(self) -> None:
        """Добавляет аргументы командной строки."""
        
        self.parser.add_argument(
            "-s",
            "--serials",
            nargs="+",
            help="Список серийных номеров устройств",
            required=True,
        )
        self.parser.add_argument(
            "-m",
            "--mode",
            choices=["local", "server"],
            default="local",
            help="Режим обработки: local (локальный) или server (серверный)",
        )
        self.parser.add_argument(
            "-l",
            "--links",
            type=str,
            default="configs/links.txt",
            help="Путь к файлу с ссылками (по умолчанию: configs/links.txt)",
        )
        self.parser.add_argument(
            "-r",
            "--result-dir",
            type=str,
            default="result",
            help="Путь к папке куда будут сохранены результаты (по умолчанию: results)",
        )

    def parse_args(self) -> ArgsResult:
        """Парсит аргументы командной строки.

        Returns:
            ArgsResult: Объект с распарсенными аргументами
        """
        
        parsed_args = self.parser.parse_args()
        return ArgsResult(
            device_serials=parsed_args.serials,
            processing_mode=parsed_args.mode,
            links_file_path=parsed_args.links,
            result_dir=parsed_args.result_dir
        )
