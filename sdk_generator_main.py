#!/usr/bin/env python3
"""
OSIM Schema SDK Generator
支持从 JSON Schema 自动生成多语言 SDK

支持语言: Java, Python, Go
"""

import os
import json
import sys
import logging
import subprocess
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List, Any, Optional
from jinja2 import Environment, FileSystemLoader
from dataclasses import dataclass
from urllib.request import urlopen, Request
from urllib.error import URLError

# 导入生成器模块
from generators import (
    Language,
    FieldRequirement,
    FieldDefinition,
    SchemaDefinition,
    GroupMetadata,
    CategoryMetadata,
    TypeMapper,
    JavaGenerator,
    PythonGenerator,
    GoGenerator,
)

# 可选依赖
try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False


class SchemaManager:
    """Schema 管理器 - 从 GitHub 仓库获取或更新 schemas"""
    
    DEFAULT_REPO = "osim-group/osim-schema"
    DEFAULT_BRANCH = "main"
    DEFAULT_SCHEMA_PATH = "schemas"
    
    def __init__(self, schema_root: Path, 
                 repo: Optional[str] = None,
                 branch: Optional[str] = None,
                 schema_path: Optional[str] = None,
                 logger: Optional[logging.Logger] = None):
        self.schema_root = Path(schema_root)
        self.repo = repo or self.DEFAULT_REPO
        self.branch = branch or self.DEFAULT_BRANCH
        self.schema_path = schema_path or self.DEFAULT_SCHEMA_PATH
        self.logger = logger or logging.getLogger(__name__)
        
        # 构建 GitHub URL
        self.repo_url = f"https://github.com/{self.repo}.git"
        self.archive_url = f"https://github.com/{self.repo}/archive/refs/heads/{self.branch}.zip"
    
    def ensure_schemas(self, force_update: bool = False) -> bool:
        """确保 schemas 目录存在，如果不存在则从 GitHub 获取"""
        if self.schema_root.exists():
            if force_update:
                self.logger.info(f"🔄 强制更新 schemas...")
                return self._update_schemas()
            else:
                self.logger.debug(f"✓ Schemas 目录已存在: {self.schema_root}")
                return True
        else:
            self.logger.info(f"📥 Schemas 目录不存在，从 GitHub 获取...")
            return self._fetch_schemas()
    
    def _fetch_schemas(self) -> bool:
        """从 GitHub 获取 schemas"""
        try:
            # 方法1: 尝试使用 git clone（如果可用）
            if self._try_git_clone():
                return True
            
            # 方法2: 下载 zip 文件
            if self._try_download_zip():
                return True
            
            self.logger.error("❌ 无法从 GitHub 获取 schemas")
            return False
        except Exception as e:
            self.logger.error(f"❌ 获取 schemas 失败: {e}")
            return False
    
    def _try_git_clone(self) -> bool:
        """尝试使用 git clone 获取 schemas"""
        try:
            # 检查 git 是否可用
            subprocess.run(['git', '--version'], 
                          capture_output=True, 
                          check=True)
        except (FileNotFoundError, subprocess.CalledProcessError):
            self.logger.debug("Git 不可用，尝试其他方法...")
            return False
        
        try:
            self.logger.info(f"   使用 git clone 从 {self.repo_url} 获取...")
            
            # 创建临时目录
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                clone_path = tmp_path / "repo"
                
                # 克隆仓库
                subprocess.run(
                    ['git', 'clone', '--depth', '1', 
                     '--branch', self.branch,
                     self.repo_url, str(clone_path)],
                    check=True,
                    capture_output=True,
                    text=True
                )
                
                # 复制 schemas 目录
                source_schema_path = clone_path / self.schema_path
                if not source_schema_path.exists():
                    self.logger.error(f"   仓库中不存在路径: {self.schema_path}")
                    return False
                
                # 创建目标目录
                self.schema_root.parent.mkdir(parents=True, exist_ok=True)
                
                # 如果目标已存在，先删除
                if self.schema_root.exists():
                    shutil.rmtree(self.schema_root)
                
                # 复制 schemas 目录
                shutil.copytree(source_schema_path, self.schema_root)
                self.logger.info(f"   ✅ 成功获取 schemas 到 {self.schema_root}")
                return True
                
        except subprocess.CalledProcessError as e:
            self.logger.debug(f"   Git clone 失败: {e.stderr}")
            return False
        except Exception as e:
            self.logger.debug(f"   Git clone 出错: {e}")
            return False
    
    def _try_download_zip(self) -> bool:
        """尝试下载 zip 文件并提取 schemas"""
        try:
            self.logger.info(f"   从 {self.archive_url} 下载...")
            
            # 下载 zip 文件
            with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp_file:
                tmp_zip_path = Path(tmp_file.name)
            
            try:
                req = Request(self.archive_url)
                req.add_header('User-Agent', 'OSIM-SDK-Generator/1.0')
                
                with urlopen(req, timeout=30) as response:
                    with open(tmp_zip_path, 'wb') as f:
                        shutil.copyfileobj(response, f)
                
                # 解压 zip 文件
                with tempfile.TemporaryDirectory() as tmpdir:
                    tmp_path = Path(tmpdir)
                    
                    with zipfile.ZipFile(tmp_zip_path, 'r') as zip_ref:
                        zip_ref.extractall(tmp_path)
                    
                    # 查找解压后的目录（通常是 repo-branch 格式）
                    extracted_dirs = [d for d in tmp_path.iterdir() if d.is_dir()]
                    if not extracted_dirs:
                        self.logger.error("   Zip 文件解压后未找到目录")
                        return False
                    
                    extracted_dir = extracted_dirs[0]
                    source_schema_path = extracted_dir / self.schema_path
                    
                    if not source_schema_path.exists():
                        self.logger.error(f"   仓库中不存在路径: {self.schema_path}")
                        return False
                    
                    # 创建目标目录
                    self.schema_root.parent.mkdir(parents=True, exist_ok=True)
                    
                    # 如果目标已存在，先删除
                    if self.schema_root.exists():
                        shutil.rmtree(self.schema_root)
                    
                    # 复制 schemas 目录
                    shutil.copytree(source_schema_path, self.schema_root)
                    self.logger.info(f"   ✅ 成功获取 schemas 到 {self.schema_root}")
                    return True
                    
            finally:
                # 清理临时文件
                if tmp_zip_path.exists():
                    tmp_zip_path.unlink()
                    
        except URLError as e:
            self.logger.error(f"   下载失败: {e}")
            return False
        except Exception as e:
            self.logger.error(f"   处理 zip 文件失败: {e}")
            return False
    
    def _update_schemas(self) -> bool:
        """更新现有的 schemas（如果目录是 git 仓库则使用 pull，否则重新获取）"""
        # 检查是否是 git 仓库
        git_dir = self.schema_root / ".git"
        if git_dir.exists():
            try:
                self.logger.info(f"   使用 git pull 更新...")
                subprocess.run(
                    ['git', 'pull', 'origin', self.branch],
                    cwd=self.schema_root,
                    check=True,
                    capture_output=True,
                    text=True
                )
                self.logger.info(f"   ✅ 成功更新 schemas")
                return True
            except (FileNotFoundError, subprocess.CalledProcessError) as e:
                self.logger.warning(f"   Git pull 失败: {e}，尝试重新获取...")
        
        # 如果不是 git 仓库或 pull 失败，重新获取
        if self.schema_root.exists():
            shutil.rmtree(self.schema_root)
        return self._fetch_schemas()


class SchemaParser:
    """Schema 解析器"""
    
    def __init__(self, schema_root: Path, logger: Optional[logging.Logger] = None):
        self.schema_root = Path(schema_root)
        self.logger = logger or logging.getLogger(__name__)
        
        if not self.schema_root.exists():
            raise ValueError(f"Schema 目录不存在: {self.schema_root}")
        if not self.schema_root.is_dir():
            raise ValueError(f"Schema 路径不是目录: {self.schema_root}")
        
        self.groups = self._load_groups()
        self.categories = {}
        
    def _load_groups(self) -> Dict[str, Dict[str, str]]:
        """加载 groups.json"""
        groups_file = self.schema_root / "groups.json"
        if groups_file.exists():
            try:
                with open(groups_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.logger.debug(f"成功加载 groups.json: {len(data)} 个分组")
                    return data
            except json.JSONDecodeError as e:
                self.logger.error(f"解析 groups.json 失败: {e}")
                raise
        else:
            self.logger.warning(f"groups.json 不存在: {groups_file}")
            return {}
    
    def _load_categories(self, group_path: Path) -> Dict[str, Dict[str, str]]:
        """加载分类信息"""
        categories_file = group_path / "categories.json"
        if categories_file.exists():
            try:
                with open(categories_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    categories = data.get('categories', {})
                    self.logger.debug(f"加载分类信息: {group_path.name}, {len(categories)} 个分类")
                    return categories
            except json.JSONDecodeError as e:
                self.logger.error(f"解析 categories.json 失败 ({categories_file}): {e}")
                return {}
        return {}
    
    def parse_schema_file(self, schema_file: Path) -> SchemaDefinition:
        """解析单个 schema 文件"""
        try:
            with open(schema_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"解析 JSON 文件失败 ({schema_file}): {e}")
        except Exception as e:
            raise ValueError(f"读取文件失败 ({schema_file}): {e}")
        
        # 验证必需字段
        required_fields = ['group', 'category', 'title', 'label', 'description']
        for field in required_fields:
            if field not in data:
                raise ValueError(f"Schema 文件缺少必需字段 '{field}': {schema_file}")
        
        # 解析字段定义
        fields = []
        for field_name, field_data in data.get('definitions', {}).items():
            try:
                requirement_str = field_data.get('requirement', 'OPTIONAL')
                requirement = FieldRequirement(requirement_str)
            except ValueError:
                self.logger.warning(f"未知的 requirement 值 '{requirement_str}', 使用 OPTIONAL")
                requirement = FieldRequirement.OPTIONAL
            
            field = FieldDefinition(
                name=field_name,
                label=field_data.get('label', ''),
                description=field_data.get('description', ''),
                type=field_data.get('type', 'string'),
                valid_type=field_data.get('valid_type', 'string_t'),
                requirement=requirement,
                enum_values=field_data.get('enum', {})
            )
            fields.append(field)
        
        return SchemaDefinition(
            group=data['group'].lower(),  # 确保全小写，遵循命名规范
            category=data['category'].lower(),  # 确保全小写，遵循命名规范
            title=data['title'],
            label=data['label'],
            description=data['description'],
            fields=fields
        )
    
    def discover_all_schemas(self) -> List[SchemaDefinition]:
        """发现所有 schema 文件并解析"""
        schemas = []
        
        self.logger.info("📂 步骤 1/5: 扫描 Schema 目录...")
        group_dirs = [d for d in self.schema_root.iterdir() 
                     if d.is_dir() and not d.name.startswith('.') and d.suffix != '.json']
        self.logger.info(f"   发现 {len(group_dirs)} 个分组目录")
        
        self.logger.info("📋 步骤 2/5: 加载分组和分类信息...")
        # 加载 groups.json
        if self.schema_root / "groups.json" in list(self.schema_root.iterdir()):
            self.logger.info("   ✓ 加载 groups.json")
        else:
            self.logger.warning("   ⚠ groups.json 不存在")
        
        total_schemas = 0
        for group_dir in group_dirs:
            # 加载该组的分类信息
            categories = self._load_categories(group_dir)
            self.categories[group_dir.name] = categories
            category_count = len(categories)
            self.logger.info(f"   ✓ 分组 '{group_dir.name}': {category_count} 个分类")
            
            # 统计该组下的 schema 文件数量
            for category_dir in group_dir.iterdir():
                if not category_dir.is_dir():
                    continue
                schema_files = [f for f in category_dir.glob('*.json') 
                               if f.name != 'categories.json']
                total_schemas += len(schema_files)
        
        self.logger.info(f"📄 步骤 3/5: 解析 {total_schemas} 个 Schema 文件...")
        parsed_count = 0
        failed_count = 0
        
        for idx, group_dir in enumerate(group_dirs, 1):
            self.logger.info(f"   处理分组 [{idx}/{len(group_dirs)}]: {group_dir.name}")
            
            # 遍历分类目录
            for category_dir in group_dir.iterdir():
                if not category_dir.is_dir():
                    continue
                
                # 解析该分类下的所有 schema 文件
                schema_files = [f for f in category_dir.glob('*.json') 
                               if f.name != 'categories.json']
                
                for schema_file in schema_files:
                    try:
                        schema = self.parse_schema_file(schema_file)
                        schemas.append(schema)
                        parsed_count += 1
                        if parsed_count % 10 == 0 or parsed_count == total_schemas:
                            self.logger.info(f"     进度: {parsed_count}/{total_schemas} ({parsed_count*100//total_schemas if total_schemas > 0 else 0}%)")
                    except Exception as e:
                        failed_count += 1
                        self.logger.error(f"     ✗ 解析失败: {schema_file.name}, 错误: {e}")
        
        self.logger.info(f"✅ Schema 解析完成: 成功 {parsed_count} 个, 失败 {failed_count} 个")
        return schemas
    
    def get_groups_metadata(self) -> List[GroupMetadata]:
        """获取所有组的元数据"""
        groups_metadata = []
        for group_name, group_data in self.groups.items():
            groups_metadata.append(GroupMetadata(
                name=group_name,
                label=group_data.get('label', group_name),
                description=group_data.get('description', '')
            ))
        return groups_metadata
    
    def get_categories_metadata(self, group_name: str) -> List[CategoryMetadata]:
        """获取指定组的所有分类元数据"""
        categories_metadata = []
        categories = self.categories.get(group_name, {})
        for category_name, category_data in categories.items():
            categories_metadata.append(CategoryMetadata(
                name=category_name,
                label=category_data.get('label', category_name),
                description=category_data.get('description', ''),
                group=group_name
            ))
        return categories_metadata


class BuildManager:
    """构建管理器 - 生成构建配置文件和执行构建"""
    
    def __init__(self, output_root: Path, config: Dict[str, Any], logger: Optional[logging.Logger] = None):
        self.output_root = Path(output_root)
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        self.template_dir = Path(__file__).parent / "templates" / "build"
        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            trim_blocks=True,
            lstrip_blocks=True
        )
    
    def generate_build_configs(self, version: str = "1.0.0"):
        """生成所有语言的构建配置文件"""
        languages_config = self.config.get('languages', {})
        
        # Java - Maven pom.xml
        if languages_config.get('java', {}).get('enabled', True):
            self._generate_java_build_config(version, languages_config.get('java', {}))
        
        # Python - setup.py
        if languages_config.get('python', {}).get('enabled', True):
            self._generate_python_build_config(version, languages_config.get('python', {}))
        
        # Go - go.mod
        if languages_config.get('go', {}).get('enabled', True):
            self._generate_go_build_config(version, languages_config.get('go', {}))
        
    
    def _generate_java_build_config(self, version: str, java_config: Dict[str, Any]):
        """生成 Java Maven 构建配置"""
        try:
            template = self.env.get_template('pom.xml.j2')
            java_output = java_config.get('output_dir', 'java/src/main/java')
            java_dir = self.output_root / 'java'
            java_dir.mkdir(parents=True, exist_ok=True)
            
            # 检查是否有 lombok 依赖
            dependencies = java_config.get('dependencies', [])
            has_lombok = any('lombok' in dep.lower() for dep in dependencies)
            
            # 获取 SDK 名称，默认为 osim-sdk-java
            sdk_name = java_config.get('sdk_name', 'osim-sdk-java')
            
            content = template.render(
                version=version,
                java_version=java_config.get('java_version', '17'),
                lombok=has_lombok,
                sdk_name=sdk_name
            )
            
            pom_path = java_dir / 'pom.xml'
            with open(pom_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            self.logger.info(f"✅ 生成 Java 构建配置: {pom_path}")
        except Exception as e:
            self.logger.error(f"生成 Java 构建配置失败: {e}")
            raise
    
    def _generate_python_build_config(self, version: str, python_config: Dict[str, Any]):
        """生成 Python setup.py"""
        try:
            template = self.env.get_template('setup.py.j2')
            python_output = python_config.get('output_dir', 'python/osim_sdk')
            python_dir = self.output_root / 'python'
            python_dir.mkdir(parents=True, exist_ok=True)
            
            # 确定 Python 版本支持
            python_version = python_config.get('python_version', '3.8')
            python_versions = ['3.8', '3.9', '3.10', '3.11', '3.12']
            # 只包含 >= 配置版本的版本号
            min_version = float(python_version)
            python_versions = [v for v in python_versions if float(v) >= min_version]
            
            # 获取 SDK 名称，默认为 osim-sdk-python
            sdk_name = python_config.get('sdk_name', 'osim-sdk-python')
            
            content = template.render(
                package_name=python_config.get('package_prefix', 'osim_sdk'),
                sdk_name=sdk_name,
                version=version,
                python_version=python_version,
                python_versions=python_versions
            )
            
            setup_path = python_dir / 'setup.py'
            with open(setup_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # 生成 README.md（如果不存在）
            readme_path = python_dir / 'README.md'
            if not readme_path.exists():
                with open(readme_path, 'w', encoding='utf-8') as f:
                    f.write(f"# OSIM SDK Python\n\nAuto-generated Python SDK for OSIM.\n\n## Installation\n\n```bash\npip install -e .\n```\n")
            
            self.logger.info(f"✅ 生成 Python 构建配置: {setup_path}")
        except Exception as e:
            self.logger.error(f"生成 Python 构建配置失败: {e}")
            raise
    
    def _generate_go_build_config(self, version: str, go_config: Dict[str, Any]):
        """生成 Go go.mod"""
        try:
            template = self.env.get_template('go.mod.j2')
            go_output = go_config.get('output_dir', 'go/osim')
            go_dir = self.output_root / 'go'
            go_dir.mkdir(parents=True, exist_ok=True)
            
            content = template.render(
                module_name=go_config.get('module_name', 'github.com/osim/sdk-go'),
                go_version=go_config.get('go_version', '1.20')
            )
            
            go_mod_path = go_dir / 'go.mod'
            with open(go_mod_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            self.logger.info(f"✅ 生成 Go 构建配置: {go_mod_path}")
        except Exception as e:
            self.logger.error(f"生成 Go 构建配置失败: {e}")
            raise
    
    def build_java(self) -> bool:
        """构建 Java SDK (Maven)"""
        java_dir = self.output_root / 'java'
        pom_path = java_dir / 'pom.xml'
        
        if not pom_path.exists():
            self.logger.error(f"pom.xml 不存在: {pom_path}")
            return False
        
        import subprocess
        try:
            self.logger.info("🔨 开始构建 Java SDK...")
            result = subprocess.run(
                ['mvn', 'clean', 'package', '-DskipTests'],
                cwd=java_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                self.logger.info("✅ Java SDK 构建成功")
                # 查找生成的 jar 文件
                target_dir = java_dir / 'target'
                if target_dir.exists():
                    # 查找主 jar 文件（排除 sources 和 javadoc）
                    jars = [f for f in target_dir.glob('*.jar') 
                           if not f.name.endswith('-sources.jar') 
                           and not f.name.endswith('-javadoc.jar')]
                    if jars:
                        main_jar = jars[0]
                        self.logger.info(f"   生成的文件: {main_jar.name}")
                        self.logger.info(f"   文件路径: {main_jar}")
                        # 显示文件大小
                        size_mb = main_jar.stat().st_size / (1024 * 1024)
                        self.logger.info(f"   文件大小: {size_mb:.2f} MB")
                return True
            else:
                self.logger.error(f"❌ Java SDK 构建失败:\n{result.stderr}")
                return False
        except FileNotFoundError:
            self.logger.error("❌ 未找到 Maven (mvn)，请先安装 Maven")
            self.logger.error("   安装方法:")
            self.logger.error("   - macOS: brew install maven")
            self.logger.error("   - Ubuntu/Debian: sudo apt-get install maven")
            self.logger.error("   - CentOS/RHEL: sudo yum install maven")
            self.logger.error("   - Windows: 从 https://maven.apache.org/download.cgi 下载安装")
            self.logger.warning("   提示: Java SDK 构建是可选的，如果不需要可以跳过")
            return False
        except Exception as e:
            self.logger.error(f"❌ 构建 Java SDK 时出错: {e}")
            return False
    
    def build_python(self) -> bool:
        """构建 Python SDK (wheel/sdist)"""
        python_dir = self.output_root / 'python'
        setup_path = python_dir / 'setup.py'
        
        if not setup_path.exists():
            self.logger.error(f"setup.py 不存在: {setup_path}")
            return False
        
        import subprocess
        try:
            self.logger.info("🔨 开始构建 Python SDK...")
            
            # 检查是否有 setuptools 和 build
            check_setuptools = subprocess.run(
                ['python3', '-c', 'import setuptools'],
                capture_output=True,
                text=True
            )
            check_build = subprocess.run(
                ['python3', '-c', 'import build'],
                capture_output=True,
                text=True
            )
            
            if check_setuptools.returncode != 0 or check_build.returncode != 0:
                self.logger.warning("⚠️  缺少构建依赖，尝试安装...")
                # 尝试多种安装方式
                install_commands = [
                    ['pip3', 'install', '--user', 'setuptools', 'wheel', 'build'],
                    ['pip', 'install', '--user', 'setuptools', 'wheel', 'build'],
                    ['python3', '-m', 'pip', 'install', '--user', 'setuptools', 'wheel', 'build'],
                ]
                
                installed = False
                for cmd in install_commands:
                    try:
                        install_result = subprocess.run(
                            cmd,
                            capture_output=True,
                            text=True,
                            timeout=60
                        )
                        if install_result.returncode == 0:
                            installed = True
                            self.logger.info("✅ 构建依赖安装成功")
                            break
                    except (FileNotFoundError, subprocess.TimeoutExpired):
                        continue
                
                if not installed:
                    self.logger.error("❌ 无法自动安装构建依赖")
                    self.logger.error("   请手动运行以下命令之一:")
                    self.logger.error("   - pip3 install setuptools wheel build")
                    self.logger.error("   - pip install setuptools wheel build")
                    self.logger.error("   - python3 -m pip install setuptools wheel build")
                    return False
            
            # 尝试使用 build 模块（推荐方式）
            build_result = subprocess.run(
                ['python3', '-m', 'build'],
                cwd=python_dir,
                capture_output=True,
                text=True
            )
            
            if build_result.returncode == 0:
                self.logger.info("✅ Python SDK 构建成功")
                # 查找生成的文件
                dist_dir = python_dir / 'dist'
                if dist_dir.exists():
                    files = list(dist_dir.glob('*'))
                    if files:
                        wheel_files = [f for f in files if f.suffix == '.whl']
                        sdist_files = [f for f in files if f.suffix == '.tar.gz']
                        if wheel_files:
                            self.logger.info(f"   生成的文件: {', '.join(f.name for f in wheel_files)}")
                            for f in wheel_files:
                                size_mb = f.stat().st_size / (1024 * 1024)
                                self.logger.info(f"     {f.name}: {size_mb:.2f} MB")
                        if sdist_files:
                            self.logger.info(f"   源码包: {', '.join(f.name for f in sdist_files)}")
                return True
            
            # 如果 build 模块不可用，回退到 setup.py
            self.logger.info("尝试使用 setup.py 构建...")
            result = subprocess.run(
                ['python3', 'setup.py', 'sdist', 'bdist_wheel'],
                cwd=python_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                self.logger.info("✅ Python SDK 构建成功")
                # 查找生成的文件
                dist_dir = python_dir / 'dist'
                if dist_dir.exists():
                    files = list(dist_dir.glob('*'))
                    if files:
                        wheel_files = [f for f in files if f.suffix == '.whl']
                        sdist_files = [f for f in files if f.suffix == '.tar.gz']
                        if wheel_files:
                            self.logger.info(f"   生成的文件: {', '.join(f.name for f in wheel_files)}")
                            for f in wheel_files:
                                size_mb = f.stat().st_size / (1024 * 1024)
                                self.logger.info(f"     {f.name}: {size_mb:.2f} MB")
                        if sdist_files:
                            self.logger.info(f"   源码包: {', '.join(f.name for f in sdist_files)}")
                return True
            else:
                self.logger.error(f"❌ Python SDK 构建失败:\n{result.stderr}")
                if "setuptools" in result.stderr.lower():
                    self.logger.error("提示: 请运行 'pip install setuptools wheel' 安装构建工具")
                return False
        except FileNotFoundError:
            self.logger.error("❌ 未找到 python3，请确保 Python 已安装")
            self.logger.error("   安装方法:")
            self.logger.error("   - macOS: brew install python3")
            self.logger.error("   - Ubuntu/Debian: sudo apt-get install python3 python3-pip")
            self.logger.error("   - CentOS/RHEL: sudo yum install python3 python3-pip")
            self.logger.error("   - Windows: 从 https://www.python.org/downloads/ 下载安装")
            self.logger.warning("   提示: Python SDK 构建是可选的，如果不需要可以跳过")
            return False
        except Exception as e:
            self.logger.error(f"❌ 构建 Python SDK 时出错: {e}")
            return False
    
    def build_go(self) -> bool:
        """验证 Go SDK 代码（可选，仅用于检查语法错误）"""
        go_dir = self.output_root / 'go'
        go_mod_path = go_dir / 'go.mod'
        
        if not go_mod_path.exists():
            self.logger.error(f"go.mod 不存在: {go_mod_path}")
            return False
        
        import subprocess
        try:
            self.logger.info("🔍 验证 Go SDK 代码（可选）...")
            # 先运行 go mod tidy 整理依赖
            tidy_result = subprocess.run(
                ['go', 'mod', 'tidy'],
                cwd=go_dir,
                capture_output=True,
                text=True
            )
            if tidy_result.returncode != 0:
                self.logger.warning(f"go mod tidy 警告: {tidy_result.stderr}")
            
            # 验证代码编译（仅用于检查语法错误，不生成二进制文件）
            result = subprocess.run(
                ['go', 'build', './...'],
                cwd=go_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                self.logger.info("✅ Go SDK 代码验证通过")
                self.logger.info("   Go SDK 已准备好分发，用户可以使用 'go get' 或 'go mod' 安装")
                return True
            else:
                self.logger.warning(f"⚠️  Go SDK 代码验证失败（不影响分发）:\n{result.stderr}")
                self.logger.info("   提示: Go SDK 只需生成 go.mod 和源代码即可分发")
                self.logger.info("   构建失败不影响分发，但建议修复代码错误后再分发")
                return True  # 验证失败不影响分发
        except FileNotFoundError:
            self.logger.warning("⚠️  未找到 Go 编译器，跳过代码验证")
            self.logger.info("   Go SDK 已生成 go.mod 和源代码，可以正常分发")
            self.logger.info("   用户可以使用 'go get' 或 'go mod' 安装")
            return True  # 不强制要求 Go 编译器
        except Exception as e:
            self.logger.warning(f"⚠️  Go SDK 代码验证时出错: {e}")
            self.logger.info("   Go SDK 已生成 go.mod 和源代码，可以正常分发")
            return True  # 验证失败不影响分发


class ConfigLoader:
    """配置文件加载器"""
    
    @staticmethod
    def load_config(config_path: Optional[Path] = None) -> Dict[str, Any]:
        """加载配置文件"""
        if config_path is None:
            config_path = Path(__file__).parent / "config" / "generator.yaml"
        
        config_path = Path(config_path)
        if not config_path.exists():
            logging.warning(f"配置文件不存在: {config_path}, 使用默认配置")
            return {}
        
        if not HAS_YAML:
            logging.warning("PyYAML 未安装，无法加载 YAML 配置文件，使用默认配置")
            logging.warning("请运行: pip install PyYAML")
            return {}
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f) or {}
                logging.info(f"成功加载配置文件: {config_path}")
                return config
        except Exception as e:
            logging.error(f"加载配置文件失败: {e}")
            return {}


class SDKGenerator:
    """SDK 生成器主类"""
    
    def __init__(self, schema_root: str, output_root: str, template_root: str, 
                 config: Optional[Dict[str, Any]] = None, logger: Optional[logging.Logger] = None,
                 update_schemas: bool = False):
        self.schema_root = Path(schema_root)
        self.output_root = Path(output_root)
        self.template_root = Path(template_root)
        self.config = config or {}
        self.logger = logger or logging.getLogger(__name__)
        
        # 从配置获取 schema 仓库信息
        schema_config = self.config.get('schema', {})
        schema_repo = schema_config.get('repo', SchemaManager.DEFAULT_REPO)
        schema_branch = schema_config.get('branch', SchemaManager.DEFAULT_BRANCH)
        schema_path = schema_config.get('path', SchemaManager.DEFAULT_SCHEMA_PATH)
        
        # 确保 schemas 存在（如果不存在或需要更新，从 GitHub 获取）
        schema_manager = SchemaManager(
            self.schema_root,
            repo=schema_repo,
            branch=schema_branch,
            schema_path=schema_path,
            logger=self.logger
        )
        
        if not schema_manager.ensure_schemas(force_update=update_schemas):
            raise ValueError(f"无法获取或更新 Schema 目录: {self.schema_root}")
        
        # 验证路径
        if not self.schema_root.exists():
            raise ValueError(f"Schema 目录不存在: {self.schema_root}")
        if not self.template_root.exists():
            raise ValueError(f"模板目录不存在: {self.template_root}")
        
        # 创建输出目录
        self.output_root.mkdir(parents=True, exist_ok=True)
        
        # 初始化解析器
        self.parser = SchemaParser(self.schema_root, self.logger)
        
        # 从配置获取输出路径，或使用默认值
        languages_config = self.config.get('languages', {})
        java_output = languages_config.get('java', {}).get('output_dir', 
            'java/src/main/java')
        python_output = languages_config.get('python', {}).get('output_dir',
            'python/osim_sdk')
        go_output = languages_config.get('go', {}).get('output_dir',
            'go/osim')
        
        # 初始化各语言生成器
        self.generators = {
            Language.JAVA: JavaGenerator(
                self.template_root / "java",
                self.output_root / java_output,
                self.config,
                self.logger
            ),
            Language.PYTHON: PythonGenerator(
                self.template_root / "python",
                self.output_root / python_output,
                self.config,
                self.logger
            ),
            Language.GO: GoGenerator(
                self.template_root / "go",
                self.output_root / go_output,
                self.config,
                self.logger
            )
        }
        
        # 初始化构建管理器
        self.build_manager = BuildManager(self.output_root, self.config, self.logger)
    
    def generate_all(self, languages: List[Language] = None):
        """生成所有或指定语言的 SDK"""
        if languages is None:
            languages = list(Language)
        
        # 应用过滤规则
        filters = self.config.get('filters', {})
        include_groups = filters.get('include_groups', [])
        exclude_groups = filters.get('exclude_groups', [])
        
        self.logger.info("=" * 70)
        self.logger.info("🚀 开始生成 SDK")
        self.logger.info("=" * 70)
        
        # 步骤 1-3: 解析 schemas
        schemas = self.parser.discover_all_schemas()
        
        # 应用分组过滤
        if include_groups:
            before_count = len(schemas)
            schemas = [s for s in schemas if s.group in include_groups]
            self.logger.info(f"   应用包含分组过滤: {include_groups} ({before_count} -> {len(schemas)} 个)")
        if exclude_groups:
            before_count = len(schemas)
            schemas = [s for s in schemas if s.group not in exclude_groups]
            self.logger.info(f"   应用排除分组过滤: {exclude_groups} ({before_count} -> {len(schemas)} 个)")
        
        if not schemas:
            self.logger.warning("⚠️  没有找到任何 schema 文件，请检查配置和路径")
            return
        
        # 步骤 4: 生成各语言 SDK
        self.logger.info(f"\n📝 步骤 4/5: 生成 SDK 代码...")
        enabled_languages = [lang for lang in languages 
                           if self.config.get('languages', {}).get(lang.value, {}).get('enabled', True)]
        
        for idx, lang in enumerate(enabled_languages, 1):
            lang_config = self.config.get('languages', {}).get(lang.value, {})
            if not lang_config.get('enabled', True):
                self.logger.info(f"   跳过 {lang.value.upper()} (已禁用)")
                continue
            
            self.logger.info(f"\n   [{idx}/{len(enabled_languages)}] 生成 {lang.value.upper()} SDK...")
            try:
                generator = self.generators[lang]
                generator.generate(schemas)
                # 生成元数据
                self.logger.info(f"   生成 {lang.value.upper()} 元数据...")
                generator.generate_metadata(self.parser)
                self.logger.info(f"   ✅ {lang.value.upper()} SDK 生成完成!")
            except Exception as e:
                self.logger.error(f"   ✗ 生成 {lang.value.upper()} SDK 失败: {e}")
                raise
        
        self.logger.info(f"\n✅ 步骤 4/5 完成: 所有 SDK 代码生成完成!")
    
    def generate_language(self, language: Language):
        """生成指定语言的 SDK"""
        self.generate_all([language])
    
    def generate_build_configs(self, version: str = "1.0.0"):
        """生成所有语言的构建配置文件"""
        self.logger.info("📝 生成构建配置文件...")
        self.build_manager.generate_build_configs(version)
        self.logger.info("✨ 构建配置文件生成完成!")
    
    def build(self, languages: List[Language] = None, build_configs: bool = True, version: str = "1.0.0"):
        """构建和打包 SDK"""
        if languages is None:
            languages = list(Language)
        
        self.logger.info("=" * 70)
        self.logger.info("🔨 开始构建和打包 SDK")
        self.logger.info("=" * 70)
        
        # 生成构建配置文件
        if build_configs:
            self.logger.info("\n📝 步骤 1/2: 生成构建配置文件...")
            self.generate_build_configs(version)
            self.logger.info("✅ 构建配置文件生成完成!")
        
        # 执行构建
        self.logger.info(f"\n🔨 步骤 2/2: 构建和打包 SDK...")
        results = {}
        enabled_languages = [lang for lang in languages 
                           if self.config.get('languages', {}).get(lang.value, {}).get('enabled', True)]
        
        for idx, lang in enumerate(enabled_languages, 1):
            lang_config = self.config.get('languages', {}).get(lang.value, {})
            if not lang_config.get('enabled', True):
                self.logger.info(f"   跳过 {lang.value.upper()} (已禁用)")
                continue
            
            self.logger.info(f"\n   [{idx}/{len(enabled_languages)}] 构建 {lang.value.upper()} SDK...")
            if lang == Language.JAVA:
                results[lang] = self.build_manager.build_java()
            elif lang == Language.PYTHON:
                results[lang] = self.build_manager.build_python()
            elif lang == Language.GO:
                results[lang] = self.build_manager.build_go()
        
        # 汇总结果
        success_count = sum(1 for v in results.values() if v)
        total_count = len(results)
        
        self.logger.info("\n" + "=" * 70)
        self.logger.info(f"📊 构建完成: {success_count}/{total_count} 个 SDK 构建成功")
        self.logger.info("=" * 70)
        
        return all(results.values()) if results else False


def setup_logging(log_level: str = 'INFO', config: Optional[Dict[str, Any]] = None):
    """设置日志系统"""
    if config:
        log_level = config.get('global', {}).get('log_level', log_level)
    
    level = getattr(logging, log_level.upper(), logging.INFO)
    
    # 配置日志格式（简化格式，更易读）
    log_format = '%(asctime)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    # 获取根 logger 并重新配置
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # 清除现有处理器
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 添加新的处理器
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(log_format, date_format))
    root_logger.addHandler(handler)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='OSIM Schema SDK Generator - 从 JSON Schema 自动生成多语言 SDK',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 生成所有语言的 SDK（自动从 GitHub 获取 schemas）
  python sdk_generator_main.py
  
  # 只生成 Python SDK
  python sdk_generator_main.py --lang python
  
  # 强制更新 schemas
  python sdk_generator_main.py --update-schemas
  
  # 使用自定义路径
  python sdk_generator_main.py --schemas ./my_schemas --output ./my_output
        """
    )
    parser.add_argument('--schemas', default='./schemas', 
                       help='Schemas 目录路径 (默认: ./schemas)')
    parser.add_argument('--output', default='./output', 
                       help='输出目录路径 (默认: ./output)')
    parser.add_argument('--templates', default='./templates', 
                       help='模板目录路径 (默认: ./templates)')
    parser.add_argument('--config', default=None,
                       help='配置文件路径 (默认: ./config/generator.yaml)')
    parser.add_argument('--lang', choices=['java', 'python', 'go', 'all'],
                       default='all', help='指定生成的语言 (默认: all)')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default='INFO', help='日志级别 (默认: INFO)')
    parser.add_argument('--build', action='store_true',
                       help='生成代码后自动构建和打包 SDK')
    parser.add_argument('--build-only', action='store_true',
                       help='只构建和打包，不生成代码（需要先运行生成）')
    parser.add_argument('--build-configs', action='store_true',
                       help='只生成构建配置文件，不执行构建')
    parser.add_argument('--version', default='1.0.0',
                       help='SDK 版本号 (默认: 1.0.0)')
    parser.add_argument('--update-schemas', action='store_true',
                       help='强制从 GitHub 更新 schemas')
    
    args = parser.parse_args()
    
    # 先设置基础日志（在加载配置之前，确保能看到错误信息）
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True  # 强制重新配置，避免重复配置问题
    )
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 70)
    logger.info("🚀 OSIM SDK Generator 启动")
    logger.info("=" * 70)
    
    # 加载配置
    config_path = Path(args.config) if args.config else None
    config = ConfigLoader.load_config(config_path)
    
    # 重新设置日志（使用配置文件中的日志级别）
    setup_logging(args.log_level, config)
    logger = logging.getLogger(__name__)
    
    logger.info(f"📋 配置信息:")
    logger.info(f"   Schema 目录: {args.schemas}")
    logger.info(f"   输出目录: {args.output}")
    logger.info(f"   模板目录: {args.templates}")
    logger.info(f"   语言: {args.lang}")
    logger.info(f"   版本: {args.version}")
    if args.build:
        logger.info(f"   构建: 是")
    logger.info("")
    
    try:
        # 创建生成器
        generator = SDKGenerator(
            args.schemas, 
            args.output, 
            args.templates,
            config,
            logger,
            update_schemas=args.update_schemas
        )
        
        # 处理构建配置生成
        if args.build_configs:
            generator.generate_build_configs(args.version)
            logger.info("\n🎉 构建配置文件生成完成!")
            return
        
        # 处理只构建模式
        if args.build_only:
            if args.lang == 'all':
                languages = list(Language)
            else:
                languages = [Language(args.lang)]
            success = generator.build(languages, build_configs=False, version=args.version)
            if success:
                logger.info("\n🎉 所有 SDK 构建完成!")
            else:
                logger.error("\n❌ 部分 SDK 构建失败")
                sys.exit(1)
            return
        
        # 生成 SDK
        if args.lang == 'all':
            generator.generate_all()
        else:
            lang = Language(args.lang)
            generator.generate_language(lang)
        
        logger.info("\n🎉 所有 SDK 生成完成!")
        
        # 如果需要构建
        if args.build:
            if args.lang == 'all':
                languages = list(Language)
            else:
                languages = [Language(args.lang)]
            success = generator.build(languages, build_configs=True, version=args.version)
            if success:
                logger.info("\n🎉 所有 SDK 构建完成!")
            else:
                logger.error("\n❌ 部分 SDK 构建失败")
                sys.exit(1)
    except KeyboardInterrupt:
        logger.warning("\n⚠️  用户中断操作")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n❌ 生成失败: {e}", exc_info=args.log_level == 'DEBUG')
        sys.exit(1)


if __name__ == '__main__':
    main()
