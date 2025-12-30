# 3D Model Viewer

一个用Python实现的3D模型查看器，支持STL和OBJ格式文件的查看。

## 功能特点

- 支持STL和OBJ格式3D模型文件
- OpenGL硬件加速渲染
- 鼠标拖拽旋转模型
- 滚轮缩放
- 自动居中和缩放
- PyQt5图形界面

## 环境配置

### 创建conda环境

```bash
conda create -n stl_viewer python=3.9 -y
conda activate stl_viewer
```

### 安装依赖

```bash
pip install -r requirements.txt
```

## 运行方法

### 环境要求

⚠️ **重要**: 此应用程序需要图形桌面环境才能运行。请确保：

- 在Linux图形桌面环境中运行
- 或使用支持X11转发的SSH连接：`ssh -X username@hostname`
- DISPLAY环境变量已正确设置

### 方法1：使用启动脚本（推荐）

```bash
./run_viewer.sh
```

启动脚本会自动检查GUI环境并给出相应的提示。

### 方法2：手动运行

```bash
conda activate stl_viewer
python main.py
```

### 模型优化器（命令行工具）

项目包含一个独立的命令行模型优化器，用于减面操作：

```bash
# 基本用法
python src/model_optimizer.py input.stl output.stl

# 指定目标三角形数量
python src/model_optimizer.py input.stl output.stl -t 50000

# 强制覆盖输出文件
python src/model_optimizer.py input.stl output.stl -f

# 查看帮助
python src/model_optimizer.py --help
```

#### 参数说明

- `input`: 输入模型文件路径 (STL/OBJ)
- `output`: 输出模型文件路径 (STL/OBJ)
- `-t, --triangles`: 目标三角形数量 (默认: 50000)
- `-f, --force`: 强制覆盖输出文件

#### 示例

```bash
# 将复杂模型简化到1万个三角形
python src/model_optimizer.py models/gun.stl models/gun_simple.stl -t 10000 -f

# 将OBJ文件转换为简化版本
python src/model_optimizer.py models/sphere.obj models/sphere_simple.obj -t 100
```

## 使用方法

### 运行查看器

```bash
python main.py
```

### 界面说明

- **窗口尺寸**: 默认1200x800，最小800x600，提供更大的显示区域
- **工具栏**: 文件操作和视角控制按钮，采用现代化设计
- **状态栏**: 显示鼠标位置、模型信息和版本号
- **3D显示区域**: 主要模型渲染区域，带边框和背景色
- **进度条**: 加载大文件时显示进度，避免界面冻结

### 操作说明

- **打开文件**: 点击"📁 打开文件"按钮或使用菜单"文件 > 打开" (Ctrl+O)
- **旋转模型**: 在3D显示区域内鼠标左键拖拽
- **缩放模型**: 鼠标滚轮滚动
- **重置视角**: 点击"🔄 重置视角"按钮或使用菜单"视图 > 重置视角" (Ctrl+R)
- **查看信息**: 使用菜单"帮助 > 关于" (F1) 查看详细说明

## 支持的文件格式

### STL (STereoLithography)
- **用途**: 主要用于3D打印
- **格式**: 二进制和ASCII两种格式
- **特点**: 纯三角网格，无材质信息

### OBJ (Wavefront OBJ)
- **用途**: 通用3D模型交换格式
- **格式**: 文本格式
- **特点**: 支持顶点、法向量、纹理坐标

## 项目结构

```
stl_viewer/
├── main.py                 # 主入口文件
├── requirements.txt        # 依赖包列表
├── src/
│   ├── model_loader.py     # 模型加载器
│   ├── model_optimizer.py  # 模型优化器
│   ├── opengl_renderer.py  # OpenGL渲染器
│   └── main_window.py      # 主窗口GUI
├── models/                 # 示例模型文件
│   ├── cube.stl
│   └── sphere.obj
└── docs/
    └── 3d_formats_research.md  # 格式调研文档
```

## 技术实现

### 架构设计
- **模型加载层**: 抽象的ModelLoader类，支持不同格式的插件式加载
- **渲染层**: OpenGL渲染器，负责3D显示和变换
- **界面层**: PyQt5 GUI，处理用户交互

### 关键组件
- `Mesh`类: 统一的数据结构存储3D网格
- `STLLoader`/`OBJLoader`: 具体的文件格式解析器
- `OpenGLRenderer`: 3D渲染引擎
- `GLWidget`: OpenGL显示控件

## 开发计划

- [x] 调研3D文件格式
- [x] 设计查看器架构
- [x] 实现STL文件加载
- [x] 实现OBJ文件加载
- [x] 实现OpenGL渲染
- [x] 创建GUI界面
- [x] 添加交互功能
- [x] 测试各种模型文件
- [x] 界面美化和用户体验优化
- [x] 大模型性能优化和渲染加速
- [x] 智能网格简化算法
- [ ] 添加材质和纹理支持
- [ ] 优化渲染性能

## 故障排除

### 错误: "freeglut: ERROR: Function <glutSwapBuffers> called with no current window defined"

**原因**: 在非GUI环境中尝试运行GUI应用程序。

**解决方案**:
- 在Linux图形桌面环境中运行
- 使用SSH的X11转发：`ssh -X username@hostname`
- 或者使用VNC连接到图形环境

### 错误: "QXcbConnection: Could not connect to display"

**原因**: X11显示服务器不可用。

**解决方案**:
- 确保在图形桌面环境中
- 检查DISPLAY环境变量：`echo $DISPLAY`
- 如果通过SSH连接，使用X11转发

### 错误: "ImportError: libGL.so.1: cannot open shared object file"

**原因**: 缺少OpenGL库。

**解决方案**:
```bash
# Ubuntu/Debian
sudo apt-get install libgl1-mesa-glx libegl1-mesa libxrandr2 libxss1 libxcursor1 libxcomposite1 libasound2 libxi6 libxtst6

# CentOS/RHEL
sudo yum install mesa-libGL mesa-libEGL
```

### 错误: "'utf-8' codec can't decode byte 0xbf in position 87: invalid start byte"

**原因**: STL格式检测错误，将二进制STL文件误认为ASCII格式。

**解决方案**:
- 这是已修复的问题，程序现在能正确区分ASCII和二进制STL文件
- 如果仍然遇到此错误，请确保使用最新版本的代码

### 加载大模型时卡死或显示全黑

**原因**: 模型文件过大，渲染性能不足。

**解决方案**:
- 程序会自动简化大模型（保留5万个三角形）
- 使用动态渲染限制单帧三角形数量
- 等待进度条完成加载过程

### 加载大模型时显示"模型过大，进行简化"

**原因**: 模型文件包含过多三角形，影响渲染性能。

**解决方案**:
- 这是正常行为，程序会自动简化模型
- 简化后的模型保持视觉质量但渲染更快
- 可以通过调整 `max_triangles` 参数控制简化程度

### 应用程序启动但窗口空白

**原因**: OpenGL初始化问题。

**解决方案**:
- 更新显卡驱动
- 检查OpenGL版本支持
- 尝试使用软件渲染：`export LIBGL_ALWAYS_SOFTWARE=1`