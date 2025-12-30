"""
OpenGL渲染器，用于3D模型显示
"""
import numpy as np
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
from OpenGL.GL.ARB.vertex_buffer_object import *
from model_loader import Mesh
from model_optimizer import optimize_mesh
import math


class OpenGLRenderer:
    """OpenGL渲染器"""

    def __init__(self):
        self.mesh = None
        self.rotation_x = 0.0
        self.rotation_y = 0.0
        self.scale = 1.0
        self.translation_x = 0.0
        self.translation_y = 0.0
        self.translation_z = 0.0

        # 鼠标交互状态
        self.last_mouse_x = 0
        self.last_mouse_y = 0
        self.mouse_pressed = False

        # 颜色设置
        self.background_color = (0.1, 0.1, 0.1, 1.0)
        self.mesh_color = (0.7, 0.7, 0.9, 1.0)

        # 性能优化
        self.max_triangles = 50000  # 限制最大渲染三角形数量
        self.frame_triangle_limit = 2000  # 单帧最大渲染三角形数
        self.vbo_id = None
        self.use_vbo = True  # 是否使用VBO加速

    def set_mesh(self, mesh: Mesh):
        """设置要渲染的网格"""
        self.mesh = mesh
        self._center_mesh()
        self._prepare_mesh_data()

    def _center_mesh(self):
        """将网格居中并调整缩放"""
        if not self.mesh or not self.mesh.vertices:
            return

        # 计算边界框
        vertices = np.array(self.mesh.vertices)
        min_bounds = vertices.min(axis=0)
        max_bounds = vertices.max(axis=0)
        center = (min_bounds + max_bounds) / 2
        size = max_bounds - min_bounds

        # 计算缩放因子，使模型适应视口
        max_size = max(size)
        if max_size > 0:
            self.scale = 2.0 / max_size

        # 设置平移，使模型居中
        self.translation_x = -center[0]
        self.translation_y = -center[1]
        self.translation_z = -center[2]

    def initialize_gl(self, width: int, height: int):
        """初始化OpenGL设置"""
        glClearColor(*self.background_color)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)

        # 设置光照
        light_position = [1.0, 1.0, 1.0, 0.0]
        light_diffuse = [1.0, 1.0, 1.0, 1.0]
        light_ambient = [0.2, 0.2, 0.2, 1.0]

        glLightfv(GL_LIGHT0, GL_POSITION, light_position)
        glLightfv(GL_LIGHT0, GL_DIFFUSE, light_diffuse)
        glLightfv(GL_LIGHT0, GL_AMBIENT, light_ambient)

        # 设置材质
        glMaterialfv(GL_FRONT, GL_DIFFUSE, self.mesh_color)
        glMaterialfv(GL_FRONT, GL_AMBIENT, [0.1, 0.1, 0.1, 1.0])
        glMaterialf(GL_FRONT, GL_SHININESS, 50.0)

        self.resize(width, height)

        # 初始化VBO（如果支持）
        if self.use_vbo:
            self._init_vbo()

    def resize(self, width: int, height: int):
        """处理窗口大小改变"""
        glViewport(0, 0, width, height)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()

        # 设置透视投影
        gluPerspective(45.0, width / height if height > 0 else 1, 0.1, 100.0)

        glMatrixMode(GL_MODELVIEW)

    def render(self):
        """渲染场景"""
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()

        # 设置视点
        gluLookAt(0, 0, 5,  # 眼睛位置
                  0, 0, 0,  # 看向的位置
                  0, 1, 0)  # 向上向量

        # 应用变换
        glTranslatef(self.translation_x, self.translation_y, self.translation_z - 3.0)
        glScalef(self.scale, self.scale, self.scale)
        glRotatef(self.rotation_x, 1, 0, 0)
        glRotatef(self.rotation_y, 0, 1, 0)

        # 渲染网格
        if self.mesh:
            if self.use_vbo and self.vbo_id:
                self._render_mesh_vbo()
            else:
                self._render_mesh_optimized()
        else:
            self._render_welcome_message()

    def _render_mesh(self):
        """渲染网格"""
        glBegin(GL_TRIANGLES)

        for i in range(0, len(self.mesh.indices), 3):
            for j in range(3):
                vertex_idx = self.mesh.indices[i + j]

                # 设置法向量
                if vertex_idx < len(self.mesh.normals):
                    normal = self.mesh.normals[vertex_idx]
                    glNormal3f(*normal)

                # 设置顶点
                if vertex_idx < len(self.mesh.vertices):
                    vertex = self.mesh.vertices[vertex_idx]
                    glVertex3f(*vertex)

        glEnd()

    def _render_welcome_message(self):
        """渲染欢迎信息"""
        # 设置2D投影用于文字渲染
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, 1, 0, 1, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        # 禁用深度测试用于文字渲染
        glDisable(GL_DEPTH_TEST)

        # 设置颜色为白色
        glColor3f(1.0, 1.0, 1.0)

        # 简单绘制一些几何图形作为占位符
        glBegin(GL_QUADS)
        # 绘制一个简单的网格背景
        glColor3f(0.1, 0.1, 0.1)
        for i in range(10):
            for j in range(10):
                if (i + j) % 2 == 0:
                    glVertex2f(i * 0.1, j * 0.1)
                    glVertex2f((i + 1) * 0.1, j * 0.1)
                    glVertex2f((i + 1) * 0.1, (j + 1) * 0.1)
                    glVertex2f(i * 0.1, (j + 1) * 0.1)
        glEnd()

        # 恢复状态
        glEnable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glPopMatrix()

    def _prepare_mesh_data(self):
        """准备网格数据，进行必要的简化"""
        if not self.mesh:
            return

        original_triangles = len(self.mesh.indices) // 3
        print(f"准备渲染数据: {len(self.mesh.vertices)} 顶点, {original_triangles} 三角形")

        # 如果三角形数量超过限制，进行简化
        if original_triangles > self.max_triangles:
            print(f"模型过大 ({original_triangles} 三角形)，进行智能简化...")
            self._simplify_mesh_advanced()
            simplified_triangles = len(self.mesh.indices) // 3
            print(f"简化后: {simplified_triangles} 三角形 (减少{((original_triangles-simplified_triangles)/original_triangles*100):.1f}%)")

    def _simplify_mesh_advanced(self):
        """使用高级算法简化网格以提高性能"""
        if not self.mesh or len(self.mesh.indices) <= self.max_triangles * 3:
            return

        original_count = len(self.mesh.indices) // 3

        # 使用优化器进行智能简化
        try:
            new_vertices, new_indices = optimize_mesh(
                self.mesh.vertices,
                self.mesh.indices,
                self.max_triangles
            )

            self.mesh.vertices = new_vertices
            self.mesh.indices = new_indices

            # 重新计算法向量
            self._update_normals()

        except Exception as e:
            print(f"高级简化失败，使用简单方法: {e}")
            # 回退到简单方法
            self._simplify_mesh_simple()

    def _simplify_mesh_simple(self):
        """简单的网格简化（备用方法）"""
        if not self.mesh or len(self.mesh.indices) <= self.max_triangles * 3:
            return

        # 简单的均匀抽取算法
        step = max(1, len(self.mesh.indices) // (self.max_triangles * 3))

        simplified_indices = []
        for i in range(0, len(self.mesh.indices), step * 3):
            if len(simplified_indices) // 3 >= self.max_triangles:
                break
            triangle_indices = self.mesh.indices[i:i+3]
            simplified_indices.extend(triangle_indices)

        self.mesh.indices = simplified_indices

    def _update_normals(self):
        """更新网格法向量"""
        if not self.mesh:
            return

        # 为每个顶点计算平均法向量
        vertex_normals = {}
        face_counts = {}

        # 计算每个面的法向量
        for i in range(0, len(self.mesh.indices), 3):
            v1_idx = self.mesh.indices[i]
            v2_idx = self.mesh.indices[i + 1]
            v3_idx = self.mesh.indices[i + 2]

            if (v1_idx < len(self.mesh.vertices) and
                v2_idx < len(self.mesh.vertices) and
                v3_idx < len(self.mesh.vertices)):

                v1 = np.array(self.mesh.vertices[v1_idx])
                v2 = np.array(self.mesh.vertices[v2_idx])
                v3 = np.array(self.mesh.vertices[v3_idx])

                # 计算法向量
                normal = np.cross(v2 - v1, v3 - v1)
                length = np.linalg.norm(normal)
                if length > 0:
                    normal = normal / length

                    # 累加到每个顶点
                    for v_idx in [v1_idx, v2_idx, v3_idx]:
                        if v_idx not in vertex_normals:
                            vertex_normals[v_idx] = np.zeros(3)
                            face_counts[v_idx] = 0
                        vertex_normals[v_idx] += normal
                        face_counts[v_idx] += 1

        # 平均化法向量
        for v_idx in vertex_normals:
            if face_counts[v_idx] > 0:
                vertex_normals[v_idx] /= face_counts[v_idx]
                vertex_normals[v_idx] /= np.linalg.norm(vertex_normals[v_idx])

        # 更新网格法向量
        self.mesh.normals = []
        for i in range(len(self.mesh.vertices)):
            if i in vertex_normals:
                self.mesh.normals.append(tuple(vertex_normals[i]))
            else:
                self.mesh.normals.append((0.0, 0.0, 1.0))  # 默认法向量

    def _init_vbo(self):
        """初始化Vertex Buffer Object"""
        try:
            # 检查OpenGL扩展支持
            if not glGenBuffers:
                self.use_vbo = False
                print("VBO不支持，使用传统渲染")
                return

            self.vbo_id = glGenBuffers(1)
            print("VBO初始化成功")
        except Exception as e:
            self.use_vbo = False
            print(f"VBO初始化失败: {e}，使用传统渲染")

    def _render_mesh_vbo(self):
        """使用VBO渲染网格（如果支持）"""
        # VBO实现（简化版本）
        # 这里暂时使用优化后的立即模式
        self._render_mesh_optimized()

    def _render_mesh_optimized(self):
        """优化后的网格渲染（立即模式）"""
        glBegin(GL_TRIANGLES)

        total_triangles = len(self.mesh.indices) // 3

        # 根据模型大小动态调整渲染步长
        if total_triangles <= 1000:
            render_step = 1  # 小模型全渲染
        elif total_triangles <= 10000:
            render_step = 2  # 中等模型跳过一半
        else:
            render_step = max(1, total_triangles // self.frame_triangle_limit)  # 大模型限制帧率

        triangles_rendered = 0
        for i in range(0, len(self.mesh.indices), render_step * 3):
            if triangles_rendered >= self.frame_triangle_limit:
                break

            for j in range(3):
                vertex_idx = self.mesh.indices[i + j]

                # 设置法向量
                if vertex_idx < len(self.mesh.normals):
                    normal = self.mesh.normals[vertex_idx]
                    glNormal3f(*normal)

                # 设置顶点
                if vertex_idx < len(self.mesh.vertices):
                    vertex = self.mesh.vertices[vertex_idx]
                    glVertex3f(*vertex)

            triangles_rendered += 1

        glEnd()

    def rotate(self, delta_x: float, delta_y: float):
        """旋转模型"""
        self.rotation_y += delta_x * 0.5
        self.rotation_x += delta_y * 0.5

    def zoom(self, factor: float):
        """缩放模型"""
        self.scale *= factor
        self.scale = max(0.1, min(5.0, self.scale))  # 限制缩放范围

    def reset_view(self):
        """重置视角"""
        self.rotation_x = 0.0
        self.rotation_y = 0.0
        self.scale = 1.0
        if self.mesh:
            self._center_mesh()
