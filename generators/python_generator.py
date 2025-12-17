"""
Python SDK 生成器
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


class PythonGenerator(CodeGenerator):
    """Python SDK 生成器"""
    
    @property
    def language(self) -> Language:
        return Language.PYTHON
    
    def generate(self, schemas: List[SchemaDefinition]):
        """生成 Python 代码"""
        try:
            template = self.env.get_template('dataclass.py.j2')
        except TemplateNotFound:
            self.logger.error(f"模板文件不存在: dataclass.py.j2 (在 {self.template_dir})")
            raise
        
        for schema in schemas:
            try:
                # 生成模块路径
                module_path = schema.package_name.replace('.', '/')
                output_path = self.output_dir / module_path
                output_path.mkdir(parents=True, exist_ok=True)
                
                # 渲染模板
                content = template.render(
                    schema=schema,
                    TypeMapper=TypeMapper,
                    language=self.language
                )
                
                # 写入文件
                file_path = output_path / f"{schema.title}.py"
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                # 生成 __init__.py
                init_file = output_path / "__init__.py"
                if not init_file.exists():
                    with open(init_file, 'w', encoding='utf-8') as f:
                        f.write(f'"""OSIM SDK - {schema.package_name}"""\n')
                
                self.logger.info(f"✅ 生成: {file_path}")
            except Exception as e:
                self.logger.error(f"生成 Python 代码失败 ({schema.class_name}): {e}")
                raise
    
    def generate_metadata(self, parser):
        """生成 Python 元数据代码"""
        try:
            groups_template = self.env.get_template('groups.py.j2')
            categories_template = self.env.get_template('categories.py.j2')
        except TemplateNotFound as e:
            self.logger.error(f"模板文件不存在: {e}")
            return
        
        # 生成 GroupsMetadata
        try:
            metadata_path = self.output_dir / "metadata"
            metadata_path.mkdir(parents=True, exist_ok=True)
            
            groups = parser.get_groups_metadata()
            content = groups_template.render(groups=groups)
            
            file_path = metadata_path / "groups.py"
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            self.logger.info(f"✅ 生成: {file_path}")
            
            # 创建 __init__.py
            init_path = metadata_path / "__init__.py"
            if not init_path.exists():
                with open(init_path, 'w', encoding='utf-8') as f:
                    f.write('"""OSIM Metadata"""\n')
        except Exception as e:
            self.logger.error(f"生成 GroupsMetadata 失败: {e}")
        
        # 为每个组生成 CategoriesMetadata
        for group_name in parser.groups.keys():
            try:
                categories = parser.get_categories_metadata(group_name)
                if not categories:
                    continue
                
                group_class_name = ''.join(word.capitalize() for word in group_name.split('_'))
                group_label = parser.groups[group_name].get('label', group_name)
                
                content = categories_template.render(
                    categories=categories,
                    group_name=group_name,
                    group_class_name=group_class_name,
                    group_label=group_label
                )
                
                file_path = metadata_path / f"{group_name}_categories.py"
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.logger.info(f"✅ 生成: {file_path}")
            except Exception as e:
                self.logger.error(f"生成 {group_name} CategoriesMetadata 失败: {e}")

