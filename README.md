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

### 方法1：使用启动脚本（推荐）

```bash
./run_viewer.sh
```

### 方法2：手动运行

```bash
conda activate stl_viewer
python main.py
```

## 使用方法

### 运行查看器

```bash
python main.py
```

### 操作说明

- **打开文件**: 点击"打开文件"按钮或使用菜单"文件 > 打开" (Ctrl+O)
- **旋转模型**: 鼠标左键拖拽
- **缩放模型**: 鼠标滚轮
- **重置视角**: 点击"重置视角"按钮或使用菜单"视图 > 重置视角" (Ctrl+R)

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
- [ ] 测试各种模型文件
- [ ] 添加材质和纹理支持
- [ ] 优化渲染性能