#!/bin/bash
# 3D模型查看器启动脚本

# 检查是否在GUI环境中
if [ -z "$DISPLAY" ]; then
    echo "错误: 没有检测到图形显示环境 (DISPLAY变量未设置)"
    echo "请在图形桌面环境中运行此应用程序"
    echo "或者使用SSH的X11转发: ssh -X username@hostname"
    exit 1
fi

echo "检测到显示环境: $DISPLAY"
echo "激活conda环境: stl_viewer"

# 激活conda环境
source ~/miniconda3/etc/profile.d/conda.sh 2>/dev/null || source ~/anaconda3/etc/profile.d/conda.sh 2>/dev/null || source ~/.conda/etc/profile.d/conda.sh 2>/dev/null
conda activate stl_viewer

if [ $? -ne 0 ]; then
    echo "警告: conda环境激活失败，尝试直接运行..."
fi

echo "启动3D模型查看器..."
cd /home/libing/source/ml/stl_viewer

# 设置Qt平台插件路径（如果需要）
export QT_QPA_PLATFORM_PLUGIN_PATH=/home/libing/.conda/envs/stl_viewer/lib/python3.9/site-packages/PyQt5/Qt5/plugins/platforms

python main.py
