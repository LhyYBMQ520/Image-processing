"""工具与参数定义（后端与前端共享的数据结构，序列化为 JSON 下发）。"""
from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import Any, Callable


@dataclass
class Param:
    key: str
    label: str
    type: str = "slider"  # slider | number | select | color | text | bool | position
    default: Any = None
    min: float | None = None
    max: float | None = None
    step: float | None = None
    options: list | None = None  # 元素为 str，或 {"value":..,"label":..}
    help: str = ""
    unit: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Tool:
    id: str
    name: str
    category: str
    description: str
    icon: str
    output_type: str = "image"  # image | info
    multi_input: bool = False   # 需要两张输入图
    params: list = field(default_factory=list)
    code: str = ""              # 文档页展示的 Pillow 示例代码
    apply: Callable = None      # 处理函数 (im, params) -> Image | dict；multi_input 时 (im1, im2, params)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "icon": self.icon,
            "output_type": self.output_type,
            "multi_input": self.multi_input,
            "params": [p.to_dict() for p in self.params],
            "code": self.code,
        }
