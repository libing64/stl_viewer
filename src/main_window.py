"""
主窗口GUI，使用PyQt5和OpenGL
"""
import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QFileDialog,
                             QOpenGLWidget, QMessageBox, QSizePolicy, QProgressBar)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QApplication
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
        # 更新状态栏鼠标位置
        if hasattr(self.parent(), 'mouse_pos_label'):
            self.parent().mouse_pos_label.setText(f"鼠标: ({event.x()}, {event.y()})")

        if self.last_pos and event.buttons() & Qt.LeftButton:
            delta_x = event.x() - self.last_pos.x()
            delta_y = event.y() - self.last_pos.y()

            self.renderer.rotate(delta_x, delta_y)
            self.last_pos = event.pos()
            self.update()

    def leaveEvent(self, event):
        """鼠标离开事件"""
        if hasattr(self.parent(), 'mouse_pos_label'):
            self.parent().mouse_pos_label.setText("鼠标: (--, --)")
        super().leaveEvent(event)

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
        self.setWindowTitle('3D Model Viewer - STL/OBJ 模型查看器')
        self.setGeometry(100, 100, 1200, 800)
        self.setMinimumSize(800, 600)

        # 设置窗口图标（如果有的话）
        # self.setWindowIcon(QIcon('icon.png'))

        # 创建中央控件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(5)

        # 创建工具栏区域
        toolbar_widget = QWidget()
        toolbar_widget.setMaximumHeight(50)
        toolbar_layout = QHBoxLayout(toolbar_widget)
        toolbar_layout.setContentsMargins(10, 5, 10, 5)

        # 文件操作按钮
        self.open_btn = QPushButton('📁 打开文件')
        self.open_btn.setMinimumWidth(100)
        self.open_btn.clicked.connect(self.open_file)
        toolbar_layout.addWidget(self.open_btn)

        self.reset_btn = QPushButton('🔄 重置视角')
        self.reset_btn.setMinimumWidth(100)
        self.reset_btn.clicked.connect(self.reset_view)
        toolbar_layout.addWidget(self.reset_btn)

        toolbar_layout.addSpacing(20)

        # 文件信息标签
        self.file_label = QLabel('📄 未加载文件')
        self.file_label.setStyleSheet("""
            QLabel {
                color: #666;
                font-weight: bold;
                padding: 5px;
                background-color: #f0f0f0;
                border-radius: 3px;
            }
        """)
        toolbar_layout.addWidget(self.file_label)

        toolbar_layout.addStretch()

        # 信息显示
        self.info_label = QLabel('')
        self.info_label.setStyleSheet("""
            QLabel {
                color: #888;
                font-size: 11px;
            }
        """)
        toolbar_layout.addWidget(self.info_label)

        # 加载进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setMaximumHeight(20)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #cccccc;
                border-radius: 3px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #0078d4;
            }
        """)
        toolbar_layout.addWidget(self.progress_bar)

        main_layout.addWidget(toolbar_widget)

        # 创建OpenGL渲染控件（主要显示区域）
        self.gl_widget = GLWidget()
        self.gl_widget.setMinimumSize(600, 400)
        self.gl_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.gl_widget.setStyleSheet("""
            QOpenGLWidget {
                border: 2px solid #cccccc;
                border-radius: 5px;
                background-color: #2a2a2a;
            }
        """)
        main_layout.addWidget(self.gl_widget, 1)  # stretch factor = 1，给GL widget更多空间

        # 创建状态栏
        self.create_status_bar()

        # 设置菜单栏
        self.create_menu()

        # 设置样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }

            QPushButton {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 8px 16px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #e6f3ff;
                border-color: #0078d4;
            }

            QPushButton:pressed {
                background-color: #c7e4f7;
            }
        """)

    def create_status_bar(self):
        """创建状态栏"""
        self.status_bar = self.statusBar()

        # 鼠标位置显示
        self.mouse_pos_label = QLabel("鼠标: (0, 0)")
        self.status_bar.addWidget(self.mouse_pos_label)

        self.status_bar.addPermanentWidget(QLabel("🎨 3D Model Viewer v1.0"))

        # 模型信息显示
        self.model_info_label = QLabel("顶点: 0 | 三角形: 0")
        self.status_bar.addPermanentWidget(self.model_info_label)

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

        # 帮助菜单
        help_menu = menubar.addMenu('帮助')

        about_action = help_menu.addAction('关于')
        about_action.triggered.connect(self.show_about)
        about_action.setShortcut('F1')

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
            # 显示进度条
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            self.progress_bar.setFormat("准备加载...")
            QApplication.processEvents()  # 允许UI更新

            loader = get_loader_for_file(file_path)
            if not loader:
                QMessageBox.warning(self, '错误', f'不支持的文件格式: {os.path.splitext(file_path)[1]}')
                self.progress_bar.setVisible(False)
                return

            file_name = os.path.basename(file_path)
            print(f"Loading model: {file_path}")
            self.progress_bar.setFormat(f"加载 {file_name}...")
            QApplication.processEvents()

            # 加载模型（可能耗时）
            mesh = loader.load(file_path)
            self.progress_bar.setValue(75)
            QApplication.processEvents()

            if not mesh.vertices:
                QMessageBox.warning(self, '错误', '模型文件为空或无效')
                self.progress_bar.setVisible(False)
                return

            self.progress_bar.setFormat("准备渲染...")
            QApplication.processEvents()

            # 设置渲染器（耗时操作）
            self.gl_widget.renderer.set_mesh(mesh)
            self.current_file = file_path

            self.file_label.setText(f'📄 {file_name}')

            # 更新状态栏信息
            vertex_count = len(mesh.vertices)
            triangle_count = len(mesh.indices) // 3
            self.model_info_label.setText(f"顶点: {vertex_count:,} | 三角形: {triangle_count:,}")
            self.info_label.setText(f"已加载 {file_name}")

            self.progress_bar.setValue(100)
            self.progress_bar.setFormat("加载完成")
            QApplication.processEvents()

            print(f"Successfully loaded model with {vertex_count} vertices, {triangle_count} triangles")

            # 短暂显示完成状态后隐藏进度条
            QTimer.singleShot(1500, lambda: self.progress_bar.setVisible(False))

        except Exception as e:
            self.progress_bar.setVisible(False)
            QMessageBox.critical(self, '错误', f'加载模型失败: {str(e)}')
            print(f"Error loading model: {e}")

    def reset_view(self):
        """重置视角"""
        self.gl_widget.renderer.reset_view()
        self.gl_widget.update()

    def show_about(self):
        """显示关于对话框"""
        about_text = """
        <h2>3D Model Viewer</h2>
        <p><b>版本:</b> 1.0</p>
        <p><b>支持格式:</b> STL, OBJ</p>
        <p><b>功能特点:</b></p>
        <ul>
            <li>实时3D渲染</li>
            <li>鼠标拖拽旋转</li>
            <li>滚轮缩放</li>
            <li>自动模型居中</li>
            <li>多格式支持</li>
        </ul>
        <p><b>操作说明:</b></p>
        <ul>
            <li>鼠标左键拖拽: 旋转模型</li>
            <li>鼠标滚轮: 缩放模型</li>
            <li>Ctrl+R: 重置视角</li>
        </ul>
        <p>基于PyQt5 + OpenGL开发</p>
        """

        QMessageBox.about(self, "关于", about_text)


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
