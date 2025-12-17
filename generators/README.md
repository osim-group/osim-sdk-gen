# 代码生成器模块

本目录包含各语言的代码生成器实现。

## 目录结构

```
generators/
├── __init__.py          # 模块导出
├── base.py              # 基类和通用类
├── java_generator.py    # Java 生成器
├── python_generator.py  # Python 生成器
└── go_generator.py      # Go 生成器
```

## 添加新语言支持

要添加新语言的生成器，请按以下步骤操作：

### 1. 在 `base.py` 中添加语言枚举

```python
class Language(Enum):
    """支持的编程语言"""
    JAVA = "java"
    PYTHON = "python"
    GO = "go"
    RUST = "rust"  # 新语言
```

### 2. 在 `TypeMapper` 中添加类型映射

```python
class TypeMapper:
    TYPE_MAPPINGS = {
        # ... 现有映射 ...
        Language.RUST: {
            'string_t': 'String',
            'integer_t': 'i32',
            'long_t': 'i64',
            # ...
        }
    }
```

### 3. 创建新的生成器文件

创建 `rust_generator.py`:

```python
"""
Rust SDK 生成器
"""

from typing import List
from pathlib import Path
from jinja2 import TemplateNotFound

from .base import (
    CodeGenerator,
    Language,
    SchemaDefinition,
    TypeMapper,
)


class RustGenerator(CodeGenerator):
    """Rust SDK 生成器"""
    
    @property
    def language(self) -> Language:
        return Language.RUST
    
    def generate(self, schemas: List[SchemaDefinition]):
        """生成 Rust 代码"""
        # 实现生成逻辑
        pass
    
    def generate_metadata(self, parser):
        """生成 Rust 元数据代码"""
        # 实现元数据生成逻辑
        pass
```

### 4. 在 `__init__.py` 中导出

```python
from .rust_generator import RustGenerator

__all__ = [
    # ... 现有导出 ...
    'RustGenerator',
]
```

### 5. 在 `sdk_generator_main.py` 中注册

在 `SDKGenerator.__init__` 方法中添加：

```python
from generators import RustGenerator

# 在 self.generators 字典中添加
self.generators = {
    # ... 现有生成器 ...
    Language.RUST: RustGenerator(
        self.template_root / "rust",
        self.output_root / rust_output,
        self.config,
        self.logger
    )
}
```

### 6. 创建模板文件

在 `templates/rust/` 目录下创建模板文件，例如：
- `struct.rs.j2` - 结构体模板
- `groups.rs.j2` - 组元数据模板
- `categories.rs.j2` - 分类元数据模板

### 7. 更新配置文件

在 `config/generator.yaml` 中添加新语言的配置：

```yaml
languages:
  rust:
    enabled: true
    # Rust 特定配置
    output_dir: "rust/src"
```

## 代码组织原则

- **单一职责**: 每个生成器文件只负责一种语言的代码生成
- **继承基类**: 所有生成器继承自 `CodeGenerator` 基类
- **模板驱动**: 使用 Jinja2 模板进行代码生成
- **类型映射**: 通过 `TypeMapper` 统一管理类型映射

## 扩展性

这种模块化设计使得：
- ✅ 添加新语言只需创建新文件，不影响现有代码
- ✅ 各语言生成器逻辑独立，易于维护
- ✅ 基类提供通用功能，减少重复代码
- ✅ 类型映射集中管理，便于统一更新

