#!/bin/bash
# 3D模型查看器启动脚本

echo "激活conda环境: stl_viewer"
conda activate stl_viewer

echo "启动3D模型查看器..."
cd /home/libing/source/ml/stl_viewer
python main.py
