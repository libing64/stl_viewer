"""
主窗口GUI，使用PyQt5和OpenGL
"""
import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QFileDialog,
                             QOpenGLWidget, QMessageBox)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QMouseEvent, QWheelEvent
from OpenGL.GL import *
from OpenGL.GLUT import *

from opengl_renderer import OpenGLRenderer
from model_loader import get_loader_for_file


class GLWidget(QOpenGLWidget):
    """OpenGL渲染控件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.renderer = OpenGLRenderer()
        self.setMouseTracking(True)

        # 鼠标状态
        self.last_pos = None

    def initializeGL(self):
        """初始化OpenGL"""
        glutInit()  # 初始化GLUT
        self.renderer.initialize_gl(self.width(), self.height())

    def paintGL(self):
        """渲染"""
        self.renderer.render()

    def resizeGL(self, width, height):
        """处理窗口大小改变"""
        self.renderer.resize(width, height)

    def mousePressEvent(self, event: QMouseEvent):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            self.last_pos = event.pos()

    def mouseMoveEvent(self, event: QMouseEvent):
        """鼠标移动事件"""
        if self.last_pos and event.buttons() & Qt.LeftButton:
            delta_x = event.x() - self.last_pos.x()
            delta_y = event.y() - self.last_pos.y()

            self.renderer.rotate(delta_x, delta_y)
            self.last_pos = event.pos()
            self.update()

    def wheelEvent(self, event: QWheelEvent):
        """鼠标滚轮事件"""
        delta = event.angleDelta().y()
        if delta > 0:
            self.renderer.zoom(1.1)
        else:
            self.renderer.zoom(0.9)
        self.update()


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.current_file = None
        self.init_ui()

        # 设置定时器用于持续渲染
        self.timer = QTimer()
        self.timer.timeout.connect(self.gl_widget.update)
        self.timer.start(16)  # ~60 FPS

    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle('3D Model Viewer')
        self.setGeometry(100, 100, 800, 600)

        # 创建中央控件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 创建布局
        layout = QVBoxLayout(central_widget)

        # 创建工具栏
        toolbar = QHBoxLayout()

        # 文件操作按钮
        self.open_btn = QPushButton('打开文件')
        self.open_btn.clicked.connect(self.open_file)
        toolbar.addWidget(self.open_btn)

        self.reset_btn = QPushButton('重置视角')
        self.reset_btn.clicked.connect(self.reset_view)
        toolbar.addWidget(self.reset_btn)

        # 文件信息标签
        self.file_label = QLabel('未加载文件')
        toolbar.addWidget(self.file_label)

        toolbar.addStretch()
        layout.addLayout(toolbar)

        # 创建OpenGL渲染控件
        self.gl_widget = GLWidget()
        layout.addWidget(self.gl_widget)

        # 设置菜单栏
        self.create_menu()

    def create_menu(self):
        """创建菜单栏"""
        menubar = self.menuBar()

        # 文件菜单
        file_menu = menubar.addMenu('文件')

        open_action = file_menu.addAction('打开')
        open_action.triggered.connect(self.open_file)
        open_action.setShortcut('Ctrl+O')

        exit_action = file_menu.addAction('退出')
        exit_action.triggered.connect(self.close)
        exit_action.setShortcut('Ctrl+Q')

        # 视图菜单
        view_menu = menubar.addMenu('视图')

        reset_action = view_menu.addAction('重置视角')
        reset_action.triggered.connect(self.reset_view)
        reset_action.setShortcut('Ctrl+R')

    def open_file(self):
        """打开文件对话框"""
        file_dialog = QFileDialog()
        file_dialog.setNameFilter("3D模型文件 (*.stl *.obj);;STL文件 (*.stl);;OBJ文件 (*.obj);;所有文件 (*)")
        file_dialog.setFileMode(QFileDialog.ExistingFile)

        if file_dialog.exec_():
            file_path = file_dialog.selectedFiles()[0]
            self.load_model(file_path)

    def load_model(self, file_path: str):
        """加载3D模型"""
        try:
            loader = get_loader_for_file(file_path)
            if not loader:
                QMessageBox.warning(self, '错误', f'不支持的文件格式: {os.path.splitext(file_path)[1]}')
                return

            print(f"Loading model: {file_path}")
            mesh = loader.load(file_path)

            if not mesh.vertices:
                QMessageBox.warning(self, '错误', '模型文件为空或无效')
                return

            self.gl_widget.renderer.set_mesh(mesh)
            self.current_file = file_path
            self.file_label.setText(f'文件: {os.path.basename(file_path)}')

            print(f"Successfully loaded model with {len(mesh.vertices)} vertices")

        except Exception as e:
            QMessageBox.critical(self, '错误', f'加载模型失败: {str(e)}')
            print(f"Error loading model: {e}")

    def reset_view(self):
        """重置视角"""
        self.gl_widget.renderer.reset_view()
        self.gl_widget.update()


def main():
    """主函数"""
    app = QApplication(sys.argv)

    # 设置应用程序属性
    app.setApplicationName('3D Model Viewer')
    app.setApplicationVersion('1.0')

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
