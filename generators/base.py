"""
代码生成器基类和通用类
"""

import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from jinja2 import Environment, FileSystemLoader


class Language(Enum):
    """支持的编程语言"""
    JAVA = "java"
    PYTHON = "python"
    GO = "go"


class FieldRequirement(Enum):
    """字段要求级别"""
    REQUIRED = "REQUIRED"
    RECOMMENDED = "RECOMMENDED"
    OPTIONAL = "OPTIONAL"


@dataclass
class FieldDefinition:
    """字段定义"""
    name: str
    label: str
    description: str
    type: str
    valid_type: str
    requirement: FieldRequirement
    enum_values: Dict[str, Dict[str, str]] = field(default_factory=dict)
    
    @property
    def is_enum(self) -> bool:
        return bool(self.enum_values)


@dataclass
class SchemaDefinition:
    """Schema 定义"""
    group: str
    category: str
    title: str
    label: str
    description: str
    fields: List[FieldDefinition]
    
    @property
    def class_name(self) -> str:
        """生成类名 (PascalCase)"""
        parts = self.title.split('_')
        return ''.join(word.capitalize() for word in parts)
    
    @property
    def package_name(self) -> str:
        """生成包名/模块名（全小写，遵循命名规范）
        
        确保 group 和 category 都是全小写，并去除下划线（Java 包名最佳实践）
        """
        # 转换为小写并去除下划线（Java 包名不应包含下划线）
        group_name = self.group.lower().replace('_', '')
        category_name = self.category.lower().replace('_', '')
        return f"{group_name}.{category_name}"


@dataclass
class GroupMetadata:
    """组元数据"""
    name: str
    label: str
    description: str
    
    @property
    def class_name(self) -> str:
        """生成类名 (PascalCase)"""
        parts = self.name.split('_')
        return ''.join(word.capitalize() for word in parts)


@dataclass
class CategoryMetadata:
    """分类元数据"""
    name: str
    label: str
    description: str
    group: str  # 所属组
    
    @property
    def class_name(self) -> str:
        """生成类名 (PascalCase)"""
        parts = self.name.split('_')
        return ''.join(word.capitalize() for word in parts)


class TypeMapper:
    """类型映射器 - 将 valid_type 映射到各语言的类型"""
    
    TYPE_MAPPINGS = {
        Language.JAVA: {
            'string_t': 'String',
            'integer_t': 'Integer',
            'long_t': 'Long',
            'float_t': 'Float',
            'double_t': 'Double',
            'boolean_t': 'Boolean',
            'datetime_string_t': 'String',  # 或使用 LocalDateTime
            'ip_t': 'String',
            'mac_t': 'String',
        },
        Language.PYTHON: {
            'string_t': 'str',
            'integer_t': 'int',
            'long_t': 'int',
            'float_t': 'float',
            'double_t': 'float',
            'boolean_t': 'bool',
            'datetime_string_t': 'str',  # 或使用 datetime
            'ip_t': 'str',
            'mac_t': 'str',
        },
        Language.GO: {
            'string_t': 'string',
            'integer_t': 'int',
            'long_t': 'int64',
            'float_t': 'float32',
            'double_t': 'float64',
            'boolean_t': 'bool',
            'datetime_string_t': 'string',  # 或使用 time.Time
            'ip_t': 'string',
            'mac_t': 'string',
        }
    }
    
    @classmethod
    def map_type(cls, valid_type: str, language: Language) -> str:
        """映射类型"""
        mapping = cls.TYPE_MAPPINGS.get(language, {})
        return mapping.get(valid_type, 'String')  # 默认返回字符串类型


class CodeGenerator:
    """代码生成器基类"""
    
    def __init__(self, template_dir: Path, output_dir: Path, config: Optional[Dict[str, Any]] = None, logger: Optional[logging.Logger] = None):
        self.template_dir = Path(template_dir)
        self.output_dir = Path(output_dir)
        self.config = config or {}
        self.logger = logger or logging.getLogger(__name__)
        
        if not self.template_dir.exists():
            raise ValueError(f"模板目录不存在: {self.template_dir}")
        
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
            autoescape=False
        )
        
        # 注册自定义过滤器
        self.env.filters['map_type'] = self._map_type_filter
        self.env.filters['starts_with_digit'] = lambda s: s and len(s) > 0 and s[0].isdigit() if s else False
        
        # 确保输出目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def _map_type_filter(self, valid_type: str) -> str:
        """Jinja2 过滤器: 类型映射"""
        return TypeMapper.map_type(valid_type, self.language)
    
    @property
    def language(self) -> Language:
        """返回生成器支持的语言"""
        raise NotImplementedError
    
    def generate(self, schemas: List[SchemaDefinition]):
        """生成代码"""
        raise NotImplementedError
    
    def generate_metadata(self, parser):
        """生成元数据代码（groups 和 categories）"""
        raise NotImplementedError

