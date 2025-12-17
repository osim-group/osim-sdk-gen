# OSIM Schema SDK Generator

一个强大的多语言 SDK 自动生成工具,可以从 OSIM Schemas 定义自动生成 Java、Python、Go 的数据模型代码。

**项目地址**: [https://github.com/osim-group/osim-sdk-gen](https://github.com/osim-group/osim-sdk-gen)

## 📋 目录

- [特性](#特性)
- [架构设计](#架构设计)
- [快速开始](#快速开始)
- [目录结构](#目录结构)
- [使用说明](#使用说明)
- [SDK 使用案例](#-sdk-使用案例)
- [模板定制](#模板定制)
- [扩展新语言](#扩展新语言)

## ✨ 特性

- 🚀 **多语言支持**: 一次配置,生成 Java、Python、Go 三种语言的 SDK
- 🔄 **自动化**: 全自动解析 Schema 并生成代码,无需手动编写
- 🎨 **模板驱动**: 基于 Jinja2 模板引擎,易于定制和维护
- 📦 **完整功能**: 
  - 自动生成数据类/结构体
  - 枚举类型支持
  - JSON 序列化/反序列化
  - Builder 模式
  - 字段验证
  - 文档注释
- 🔧 **可扩展**: 插件式架构,轻松添加新语言支持
- 📝 **类型安全**: 严格的类型映射,保证代码质量

## 🏗️ 架构设计

### 核心模块

```
┌─────────────────────────────────────────────────┐
│              SDK Generator 主程序                │
└─────────────────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│Schema Parser │ │ Type Mapper  │ │Code Generator│
│  解析器      │ │  类型映射器  │ │  代码生成器  │
└──────────────┘ └──────────────┘ └──────────────┘
        │                               │
        ▼                               ▼
┌──────────────────────────────────────────────────┐
│              Schema 定义 (JSON)                   │
│  - groups.json                                   │
│  - categories.json                               │
│  - field definitions                             │
└──────────────────────────────────────────────────┘
                                        │
                    ┌───────────────────┼───────────────────┐
                    ▼                   ▼                   ▼
            ┌───────────────┐   ┌───────────────┐   ┌───────────────┐
            │ Java Template │   │Python Template│   │  Go Template  │
            │   .java.j2    │   │   .py.j2      │   │   .go.j2      │
            └───────────────┘   └───────────────┘   └───────────────┘
                    │                   │                   │
                    └───────────────────┴───────────────────┘
                                        ▼
                            ┌───────────────────────┐
                            │   生成的 SDK 代码     │
                            │  - Java Classes       │
                            │  - Python Modules     │
                            │  - Go Packages        │
                            └───────────────────────┘
```

### 数据流转

1. **Schema 解析阶段**
   - 读取 groups.json 获取分组信息
   - 遍历各分组目录,读取 categories.json
   - 解析每个 schema JSON 文件,提取字段定义

2. **中间表示**
   - SchemaDefinition: 包含 group, category, title, fields
   - FieldDefinition: 包含 name, type, requirement, enum等信息

3. **代码生成阶段**
   - 类型映射: valid_type → 目标语言类型
   - 模板渲染: 使用 Jinja2 渲染代码模板
   - 文件输出: 按语言规范组织目录结构

## 🚀 快速开始

### 前置要求

- Python 3.8 或更高版本
- pip 包管理器
- （可选）Git - 用于从 GitHub 获取 schemas（如果没有 Git，程序会自动下载 zip 文件）

```bash
# 检查 Python 版本
python --version

# 安装依赖
pip install jinja2
# 或使用 requirements.txt 安装所有依赖
pip install -r requirements.txt
```

### 安装

```bash
# 克隆仓库
git clone https://github.com/osim-group/osim-sdk-gen.git
cd osim-sdk-gen

# 安装依赖
pip install -r requirements.txt
```

### 基本使用

```bash
# 生成所有语言的 SDK（自动从 GitHub 获取 schemas）
python sdk_generator_main.py

# 只生成 Python SDK
python sdk_generator_main.py --lang python

# 只生成 Java SDK
python sdk_generator_main.py --lang java

# 强制更新 schemas（从 GitHub 重新获取）
python sdk_generator_main.py --update-schemas

# 指定自定义路径
python sdk_generator_main.py \
  --schemas /path/to/schemas \
  --output /path/to/output \
  --templates /path/to/templates
```

### 编译和打包

生成代码后，可以使用以下参数进行编译和打包：

```bash
# 生成代码后自动构建和打包所有 SDK
python sdk_generator_main.py --build

# 只生成构建配置文件（pom.xml, setup.py, go.mod 等），不执行编译
python sdk_generator_main.py --build-configs

# 只构建和打包，不生成代码（需要先运行生成）
python sdk_generator_main.py --build-only

# 生成代码并构建指定语言的 SDK
python sdk_generator_main.py --lang java --build

# 指定 SDK 版本号
python sdk_generator_main.py --build --version 1.2.0

# 组合使用：更新 schemas、生成代码并构建
python sdk_generator_main.py --update-schemas --build
```

**编译参数说明**:

- `--build`: 生成代码后自动构建和打包 SDK
  - Java: 使用 Maven 编译生成 JAR 包
  - Python: 使用 setuptools/build 生成 wheel 和 sdist 包
  - Go: 验证代码语法（不生成二进制文件）

- `--build-only`: 只执行构建，不生成代码
  - 适用于代码已生成，只需要重新编译的场景
  - 需要先运行代码生成，确保 `output/` 目录下有生成的代码

- `--build-configs`: 只生成构建配置文件
  - 生成 `pom.xml` (Java)、`setup.py` (Python)、`go.mod` (Go) 等
  - 不执行实际的编译操作
  - 适用于需要自定义构建配置的场景

- `--version`: 指定 SDK 版本号（默认: 1.0.0）
  - 用于构建配置文件中的版本信息
  - 影响生成的 JAR、wheel 包等文件名

**前置要求**:

- **Java SDK 构建**: 需要安装 Maven (`mvn`)
- **Python SDK 构建**: 需要安装 `setuptools`、`wheel`、`build` 包
- **Go SDK 构建**: 需要安装 Go 编译器（可选，仅用于验证代码）

### Schema 管理

**重要**: 本仓库不包含 schemas 文件。Schemas 会自动从 GitHub 仓库 [osim-group/osim-schema](https://github.com/osim-group/osim-schema) 获取。

- **首次运行**: 如果 `./schemas` 目录不存在，程序会自动从 GitHub 下载 schemas
- **自动更新**: 使用 `--update-schemas` 参数可以强制从 GitHub 更新 schemas
- **获取方式**: 
  - 优先使用 `git clone`（如果系统安装了 git）
  - 否则下载 zip 文件并解压

**配置 Schema 仓库**:

在 `config/generator.yaml` 中可以配置 schema 仓库信息：

```yaml
schema:
  # Schema 仓库（GitHub 仓库，格式：owner/repo）
  repo: "osim-group/osim-schema"
  # 分支名称
  branch: "main"
  # Schema 在仓库中的路径
  path: "schemas"
```

### 预期输出

```
output/
├── java/
│   └── src/main/java/com/osim/sdk/
│       ├── alert/
│       │   └── network_attack/
│       │       └── WebAttack.java
│       └── log/
│           └── network_session_audit/
│               └── HttpAudit.java
├── python/
│   └── osim_sdk/
│       ├── alert/
│       │   └── network_attack/
│       │       ├── __init__.py
│       │       └── web_attack.py
│       └── log/
│           └── network_session_audit/
│               ├── __init__.py
│               └── http_audit.py
└── go/
    └── osim/
        ├── alert/
        │   └── network_attack/
        │       └── web_attack.go
        └── log/
            └── network_session_audit/
                └── http_audit.go
```

## 📁 目录结构

```
osim-sdk-gen/
├── sdk_generator_main.py    # 主程序
├── setup.py                  # Python 包安装配置
├── requirements.txt          # Python 依赖
├── LICENSE                   # Apache 2.0 许可证
├── README.md                 # 本文档
├── config/                   # 配置文件目录
│   └── generator.yaml       # 生成器配置
├── generators/               # 代码生成器模块
│   ├── __init__.py          # 模块导出
│   ├── base.py              # 基类和通用类
│   ├── java_generator.py   # Java 生成器
│   ├── python_generator.py  # Python 生成器
│   ├── go_generator.py      # Go 生成器
│   └── README.md            # 扩展新语言指南
├── schemas/                  # Schema 定义目录（自动从 GitHub 获取，不在仓库中）
│   ├── groups.json
│   ├── alert/
│   │   ├── categories.json
│   │   └── network_attack/
│   │       └── web_attack.json
│   └── log/
│       ├── categories.json
│       └── network_session_audit/
│           └── http_audit.json
├── templates/               # 代码生成模板目录
│   ├── java/                # Java 模板
│   │   ├── class.java.j2
│   │   ├── groups.java.j2
│   │   └── categories.java.j2
│   ├── python/              # Python 模板
│   │   ├── dataclass.py.j2
│   │   ├── groups.py.j2
│   │   └── categories.py.j2
│   ├── go/                  # Go 模板
│   │   ├── struct.go.j2
│   │   ├── groups.go.j2
│   │   └── categories.go.j2
│   └── build/               # 构建配置文件模板
│       ├── pom.xml.j2       # Maven 配置
│       ├── setup.py.j2      # Python setup.py
│       └── go.mod.j2        # Go 模块配置
├── scripts/                  # 辅助脚本
│   └── build_all.sh         # 构建所有 SDK 的脚本
└── output/                   # 生成的代码输出目录（不在仓库中）
    ├── java/                # 生成的 Java SDK
    ├── python/              # 生成的 Python SDK
    └── go/                  # 生成的 Go SDK
```

**注意**: 
- `schemas/` 目录不在仓库中，首次运行时会自动从 GitHub 仓库 [osim-group/osim-schema](https://github.com/osim-group/osim-schema) 获取
- `output/` 目录不在仓库中，用于存放生成的 SDK 代码

## 📖 使用说明

### Schema 文件格式

每个 schema 文件应遵循以下格式:

```json
{
  "group": "alert",
  "category": "network_attack",
  "title": "web_attack",
  "label": "Web Attack",
  "description": "监控针对 Web 应用的攻击行为",
  "definitions": {
    "fieldName": {
      "label": "字段标签",
      "requirement": "REQUIRED",
      "description": "字段描述",
      "type": "string",
      "valid_type": "string_t",
      "enum": {
        "value1": {
          "label": "显示标签",
          "description": "值描述"
        }
      }
    }
  }
}
```

### 字段要求级别

- `REQUIRED`: 必填字段
- `RECOMMENDED`: 推荐字段
- `OPTIONAL`: 可选字段

### 支持的数据类型

| valid_type        | Java         | Python   | Go        |
|-------------------|--------------|----------|-----------|
| string_t          | String       | str      | string    |
| integer_t         | Integer      | int      | int       |
| long_t            | Long         | int      | int64     |
| float_t           | Float        | float    | float32   |
| double_t          | Double       | float    | float64   |
| boolean_t         | Boolean      | bool     | bool      |
| datetime_string_t | String       | str      | string    |
| ip_t              | String       | str      | string    |
| mac_t             | String       | str      | string    |

## 💡 SDK 使用案例

### Java 使用案例

#### 1. 创建数据对象

```java
import com.osim.sdk.alert.anomalousbehavior.AccessAnomaly;
import com.osim.sdk.alert.anomalousbehavior.RequestMethodEnum;

// 创建 AccessAnomaly 对象
AccessAnomaly anomaly = new AccessAnomaly();
anomaly.setRequestMethod(RequestMethodEnum.GET);
anomaly.setResponseCode("200");
anomaly.setUserAgent("Mozilla/5.0");
```

#### 2. JSON 序列化/反序列化

```java
import com.fasterxml.jackson.databind.ObjectMapper;

ObjectMapper mapper = new ObjectMapper();

// 序列化为 JSON
String json = mapper.writeValueAsString(anomaly);
System.out.println(json);
// 输出: {"requestMethod":"GET","responseCode":"200","userAgent":"Mozilla/5.0"}

// 从 JSON 反序列化
AccessAnomaly fromJson = mapper.readValue(json, AccessAnomaly.class);
```

#### 3. 使用枚举类型

```java
import com.osim.sdk.alert.anomalousbehavior.RequestMethodEnum;

// 使用枚举值
RequestMethodEnum method = RequestMethodEnum.POST;
String methodValue = method.getValue(); // 获取原始值 "POST"

// 从字符串创建枚举
RequestMethodEnum fromString = RequestMethodEnum.fromValue("GET");
```

#### 4. 使用元数据类

```java
import com.osim.sdk.metadata.GroupsMetadata;
import com.osim.sdk.metadata.AlertCategoriesMetadata;

// 获取所有组信息
Map<String, GroupsMetadata.GroupInfo> groups = GroupsMetadata.getAllGroups();
for (String name : groups.keySet()) {
    GroupsMetadata.GroupInfo info = groups.get(name);
    System.out.println(name + ": " + info.getLabel());
    // 输出: alert: Alert, asset: Asset Management, ...
}

// 获取特定组信息
GroupsMetadata.GroupInfo alertGroup = GroupsMetadata.getGroup("alert");
System.out.println(alertGroup.getDescription());

// 获取分类信息
Map<String, AlertCategoriesMetadata.CategoryInfo> categories = 
    AlertCategoriesMetadata.getAllCategories();
AlertCategoriesMetadata.CategoryInfo category = 
    AlertCategoriesMetadata.getCategory("anomalous_behavior");
System.out.println(category.getLabel()); // 输出: Anomalous Behavior
```

### Python 使用案例

#### 1. 创建数据对象

```python
from osim_sdk.alert.anomalousbehavior.access_anomaly import AccessAnomaly, RequestMethodEnum

# 创建 AccessAnomaly 对象
anomaly = AccessAnomaly(
    request_method=RequestMethodEnum.GET,
    response_code="200",
    user_agent="Mozilla/5.0"
)
```

#### 2. JSON 序列化/反序列化

```python
import json

# 转换为字典
data_dict = anomaly.to_dict()
print(data_dict)
# 输出: {'requestMethod': 'GET', 'responseCode': '200', 'userAgent': 'Mozilla/5.0'}

# 序列化为 JSON 字符串
json_str = json.dumps(data_dict, ensure_ascii=False)
print(json_str)

# 从字典创建对象
from_dict = AccessAnomaly.from_dict(data_dict)
```

#### 3. 使用枚举类型

```python
from osim_sdk.alert.anomalousbehavior.access_anomaly import RequestMethodEnum

# 使用枚举值
method = RequestMethodEnum.POST
print(method.value)  # 输出: POST

# 枚举比较
if method == RequestMethodEnum.POST:
    print("POST method")
```

#### 4. 使用元数据类

```python
from osim_sdk.metadata.groups import GroupsMetadata
from osim_sdk.metadata.alert_categories import AlertCategoriesMetadata

# 获取所有组信息
groups = GroupsMetadata.get_all_groups()
for name, info in groups.items():
    print(f"{name}: {info.label}")
    # 输出: alert: Alert, asset: Asset Management, ...

# 获取特定组信息
alert_group = GroupsMetadata.get_group("alert")
print(alert_group.description)

# 获取分类信息
categories = AlertCategoriesMetadata.get_all_categories()
category = AlertCategoriesMetadata.get_category("anomalous_behavior")
print(category.label)  # 输出: Anomalous Behavior
```

### Go 使用案例

#### 1. 创建数据对象

```go
package main

import (
    "encoding/json"
    "fmt"
    "osim/alert/anomalousbehavior"
)

func main() {
    // 创建 AccessAnomaly 对象
    anomaly := &anomalousbehavior.AccessAnomaly{
        RequestMethod: anomalousbehavior.RequestMethodEnumGET,
        ResponseCode:  "200",
        UserAgent:     "Mozilla/5.0",
    }
}
```

#### 2. JSON 序列化/反序列化

```go
import "encoding/json"

// 序列化为 JSON
jsonData, err := json.Marshal(anomaly)
if err != nil {
    panic(err)
}
fmt.Println(string(jsonData))
// 输出: {"requestMethod":"GET","responseCode":"200","userAgent":"Mozilla/5.0"}

// 从 JSON 反序列化
var fromJson anomalousbehavior.AccessAnomaly
err = json.Unmarshal(jsonData, &fromJson)
if err != nil {
    panic(err)
}
```

#### 3. 使用枚举类型

```go
import "osim/alert/anomalousbehavior"

// 使用枚举值
method := anomalousbehavior.RequestMethodEnumPOST
fmt.Println(method.String()) // 输出: POST

// 枚举比较
if method == anomalousbehavior.RequestMethodEnumPOST {
    fmt.Println("POST method")
}
```

#### 4. 使用元数据类

```go
import (
    "osim/metadata"
    "fmt"
)

func main() {
    // 创建元数据实例
    groupsMeta := metadata.NewGroupsMetadata()
    
    // 获取所有组信息
    groups := groupsMeta.GetAllGroups()
    for name, info := range groups {
        fmt.Printf("%s: %s\n", name, info.Label)
    }
    
    // 获取特定组信息
    alertGroup, ok := groupsMeta.GetGroup("alert")
    if ok {
        fmt.Println(alertGroup.Description)
    }
    
    // 获取分类信息
    categoriesMeta := metadata.NewAlertCategoriesMetadata()
    category, ok := categoriesMeta.GetCategory("anomalous_behavior")
    if ok {
        fmt.Println(category.Label) // 输出: Anomalous Behavior
    }
}
```

### 完整示例：处理告警数据

#### Python 示例

```python
from osim_sdk.alert.anomalousbehavior.access_anomaly import AccessAnomaly, RequestMethodEnum
from osim_sdk.metadata.groups import GroupsMetadata
from osim_sdk.metadata.alert_categories import AlertCategoriesMetadata
import json

# 1. 查询元数据
print("=== 可用的组 ===")
groups = GroupsMetadata.get_all_groups()
for name, info in groups.items():
    print(f"{name}: {info.label} - {info.description}")

print("\n=== Alert 组的分类 ===")
categories = AlertCategoriesMetadata.get_all_categories()
for name, info in categories.items():
    print(f"{name}: {info.label}")

# 2. 创建告警对象
anomaly = AccessAnomaly(
    request_method=RequestMethodEnum.POST,
    response_code="403",
    user_agent="Mozilla/5.0",
    source_ip="192.168.1.100"
)

# 3. 序列化为 JSON
json_data = json.dumps(anomaly.to_dict(), ensure_ascii=False, indent=2)
print("\n=== 生成的 JSON ===")
print(json_data)

# 4. 从 JSON 反序列化
parsed = AccessAnomaly.from_dict(json.loads(json_data))
print(f"\n解析后的请求方法: {parsed.request_method.value}")
```

#### Java 示例

```java
import com.osim.sdk.alert.anomalousbehavior.AccessAnomaly;
import com.osim.sdk.alert.anomalousbehavior.RequestMethodEnum;
import com.osim.sdk.metadata.GroupsMetadata;
import com.osim.sdk.metadata.AlertCategoriesMetadata;
import com.fasterxml.jackson.databind.ObjectMapper;

public class AlertExample {
    public static void main(String[] args) throws Exception {
        // 1. 查询元数据
        System.out.println("=== 可用的组 ===");
        GroupsMetadata.getAllGroups().forEach((name, info) -> {
            System.out.println(name + ": " + info.getLabel() + " - " + info.getDescription());
        });
        
        System.out.println("\n=== Alert 组的分类 ===");
        AlertCategoriesMetadata.getAllCategories().forEach((name, info) -> {
            System.out.println(name + ": " + info.getLabel());
        });
        
        // 2. 创建告警对象
        AccessAnomaly anomaly = new AccessAnomaly();
        anomaly.setRequestMethod(RequestMethodEnum.POST);
        anomaly.setResponseCode("403");
        anomaly.setUserAgent("Mozilla/5.0");
        anomaly.setSourceIp("192.168.1.100");
        
        // 3. 序列化为 JSON
        ObjectMapper mapper = new ObjectMapper();
        String json = mapper.writerWithDefaultPrettyPrinter()
                           .writeValueAsString(anomaly);
        System.out.println("\n=== 生成的 JSON ===");
        System.out.println(json);
        
        // 4. 从 JSON 反序列化
        AccessAnomaly parsed = mapper.readValue(json, AccessAnomaly.class);
        System.out.println("\n解析后的请求方法: " + parsed.getRequestMethod().getValue());
    }
}
```

## 🎨 模板定制

### 修改现有模板

1. 找到对应语言的模板文件,如 `templates/java/class.java.j2`
2. 使用 Jinja2 语法编辑模板
3. 重新运行生成器查看效果

### Jinja2 可用变量

模板中可以使用的主要变量:

- `schema`: SchemaDefinition 对象
  - `schema.group`: 分组名
  - `schema.category`: 分类名
  - `schema.title`: 标题
  - `schema.class_name`: 生成的类名
  - `schema.fields`: 字段列表
- `field`: FieldDefinition 对象
  - `field.name`: 字段名
  - `field.label`: 显示标签
  - `field.type`: 原始类型
  - `field.valid_type`: 验证类型
  - `field.is_enum`: 是否枚举
  - `field.enum_values`: 枚举值字典

### 自定义过滤器

```python
# 在模板中使用
{{ field.valid_type|map_type }}  # 类型映射
```

## 🔧 扩展新语言

本工具采用模块化设计，各语言的生成器位于 `generators/` 目录下，便于扩展新语言支持。

### 快速开始

详细的扩展指南请参考 [generators/README.md](generators/README.md)

### 基本步骤

1. **在 `generators/base.py` 中添加语言枚举**
   ```python
   class Language(Enum):
       # ... 现有语言 ...
       RUST = "rust"  # 新语言
   ```

2. **在 `TypeMapper` 中添加类型映射**
   ```python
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

3. **创建新的生成器文件**
   
   在 `generators/` 目录下创建 `rust_generator.py`，继承 `CodeGenerator` 基类。

4. **在 `generators/__init__.py` 中导出**
   ```python
   from .rust_generator import RustGenerator
   ```

5. **在 `sdk_generator_main.py` 中注册**
   
   在 `SDKGenerator.__init__` 方法中添加新生成器到 `self.generators` 字典。

6. **创建模板文件**
   
   在 `templates/rust/` 目录下创建 Jinja2 模板文件。

7. **更新配置文件**
   
   在 `config/generator.yaml` 中添加新语言的配置项。

### 优势

- ✅ **模块化设计**: 每个语言独立文件，互不干扰
- ✅ **易于维护**: 修改某个语言的生成器不影响其他语言
- ✅ **快速扩展**: 只需创建新文件，无需修改现有代码
- ✅ **代码复用**: 基类提供通用功能，减少重复代码

更多详细信息请查看 [generators/README.md](generators/README.md)

## 🎯 最佳实践

### 1. Schema 设计原则

- 使用清晰的命名约定
- 提供详细的字段描述
- 合理使用枚举类型
- 明确字段要求级别

### 2. 代码生成策略

- 定期更新 schemas 后重新生成
- 使用版本控制跟踪生成的代码变化
- 不要手动修改生成的代码
- 使用扩展类继承生成的基类

### 3. 维护建议

- 保持模板的简洁性
- 定期审查生成的代码质量
- 为每种语言编写单元测试
- 记录自定义的模板修改

## 🐛 故障排查

### 常见问题

**Q: 生成的代码编译失败?**
A: 检查类型映射是否正确,模板语法是否有误。

**Q: 枚举值包含特殊字符?**
A: 模板中已处理常见特殊字符,如需支持更多,修改替换规则。

**Q: 如何处理循环引用?**
A: 当前版本不支持循环引用,需要手动调整 schema 结构。

**Q: 无法从 GitHub 获取 schemas?**
A: 
- 检查网络连接是否正常
- 确认 GitHub 仓库 [osim-group/osim-schema](https://github.com/osim-group/osim-schema) 可访问
- 如果使用代理,确保 git 或 HTTP 请求能正常访问 GitHub
- 尝试手动克隆仓库: `git clone https://github.com/osim-group/osim-schema.git`

**Q: 如何更新到最新版本?**
A: 
```bash
# 更新生成器代码
git pull origin main

# 更新 schemas
python sdk_generator_main.py --update-schemas
```

**Q: 依赖安装失败?**
A: 确保使用 Python 3.8+，并尝试使用虚拟环境:
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

## 📄 许可证

Apache License 2.0

Copyright 2025 Delin

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

## 🤝 贡献

欢迎提交 Issue 和 Pull Request!

**贡献方式**:
1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

**问题反馈**: 请在 [Issues](https://github.com/osim-group/osim-sdk-gen/issues) 中提交问题或建议。

---

## 📚 相关资源

- **Schema 仓库**: [osim-group/osim-schema](https://github.com/osim-group/osim-schema) - Schema 定义仓库
- **项目仓库**: [osim-group/osim-sdk-gen](https://github.com/osim-group/osim-sdk-gen) - 本仓库

---

**生成的代码示例:**

生成的 SDK 代码位于 `output/` 目录下，包含各语言的完整实现示例。
