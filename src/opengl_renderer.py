"""
OpenGL渲染器，用于3D模型显示
"""
import numpy as np
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
from model_loader import Mesh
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

    def set_mesh(self, mesh: Mesh):
        """设置要渲染的网格"""
        self.mesh = mesh
        self._center_mesh()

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
            self._render_mesh()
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
