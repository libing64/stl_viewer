"""
3D模型优化器 - 减面算法实现
"""
import numpy as np
import heapq
from typing import List, Tuple, Dict, Set, Optional
from dataclasses import dataclass
import math
import time
import argparse
import os
import sys


@dataclass
class Edge:
    """边的数据结构"""
    v1: int  # 顶点1索引
    v2: int  # 顶点2索引
    cost: float = float('inf')  # 折叠代价
    target_vertex: int = -1  # 折叠目标顶点

    def __lt__(self, other):
        return self.cost < other.cost


@dataclass
class Triangle:
    """三角形的数据结构"""
    vertices: Tuple[int, int, int]  # 三个顶点索引
    normal: Tuple[float, float, float] = (0, 0, 1)  # 法向量


class ModelOptimizer:
    """3D模型优化器"""

    def __init__(self):
        self.vertices = []  # List of (x, y, z) tuples
        self.triangles = []  # List of Triangle objects
        self.edges = {}  # Dict[(v1, v2)] -> Edge object
        self.vertex_faces = {}  # Dict[vertex] -> Set of face indices
        self.vertex_edges = {}  # Dict[vertex] -> Set of edge tuples

    def load_mesh(self, vertices: List[Tuple[float, float, float]],
                  indices: List[int]) -> None:
        """加载网格数据"""
        self.vertices = vertices.copy()

        # 构建三角形列表
        self.triangles = []
        for i in range(0, len(indices), 3):
            v1, v2, v3 = indices[i:i+3]
            triangle = Triangle((v1, v2, v3))
            self.triangles.append(triangle)

        # 构建邻接信息
        self._build_adjacency_info()

        # 计算法向量
        self._compute_normals()

    def _build_adjacency_info(self) -> None:
        """构建顶点-面和顶点-边的邻接信息"""
        self.vertex_faces = {}
        self.vertex_edges = {}

        # 初始化
        for i in range(len(self.vertices)):
            self.vertex_faces[i] = set()
            self.vertex_edges[i] = set()

        # 构建面邻接
        for face_idx, triangle in enumerate(self.triangles):
            for vertex_idx in triangle.vertices:
                self.vertex_faces[vertex_idx].add(face_idx)

        # 构建边邻接
        self.edges = {}
        for triangle in self.triangles:
            v1, v2, v3 = triangle.vertices
            edges = [(min(v1, v2), max(v1, v2)),
                    (min(v2, v3), max(v2, v3)),
                    (min(v3, v1), max(v3, v1))]

            for edge_tuple in edges:
                if edge_tuple not in self.edges:
                    self.edges[edge_tuple] = Edge(edge_tuple[0], edge_tuple[1])
                self.vertex_edges[edge_tuple[0]].add(edge_tuple)
                self.vertex_edges[edge_tuple[1]].add(edge_tuple)

    def _compute_normals(self) -> None:
        """计算三角形法向量"""
        for triangle in self.triangles:
            v1, v2, v3 = triangle.vertices

            # 获取顶点坐标
            p1 = np.array(self.vertices[v1])
            p2 = np.array(self.vertices[v2])
            p3 = np.array(self.vertices[v3])

            # 计算法向量
            normal = np.cross(p2 - p1, p3 - p1)
            length = np.linalg.norm(normal)
            if length > 0:
                normal = normal / length

            triangle.normal = tuple(normal)

    def _compute_edge_cost(self, edge: Edge) -> float:
        """计算边的折叠代价"""
        v1, v2 = edge.v1, edge.v2

        # 获取两个顶点相邻的面
        faces_v1 = self.vertex_faces[v1]
        faces_v2 = self.vertex_faces[v2]
        adjacent_faces = faces_v1.union(faces_v2)

        if not adjacent_faces:
            return 0.0

        # 计算折叠后的位置（两个顶点的平均值）
        p1 = np.array(self.vertices[v1])
        p2 = np.array(self.vertices[v2])
        new_pos = (p1 + p2) / 2

        # 计算二次误差度量 (Quadric Error Metrics)
        total_error = 0.0
        for face_idx in adjacent_faces:
            if face_idx < len(self.triangles):
                triangle = self.triangles[face_idx]

                # 计算点到平面的距离
                plane_normal = np.array(triangle.normal)
                plane_point = np.array(self.vertices[triangle.vertices[0]])

                # 平面方程: ax + by + cz + d = 0
                d = -np.dot(plane_normal, plane_point)
                distance = abs(np.dot(plane_normal, new_pos) + d)
                total_error += distance * distance

        return total_error

    def _update_edge_costs(self, vertex: int) -> None:
        """更新与指定顶点相连的所有边的代价"""
        if vertex not in self.vertex_edges:
            return

        for edge_tuple in self.vertex_edges[vertex]:
            if edge_tuple in self.edges:
                edge = self.edges[edge_tuple]
                edge.cost = self._compute_edge_cost(edge)

    def _collapse_edge(self, edge: Edge) -> bool:
        """折叠指定的边"""
        v1, v2 = edge.v1, edge.v2

        # 计算新顶点位置（平均值）
        p1 = np.array(self.vertices[v1])
        p2 = np.array(self.vertices[v2])
        new_pos = (p1 + p2) / 2

        # 更新顶点位置
        self.vertices[v1] = tuple(new_pos)

        # 获取需要删除的三角形
        faces_to_remove = []
        for face_idx in self.vertex_faces[v2]:
            if face_idx < len(self.triangles):
                triangle = self.triangles[face_idx]
                if v2 in triangle.vertices:
                    faces_to_remove.append(face_idx)

        # 从后往前删除三角形，避免索引变化
        faces_to_remove.sort(reverse=True)
        for face_idx in faces_to_remove:
            if face_idx < len(self.triangles):
                del self.triangles[face_idx]

        # 更新所有受影响的三角形，将v2替换为v1
        for triangle in self.triangles:
            new_vertices = []
            for v in triangle.vertices:
                new_vertices.append(v1 if v == v2 else v)
            triangle.vertices = tuple(new_vertices)

        # 更新邻接信息
        self._rebuild_adjacency_info()

        return True

    def _rebuild_adjacency_info(self) -> None:
        """重新构建邻接信息"""
        # 重新编号顶点，移除未使用的顶点
        used_vertices = set()
        for triangle in self.triangles:
            used_vertices.update(triangle.vertices)

        # 创建新旧顶点索引映射
        old_to_new = {}
        new_vertices = []
        for old_idx, vertex in enumerate(self.vertices):
            if old_idx in used_vertices:
                old_to_new[old_idx] = len(new_vertices)
                new_vertices.append(vertex)

        # 更新顶点列表
        self.vertices = new_vertices

        # 更新三角形顶点索引
        for triangle in self.triangles:
            new_indices = []
            for old_idx in triangle.vertices:
                if old_idx in old_to_new:
                    new_indices.append(old_to_new[old_idx])
            triangle.vertices = tuple(new_indices)

        # 重新构建邻接信息
        self._build_adjacency_info()

    def simplify(self, target_triangle_count: int, max_iterations: int = 1000) -> bool:
        """
        简化网格到目标三角形数量

        Args:
            target_triangle_count: 目标三角形数量
            max_iterations: 最大迭代次数

        Returns:
            bool: 是否成功简化
        """
        if len(self.triangles) <= target_triangle_count:
            return True

        print(f"开始网格简化: {len(self.triangles)} -> {target_triangle_count} 三角形")

        start_time = time.time()

        # 初始化所有边的代价
        for edge in self.edges.values():
            edge.cost = self._compute_edge_cost(edge)

        iteration = 0
        while len(self.triangles) > target_triangle_count and iteration < max_iterations:
            # 找到代价最小的边
            min_cost = float('inf')
            best_edge = None

            for edge in self.edges.values():
                if edge.cost < min_cost:
                    min_cost = edge.cost
                    best_edge = edge

            if best_edge is None or min_cost == float('inf'):
                break

            # 折叠边
            if self._collapse_edge(best_edge):
                iteration += 1

                # 每100次迭代输出一次进度
                if iteration % 100 == 0:
                    elapsed = time.time() - start_time
                    progress = (len(self.triangles) - target_triangle_count) / (len(self.triangles) - target_triangle_count + iteration) * 100
                    print(f"进度: {progress:.1f}%, 用时: {elapsed:.1f}s, 当前: {len(self.triangles)} 三角形")
            else:
                break

        elapsed = time.time() - start_time
        print(f"网格简化完成，用时: {elapsed:.2f}s, 最终: {len(self.triangles)} 三角形")
        return len(self.triangles) <= target_triangle_count

    def get_mesh_data(self) -> Tuple[List[Tuple[float, float, float]], List[int]]:
        """获取网格数据"""
        indices = []
        for triangle in self.triangles:
            indices.extend(triangle.vertices)

        return self.vertices, indices


def optimize_mesh(vertices: List[Tuple[float, float, float]],
                  indices: List[int],
                  target_triangle_count: int) -> Tuple[List[Tuple[float, float, float]], List[int]]:
    """
    优化网格，减少三角形数量

    Args:
        vertices: 顶点列表 [(x, y, z), ...]
        indices: 索引列表 [v1, v2, v3, ...]
        target_triangle_count: 目标三角形数量

    Returns:
        Tuple[List[Tuple[float, float, float]], List[int]]: 优化后的顶点和索引
    """
    optimizer = ModelOptimizer()
    optimizer.load_mesh(vertices, indices)

    if optimizer.simplify(target_triangle_count):
        return optimizer.get_mesh_data()
    else:
        print("网格简化失败，返回原始网格")
        return vertices, indices


# 简单的减面算法（备用）
def simple_decimation(vertices: List[Tuple[float, float, float]],
                     indices: List[int],
                     target_triangle_count: int) -> Tuple[List[Tuple[float, float, float]], List[int]]:
    """
    简单的均匀抽取减面算法

    Args:
        vertices: 顶点列表
        indices: 索引列表
        target_triangle_count: 目标三角形数量

    Returns:
        优化后的顶点和索引
    """
    original_triangle_count = len(indices) // 3

    if original_triangle_count <= target_triangle_count:
        return vertices, indices

    # 计算抽取步长
    step = max(1, original_triangle_count // target_triangle_count)

    # 均匀抽取三角形
    new_indices = []
    for i in range(0, len(indices), step * 3):
        if len(new_indices) // 3 >= target_triangle_count:
            break
        new_indices.extend(indices[i:i+3])

    print(f"简单抽取: {original_triangle_count} -> {len(new_indices)//3} 三角形")
    return vertices, new_indices


def vertex_clustering_decimation(vertices: List[Tuple[float, float, float]],
                                indices: List[int],
                                target_triangle_count: int,
                                grid_size: float = 0.1) -> Tuple[List[Tuple[float, float, float]], List[int]]:
    """
    基于顶点聚类的减面算法

    Args:
        vertices: 顶点列表
        indices: 索引列表
        target_triangle_count: 目标三角形数量
        grid_size: 聚类网格大小

    Returns:
        优化后的顶点和索引
    """
    if len(indices) // 3 <= target_triangle_count:
        return vertices, indices

    print(f"开始顶点聚类简化: {len(vertices)} 顶点, {len(indices)//3} 三角形")

    # 计算边界框
    verts = np.array(vertices)
    min_bounds = verts.min(axis=0)
    max_bounds = verts.max(axis=0)
    size = max_bounds - min_bounds

    # 创建聚类网格
    grid_dims = np.maximum(np.ceil(size / grid_size), 1).astype(int)

    # 为每个顶点分配到网格单元
    vertex_clusters = {}
    for i, vertex in enumerate(vertices):
        # 计算网格坐标
        grid_pos = np.floor((np.array(vertex) - min_bounds) / grid_size).astype(int)
        grid_pos = tuple(np.clip(grid_pos, 0, grid_dims - 1))

        if grid_pos not in vertex_clusters:
            vertex_clusters[grid_pos] = []
        vertex_clusters[grid_pos].append(i)

    # 计算每个聚类的平均顶点
    vertex_map = {}
    new_vertices = []

    for cluster_vertices in vertex_clusters.values():
        if not cluster_vertices:
            continue

        # 计算聚类中心
        cluster_verts = np.array([vertices[i] for i in cluster_vertices])
        center = cluster_verts.mean(axis=0)

        # 创建新顶点
        new_vertex_idx = len(new_vertices)
        new_vertices.append(tuple(center))

        # 映射所有原始顶点到新顶点
        for old_idx in cluster_vertices:
            vertex_map[old_idx] = new_vertex_idx

    # 重建三角形索引
    new_indices = []
    used_faces = set()

    for i in range(0, len(indices), 3):
        v1, v2, v3 = indices[i:i+3]

        # 检查所有顶点是否都被映射
        if v1 in vertex_map and v2 in vertex_map and v3 in vertex_map:
            new_v1 = vertex_map[v1]
            new_v2 = vertex_map[v2]
            new_v3 = vertex_map[v3]

            # 避免重复的面
            face_key = tuple(sorted([new_v1, new_v2, new_v3]))
            if face_key not in used_faces:
                new_indices.extend([new_v1, new_v2, new_v3])
                used_faces.add(face_key)

    final_triangle_count = len(new_indices) // 3
    print(f"顶点聚类完成: {len(new_vertices)} 顶点, {final_triangle_count} 三角形")

    return new_vertices, new_indices


def optimize_mesh(vertices: List[Tuple[float, float, float]],
                  indices: List[int],
                  target_triangle_count: int) -> Tuple[List[Tuple[float, float, float]], List[int]]:
    """
    智能网格优化，根据模型大小选择合适的算法

    Args:
        vertices: 顶点列表 [(x, y, z), ...]
        indices: 索引列表 [v1, v2, v3, ...]
        target_triangle_count: 目标三角形数量

    Returns:
        Tuple[List[Tuple[float, float, float]], List[int]]: 优化后的顶点和索引
    """
    original_triangle_count = len(indices) // 3

    if original_triangle_count <= target_triangle_count:
        return vertices, indices

    # 对于小模型，使用简单抽取
    if original_triangle_count <= 1000:
        print("使用简单抽取算法...")
        return simple_decimation(vertices, indices, target_triangle_count)

    # 对于中等模型，使用顶点聚类
    elif original_triangle_count <= 50000:
        print("使用顶点聚类算法...")
        # 计算合适的网格大小
        verts = np.array(vertices)
        size = verts.max(axis=0) - verts.min(axis=0)
        avg_size = np.mean(size)
        grid_size = avg_size / 20.0  # 根据模型大小调整网格

        result = vertex_clustering_decimation(vertices, indices, target_triangle_count, grid_size)

        # 如果聚类结果仍然太多，使用简单抽取作为后备
        if len(result[1]) // 3 > target_triangle_count * 1.5:
            print("聚类结果不理想，使用简单抽取...")
            return simple_decimation(vertices, indices, target_triangle_count)

        return result

    # 对于大模型，使用边折叠算法
    else:
        print("使用边折叠算法...")
        try:
            optimizer = ModelOptimizer()
            optimizer.load_mesh(vertices, indices)

            if optimizer.simplify(target_triangle_count):
                return optimizer.get_mesh_data()
            else:
                print("边折叠算法失败，回退到简单抽取...")
                return simple_decimation(vertices, indices, target_triangle_count)

        except Exception as e:
            print(f"边折叠算法出错: {e}，使用简单抽取...")
            return simple_decimation(vertices, indices, target_triangle_count)


def save_stl_ascii(vertices: List[Tuple[float, float, float]],
                   indices: List[int],
                   filename: str,
                   model_name: str = "optimized_model") -> None:
    """
    保存为ASCII STL格式

    Args:
        vertices: 顶点列表
        indices: 索引列表
        filename: 输出文件名
        model_name: 模型名称
    """
    with open(filename, 'w') as f:
        f.write(f"solid {model_name}\n")

        for i in range(0, len(indices), 3):
            v1_idx, v2_idx, v3_idx = indices[i:i+3]

            # 计算法向量（简单的方法：假设三角形是平的）
            v1 = np.array(vertices[v1_idx])
            v2 = np.array(vertices[v2_idx])
            v3 = np.array(vertices[v3_idx])

            # 计算法向量
            normal = np.cross(v2 - v1, v3 - v1)
            norm_length = np.linalg.norm(normal)
            if norm_length > 0:
                normal = normal / norm_length
            else:
                normal = np.array([0, 0, 1])  # 默认法向量

            f.write("  facet normal {:.6f} {:.6f} {:.6f}\n".format(*normal))
            f.write("    outer loop\n")
            f.write("      vertex {:.6f} {:.6f} {:.6f}\n".format(*v1))
            f.write("      vertex {:.6f} {:.6f} {:.6f}\n".format(*v2))
            f.write("      vertex {:.6f} {:.6f} {:.6f}\n".format(*v3))
            f.write("    endloop\n")
            f.write("  endfacet\n")

        f.write(f"endsolid {model_name}\n")


def save_obj(vertices: List[Tuple[float, float, float]],
             indices: List[int],
             filename: str,
             model_name: str = "optimized_model") -> None:
    """
    保存为OBJ格式

    Args:
        vertices: 顶点列表
        indices: 索引列表
        filename: 输出文件名
        model_name: 模型名称
    """
    with open(filename, 'w') as f:
        f.write(f"# Optimized model: {model_name}\n")
        f.write("# Generated by 3D Model Optimizer\n\n")

        # 写入顶点
        for vertex in vertices:
            f.write("v {:.6f} {:.6f} {:.6f}\n".format(*vertex))

        f.write("\n")

        # 写入面（OBJ使用1-based索引）
        for i in range(0, len(indices), 3):
            v1 = indices[i] + 1
            v2 = indices[i + 1] + 1
            v3 = indices[i + 2] + 1
            f.write(f"f {v1} {v2} {v3}\n")


def load_model_file(filepath: str) -> Tuple[List[Tuple[float, float, float]], List[int]]:
    """
    从文件加载模型

    Args:
        filepath: 文件路径

    Returns:
        Tuple[vertices, indices]: 顶点和索引列表
    """
    # 这里我们导入model_loader来复用已有的加载功能
    # 为了避免循环导入，我们直接实现简单的加载

    ext = os.path.splitext(filepath)[1].lower()

    if ext == '.stl':
        return load_stl_file(filepath)
    elif ext == '.obj':
        return load_obj_file(filepath)
    else:
        raise ValueError(f"不支持的文件格式: {ext}")


def load_stl_file(filepath: str) -> Tuple[List[Tuple[float, float, float]], List[int]]:
    """加载STL文件"""
    # 简单实现：检测ASCII还是二进制，然后解析
    with open(filepath, 'rb') as f:
        header = f.read(100)  # 读取更多字节来检测

        # 检查是否以 "solid" 开头（ASCII格式）
        if header.startswith(b'solid'):
            # 检查是否真的是纯ASCII格式（没有二进制数据）
            try:
                text_sample = header.decode('ascii')
                # 如果能用ASCII解码整个头部，可能是ASCII格式
                if 'facet' in text_sample.lower() or 'vertex' in text_sample.lower():
                    # ASCII STL
                    f.seek(0)  # 回到文件开头
                    content = f.read().decode('utf-8', errors='replace')
                    return parse_ascii_stl(content)
                else:
                    # 可能是混合格式，当作二进制处理
                    print("检测到混合格式STL，当作二进制处理")
                    return parse_binary_stl(filepath)
            except UnicodeDecodeError:
                # 解码失败，当作二进制处理
                return parse_binary_stl(filepath)
        else:
            # 二进制STL
            return parse_binary_stl(filepath)


def parse_ascii_stl(content: str) -> Tuple[List[Tuple[float, float, float]], List[int]]:
    """解析ASCII STL内容"""
    vertices = []
    indices = []
    vertex_map = {}  # 避免重复顶点

    lines = content.split('\n')
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        if line.lower().startswith('vertex'):
            parts = line.split()
            if len(parts) >= 4:
                try:
                    x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                    vertex_key = (round(x, 6), round(y, 6), round(z, 6))  # 精度控制

                    if vertex_key not in vertex_map:
                        vertex_map[vertex_key] = len(vertices)
                        vertices.append((x, y, z))

                    indices.append(vertex_map[vertex_key])
                except (ValueError, IndexError):
                    # 如果解析失败，跳过这一行
                    pass

        i += 1

    return vertices, indices


def parse_binary_stl(filepath: str) -> Tuple[List[Tuple[float, float, float]], List[int]]:
    """解析二进制STL文件"""
    import struct

    vertices = []
    indices = []

    with open(filepath, 'rb') as f:
        # 跳过80字节头部
        f.read(80)

        # 读取三角形数量
        triangle_count_bytes = f.read(4)
        triangle_count = struct.unpack('<I', triangle_count_bytes)[0]

        for _ in range(triangle_count):
            # 跳过法向量 (12字节)
            f.read(12)

            # 读取三个顶点
            for _ in range(3):
                vertex_bytes = f.read(12)  # 每个顶点12字节 (3个float)
                x, y, z = struct.unpack('<fff', vertex_bytes)
                vertices.append((x, y, z))

            # 跳过属性字节 (2字节)
            f.read(2)

    # 为二进制STL创建索引（每个三角形3个顶点连续存储）
    indices = list(range(len(vertices)))

    return vertices, indices


def load_obj_file(filepath: str) -> Tuple[List[Tuple[float, float, float]], List[int]]:
    """加载OBJ文件"""
    vertices = []
    faces = []  # 存储面信息

    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            parts = line.split()
            if not parts:
                continue

            if parts[0] == 'v' and len(parts) >= 4:
                # 顶点
                x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                vertices.append((x, y, z))

            elif parts[0] == 'f':
                # 面
                face_indices = []
                for part in parts[1:]:
                    # 处理 v/vt/vn 格式
                    idx_str = part.split('/')[0]
                    if idx_str:
                        face_indices.append(int(idx_str) - 1)  # OBJ使用1-based索引

                if len(face_indices) >= 3:
                    faces.append(face_indices[:3])  # 只取前三个顶点作为三角形

    # 将面转换为索引列表
    indices = []
    for face in faces:
        indices.extend(face)

    return vertices, indices


def main():
    """主函数：命令行接口"""
    parser = argparse.ArgumentParser(description='3D模型优化器 - 减面工具')
    parser.add_argument('input', help='输入模型文件路径 (STL/OBJ)')
    parser.add_argument('output', help='输出模型文件路径 (STL/OBJ)')
    parser.add_argument('-t', '--triangles', type=int, default=50000,
                        help='目标三角形数量 (默认: 50000)')
    parser.add_argument('-f', '--force', action='store_true',
                        help='强制覆盖输出文件')

    args = parser.parse_args()

    # 检查输入文件
    if not os.path.exists(args.input):
        print(f"错误: 输入文件不存在: {args.input}")
        sys.exit(1)

    # 检查输出文件
    if os.path.exists(args.output) and not args.force:
        response = input(f"输出文件已存在: {args.output}\n是否覆盖? (y/N): ")
        if response.lower() not in ['y', 'yes']:
            print("操作已取消")
            sys.exit(0)

    try:
        print(f"加载模型: {args.input}")
        vertices, indices = load_model_file(args.input)

        original_triangles = len(indices) // 3
        print(f"原始模型: {len(vertices)} 顶点, {original_triangles} 三角形")

        if original_triangles <= args.triangles:
            print("模型已经达到目标大小，无需优化")
            sys.exit(0)

        print(f"开始优化到 {args.triangles} 三角形...")
        optimized_vertices, optimized_indices = optimize_mesh(vertices, indices, args.triangles)

        final_triangles = len(optimized_indices) // 3
        reduction = ((original_triangles - final_triangles) / original_triangles * 100)

        print(f"优化完成! 减少 {reduction:.1f}% 三角形 ({original_triangles} -> {final_triangles})")
        # 保存文件
        output_ext = os.path.splitext(args.output)[1].lower()
        model_name = os.path.splitext(os.path.basename(args.output))[0]

        if output_ext == '.stl':
            save_stl_ascii(optimized_vertices, optimized_indices, args.output, model_name)
        elif output_ext == '.obj':
            save_obj(optimized_vertices, optimized_indices, args.output, model_name)
        else:
            print(f"错误: 不支持的输出格式: {output_ext}")
            sys.exit(1)

        print(f"文件已保存: {args.output}")

    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
