from typing import Tuple
from dataclasses import dataclass
from uiautomator2 import UiObject # type: ignore


@dataclass
class NodeCoords:
    """Координаты и границы UI элемента.
    
    Attributes:
        bounds: Границы элемента в формате (left, top, right, bottom)
        center: Центральные координаты элемента (x, y)
        left: Левая координата элемента
        top: Верхняя координата элемента
        right: Правая координата элемента
        bottom: Нижняя координата элемента
        width: Ширина элемента (вычисляемое свойство)
        height: Высота элемента (вычисляемое свойство)
    """

    bounds: Tuple[int, int, int, int]
    center: Tuple[float, float]

    @property
    def left(self) -> int:
        """Левая координата элемента."""
        return self.bounds[0]
    
    @property
    def top(self) -> int:
        """Верхняя координата элемента."""
        return self.bounds[1]
    
    @property
    def right(self) -> int:
        """Правая координата элемента."""
        return self.bounds[2]
    
    @property
    def bottom(self) -> int:
        """Нижняя координата элемента."""
        return self.bounds[3]
    
    @property
    def width(self) -> int:
        """Ширина элемента."""
        return self.right - self.left
    
    @property
    def height(self) -> int:
        """Высота элемента."""
        return self.bottom - self.top

    @staticmethod
    def from_node(node: UiObject) -> 'NodeCoords':
        return NodeCoords(bounds=node.bounds(), center=node.center())
