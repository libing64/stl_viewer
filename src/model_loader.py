"""
3D模型加载器基类和具体实现
"""
import struct
import numpy as np
from abc import ABC, abstractmethod
from typing import List, Tuple, Optional
import os


class Mesh:
    """表示一个3D网格模型"""

    def __init__(self):
        self.vertices = []  # List of (x, y, z) tuples
        self.normals = []   # List of (nx, ny, nz) tuples
        self.indices = []   # List of vertex indices for triangles
        self.tex_coords = []  # List of (u, v) tuples

    def add_vertex(self, x: float, y: float, z: float):
        self.vertices.append((x, y, z))

    def add_normal(self, nx: float, ny: float, nz: float):
        self.normals.append((nx, ny, nz))

    def add_tex_coord(self, u: float, v: float):
        self.tex_coords.append((u, v))

    def add_triangle(self, i1: int, i2: int, i3: int):
        self.indices.extend([i1, i2, i3])


class ModelLoader(ABC):
    """3D模型加载器抽象基类"""

    @abstractmethod
    def load(self, file_path: str) -> Mesh:
        """加载模型文件并返回Mesh对象"""
        pass

    @abstractmethod
    def can_load(self, file_path: str) -> bool:
        """检查是否能加载此文件类型"""
        pass


class STLLoader(ModelLoader):
    """STL文件加载器"""

    def can_load(self, file_path: str) -> bool:
        """检查文件扩展名是否为.stl"""
        return file_path.lower().endswith('.stl')

    def _is_ascii_stl(self, file_path: str) -> bool:
        """检查是否为ASCII格式的STL文件"""
        try:
            with open(file_path, 'rb') as f:
                # 读取前200个字节来检测格式
                header = f.read(200)

                # 检查是否以 "solid" 开头（ASCII格式）
                if not header.startswith(b'solid'):
                    return False

                # 对于以 "solid" 开头的文件，需要进一步检查是否包含二进制数据
                # 检查前200字节中是否有非ASCII可打印字符（除了空格和换行）
                try:
                    text_sample = header.decode('ascii')
                    # 检查是否包含二进制数据特征（非打印字符）
                    for char in text_sample:
                        if not (char.isprintable() or char in '\r\n\t'):
                            # 如果发现非打印字符，可能是混合格式，倾向于当作二进制处理
                            return False
                except UnicodeDecodeError:
                    # 如果无法用ASCII解码，肯定是二进制格式
                    return False

                # 检查是否包含典型的ASCII STL结构
                text_lower = text_sample.lower()
                if 'facet normal' in text_lower and 'vertex' in text_lower:
                    return True

                # 如果只是以 "solid" 开头但没有其他STL结构，可能是二进制格式的伪装
                return False

        except Exception:
            return False

    def _load_ascii_stl(self, file_path: str) -> Mesh:
        """加载ASCII格式的STL文件"""
        mesh = Mesh()

        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                lines = f.readlines()
        except UnicodeDecodeError:
            # 如果UTF-8失败，尝试其他编码
            try:
                with open(file_path, 'r', encoding='latin-1') as f:
                    lines = f.readlines()
            except:
                raise Exception("无法读取STL文件：编码错误")

        i = 0
        while i < len(lines):
            line = lines[i].strip().lower()
            if line.startswith('facet normal'):
                # 解析法向量
                parts = line.split()
                if len(parts) >= 5:
                    nx, ny, nz = float(parts[2]), float(parts[3]), float(parts[4])

                    # 跳过"outer loop"
                    i += 1
                    while i < len(lines) and 'outer loop' not in lines[i].lower():
                        i += 1
                    i += 1

                    # 读取三个顶点
                    vertices = []
                    for j in range(3):
                        if i < len(lines):
                            vertex_line = lines[i].strip().lower()
                            if vertex_line.startswith('vertex'):
                                parts = vertex_line.split()
                                if len(parts) >= 4:
                                    x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                                    vertices.append((x, y, z))
                            i += 1

                    if len(vertices) == 3:
                        # 添加顶点
                        base_index = len(mesh.vertices)
                        for vx, vy, vz in vertices:
                            mesh.add_vertex(vx, vy, vz)

                        # 添加法向量
                        for _ in range(3):
                            mesh.add_normal(nx, ny, nz)

                        # 添加三角形
                        mesh.add_triangle(base_index, base_index + 1, base_index + 2)

                    # 跳过"endloop"和"endfacet"
                    while i < len(lines) and not lines[i].strip().lower().startswith('endfacet'):
                        i += 1
            i += 1

        return mesh

    def _load_binary_stl(self, file_path: str) -> Mesh:
        """加载二进制格式的STL文件"""
        mesh = Mesh()

        with open(file_path, 'rb') as f:
            # 读取80字节头部
            header = f.read(80)

            # 读取4字节三角形数量
            num_triangles_bytes = f.read(4)
            num_triangles = struct.unpack('<I', num_triangles_bytes)[0]

            print(f"Loading binary STL file with {num_triangles} triangles")

            for i in range(num_triangles):
                # 读取法向量 (12字节)
                normal_data = f.read(12)
                nx, ny, nz = struct.unpack('<fff', normal_data)

                # 读取三个顶点 (36字节)
                vertices_data = f.read(36)
                v1x, v1y, v1z, v2x, v2y, v2z, v3x, v3y, v3z = struct.unpack('<fffffffff', vertices_data)

                # 添加顶点到网格
                base_index = len(mesh.vertices)
                mesh.add_vertex(v1x, v1y, v1z)
                mesh.add_vertex(v2x, v2y, v2z)
                mesh.add_vertex(v3x, v3y, v3z)

                # 添加法向量
                mesh.add_normal(nx, ny, nz)
                mesh.add_normal(nx, ny, nz)
                mesh.add_normal(nx, ny, nz)

                # 添加三角形索引
                mesh.add_triangle(base_index, base_index + 1, base_index + 2)

                # 读取属性字节 (2字节)
                attribute_bytes = f.read(2)

        return mesh

    def load(self, file_path: str) -> Mesh:
        """加载STL文件"""
        if self._is_ascii_stl(file_path):
            print("Loading ASCII STL file")
            mesh = self._load_ascii_stl(file_path)
        else:
            print("Loading binary STL file")
            mesh = self._load_binary_stl(file_path)

        print(f"Loaded {len(mesh.vertices)} vertices, {len(mesh.indices)//3} triangles")
        return mesh


class OBJLoader(ModelLoader):
    """OBJ文件加载器"""

    def can_load(self, file_path: str) -> bool:
        """检查文件扩展名是否为.obj"""
        return file_path.lower().endswith('.obj')

    def load(self, file_path: str) -> Mesh:
        """加载OBJ文件"""
        mesh = Mesh()

        vertices = []
        normals = []
        tex_coords = []
        faces = []

        with open(file_path, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                parts = line.split()
                if not parts:
                    continue

                if parts[0] == 'v':  # 顶点
                    if len(parts) >= 4:
                        x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                        vertices.append((x, y, z))

                elif parts[0] == 'vn':  # 法向量
                    if len(parts) >= 4:
                        nx, ny, nz = float(parts[1]), float(parts[2]), float(parts[3])
                        normals.append((nx, ny, nz))

                elif parts[0] == 'vt':  # 纹理坐标
                    if len(parts) >= 3:
                        u, v = float(parts[1]), float(parts[2])
                        tex_coords.append((u, v))

                elif parts[0] == 'f':  # 面
                    face_indices = []
                    for part in parts[1:]:
                        # 解析 v/vt/vn 格式
                        indices = part.split('/')
                        if indices[0]:
                            vertex_idx = int(indices[0]) - 1  # OBJ使用1-based索引
                            if 0 <= vertex_idx < len(vertices):
                                face_indices.append(vertex_idx)

                    if len(face_indices) >= 3:  # 只处理至少有3个顶点的面
                        faces.append(face_indices[:3])  # 只取前三个顶点作为三角形

        # 简化处理：直接使用顶点索引构建三角形
        # 假设每个顶点都有对应的法向量（如果没有则使用默认法向量）
        mesh.vertices = vertices

        # 为每个顶点添加法向量（简化处理）
        if normals:
            mesh.normals = normals
        else:
            # 如果没有法向量，创建一个默认的
            mesh.normals = [(0.0, 0.0, 1.0)] * len(vertices)

        # 设置纹理坐标（如果有的话）
        if tex_coords:
            mesh.tex_coords = tex_coords

        # 构建三角形索引
        for face in faces:
            if len(face) >= 3:
                mesh.add_triangle(face[0], face[1], face[2])

        print(f"Loaded {len(mesh.vertices)} vertices, {len(mesh.indices)//3} triangles")
        return mesh


def get_loader_for_file(file_path: str) -> Optional[ModelLoader]:
    """根据文件路径返回合适的加载器"""
    loaders = [STLLoader(), OBJLoader()]

    for loader in loaders:
        if loader.can_load(file_path):
            return loader

    return None
