"""
Java SDK 生成器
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


class JavaGenerator(CodeGenerator):
    """Java SDK 生成器"""
    
    @property
    def language(self) -> Language:
        return Language.JAVA
    
    def generate(self, schemas: List[SchemaDefinition]):
        """生成 Java 代码"""
        self.logger.info(f"     加载模板文件...")
        try:
            template = self.env.get_template('class.java.j2')
            self.logger.info(f"     ✓ 模板加载成功")
        except TemplateNotFound:
            self.logger.error(f"     ✗ 模板文件不存在: class.java.j2 (在 {self.template_dir})")
            raise
        
        self.logger.info(f"     生成 {len(schemas)} 个 Java 类文件...")
        generated_count = 0
        for idx, schema in enumerate(schemas, 1):
            try:
                # 从配置获取包名前缀，默认为 com.osim.sdk
                java_config = self.config.get('languages', {}).get('java', {})
                package_prefix = java_config.get('package_prefix', 'com.osim.sdk')
                
                # 生成完整的包名（遵循 Java 最佳实践：com.company.project.module）
                # 格式：{prefix}.{group}.{category}
                full_package_name = f"{package_prefix}.{schema.package_name}"
                
                # 生成包路径（用于文件系统）
                package_path = full_package_name.replace('.', '/')
                output_path = self.output_dir / package_path
                output_path.mkdir(parents=True, exist_ok=True)
                
                # 渲染模板
                content = template.render(
                    schema=schema,
                    package=full_package_name,
                    TypeMapper=TypeMapper,
                    language=self.language
                )
                
                # 写入文件
                file_path = output_path / f"{schema.class_name}.java"
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                generated_count += 1
                if generated_count % 10 == 0 or generated_count == len(schemas):
                    self.logger.info(f"       进度: {generated_count}/{len(schemas)} ({generated_count*100//len(schemas)}%) - {schema.class_name}")
                else:
                    self.logger.debug(f"       生成: {schema.class_name}")
            except Exception as e:
                self.logger.error(f"       ✗ 生成失败 ({schema.class_name}): {e}")
                raise
        
        self.logger.info(f"     ✅ 完成: 共生成 {generated_count} 个 Java 类文件")
    
    def generate_metadata(self, parser):
        """生成 Java 元数据代码"""
        try:
            groups_template = self.env.get_template('groups.java.j2')
            categories_template = self.env.get_template('categories.java.j2')
        except TemplateNotFound as e:
            self.logger.error(f"模板文件不存在: {e}")
            return
        
        # 生成 GroupsMetadata
        try:
            java_config = self.config.get('languages', {}).get('java', {})
            package_prefix = java_config.get('package_prefix', 'com.osim.sdk')
            metadata_package = f"{package_prefix}.metadata"
            package_path = metadata_package.replace('.', '/')
            output_path = self.output_dir / package_path
            output_path.mkdir(parents=True, exist_ok=True)
            
            groups = parser.get_groups_metadata()
            content = groups_template.render(
                groups=groups,
                package=metadata_package
            )
            
            file_path = output_path / "GroupsMetadata.java"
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
                    package=metadata_package
                )
                
                file_path = output_path / f"{group_class_name}CategoriesMetadata.java"
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.logger.info(f"✅ 生成: {file_path}")
            except Exception as e:
                self.logger.error(f"生成 {group_name} CategoriesMetadata 失败: {e}")

