"""
Go SDK 生成器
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


class GoGenerator(CodeGenerator):
    """Go SDK 生成器"""
    
    @property
    def language(self) -> Language:
        return Language.GO
    
    def generate(self, schemas: List[SchemaDefinition]):
        """生成 Go 代码"""
        try:
            template = self.env.get_template('struct.go.j2')
        except TemplateNotFound:
            self.logger.error(f"模板文件不存在: struct.go.j2 (在 {self.template_dir})")
            raise
        
        for schema in schemas:
            try:
                # 生成包路径（全小写，去除下划线，遵循 Go 命名规范）
                # Go 包名最佳实践：全小写，不使用下划线
                package_path = schema.category.lower().replace('_', '')
                group_path = schema.group.lower().replace('_', '')
                output_path = self.output_dir / group_path / package_path
                output_path.mkdir(parents=True, exist_ok=True)
                
                # 渲染模板
                content = template.render(
                    schema=schema,
                    package=package_path,
                    TypeMapper=TypeMapper,
                    language=self.language
                )
                
                # 写入文件
                file_path = output_path / f"{schema.title}.go"
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                self.logger.info(f"✅ 生成: {file_path}")
            except Exception as e:
                self.logger.error(f"生成 Go 代码失败 ({schema.class_name}): {e}")
                raise
    
    def generate_metadata(self, parser):
        """生成 Go 元数据代码"""
        try:
            groups_template = self.env.get_template('groups.go.j2')
            categories_template = self.env.get_template('categories.go.j2')
        except TemplateNotFound as e:
            self.logger.error(f"模板文件不存在: {e}")
            return
        
        # 生成 GroupsMetadata
        try:
            metadata_path = self.output_dir / "metadata"
            metadata_path.mkdir(parents=True, exist_ok=True)
            
            groups = parser.get_groups_metadata()
            package_name = "metadata"
            content = groups_template.render(
                groups=groups,
                package=package_name
            )
            
            file_path = metadata_path / "groups.go"
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            self.logger.info(f"✅ 生成: {file_path}")
        except Exception as e:
            self.logger.error(f"生成 GroupsMetadata 失败: {e}")
        
        # 为每个组生成 CategoriesMetadata
        for group_name in parser.groups.keys():
            try:
                categories = parser.get_categories_metadata(group_name)
                if not categories:
                    continue
                
                group_clean = group_name.lower().replace('_', '')
                group_class_name = ''.join(word.capitalize() for word in group_name.split('_'))
                group_label = parser.groups[group_name].get('label', group_name)
                
                content = categories_template.render(
                    categories=categories,
                    group_name=group_name,
                    group_class_name=group_class_name,
                    group_label=group_label,
                    package=package_name
                )
                
                file_path = metadata_path / f"{group_clean}_categories.go"
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.logger.info(f"✅ 生成: {file_path}")
            except Exception as e:
                self.logger.error(f"生成 {group_name} CategoriesMetadata 失败: {e}")

