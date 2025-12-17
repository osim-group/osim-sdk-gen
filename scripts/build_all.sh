#!/bin/bash
# OSIM SDK 全量构建脚本

set -e  # 遇到错误立即退出

VERSION=${1:-"1.0.0"}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

echo "=========================================="
echo "OSIM SDK 构建脚本"
echo "版本: $VERSION"
echo "=========================================="
echo ""

# 检查 Python 环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到 python3"
    exit 1
fi

# 生成 SDK 代码
echo "📝 步骤 1: 生成 SDK 代码..."
python3 sdk_generator_main.py
echo "✅ SDK 代码生成完成"
echo ""

# 生成构建配置
echo "📝 步骤 2: 生成构建配置文件..."
python3 sdk_generator_main.py --build-configs --version "$VERSION"
echo "✅ 构建配置生成完成"
echo ""

# 构建 Java SDK
if command -v mvn &> /dev/null; then
    echo "🔨 步骤 3: 构建 Java SDK..."
    cd output/java
    if [ -f "pom.xml" ]; then
        mvn clean package -DskipTests
        echo "✅ Java SDK 构建完成"
    else
        echo "⚠️  跳过 Java SDK (pom.xml 不存在)"
    fi
    cd "$PROJECT_ROOT"
else
    echo "⚠️  跳过 Java SDK (Maven 未安装)"
fi
echo ""

# 构建 Python SDK
echo "🔨 步骤 4: 构建 Python SDK..."
cd output/python
if [ -f "setup.py" ]; then
    if command -v python3 -m build &> /dev/null || python3 -c "import build" 2>/dev/null; then
        python3 -m build
        echo "✅ Python SDK 构建完成"
    else
        echo "⚠️  跳过 Python SDK (build 模块未安装，运行: pip install build)"
    fi
else
    echo "⚠️  跳过 Python SDK (setup.py 不存在)"
fi
cd "$PROJECT_ROOT"
echo ""

# 构建 Go SDK
if command -v go &> /dev/null; then
    echo "🔨 步骤 5: 构建 Go SDK..."
    cd output/go
    if [ -f "go.mod" ]; then
        go mod tidy
        go build ./...
        echo "✅ Go SDK 构建完成"
    else
        echo "⚠️  跳过 Go SDK (go.mod 不存在)"
    fi
    cd "$PROJECT_ROOT"
else
    echo "⚠️  跳过 Go SDK (Go 未安装)"
fi
echo ""

# 构建 C++ SDK
if command -v cmake &> /dev/null; then
    echo "🔨 步骤 6: 构建 C++ SDK..."
    cd output/cpp
    if [ -f "CMakeLists.txt" ]; then
        mkdir -p build
        cd build
        cmake ..
        cmake --build .
        echo "✅ C++ SDK 构建完成"
    else
        echo "⚠️  跳过 C++ SDK (CMakeLists.txt 不存在)"
    fi
    cd "$PROJECT_ROOT"
else
    echo "⚠️  跳过 C++ SDK (CMake 未安装)"
fi
echo ""

echo "=========================================="
echo "🎉 构建流程完成!"
echo "=========================================="
echo ""
echo "生成的文件位置:"
echo "  Java:   output/java/target/"
echo "  Python: output/python/dist/"
echo "  Go:     output/go/ (可执行文件)"
echo "  C++:    output/cpp/build/"

