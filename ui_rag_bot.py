# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ui_rag_bot.ui'
##
## Created by: Qt User Interface Compiler version 6.9.3
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QLineEdit, QMainWindow, QMenuBar,
    QPushButton, QSizePolicy, QStatusBar, QTextEdit,
    QVBoxLayout, QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(800, 600)
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.verticalLayout = QVBoxLayout(self.centralwidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.mode_button = QPushButton(self.centralwidget)
        self.mode_button.setObjectName(u"mode_button")

        self.verticalLayout.addWidget(self.mode_button)

        self.clear_button = QPushButton(self.centralwidget)
        self.clear_button.setObjectName(u"clear_button")

        self.verticalLayout.addWidget(self.clear_button)

        self.chat_display = QTextEdit(self.centralwidget)
        self.chat_display.setObjectName(u"chat_display")

        self.verticalLayout.addWidget(self.chat_display)

        self.input_field = QLineEdit(self.centralwidget)
        self.input_field.setObjectName(u"input_field")

        self.verticalLayout.addWidget(self.input_field)

        self.send_button = QPushButton(self.centralwidget)
        self.send_button.setObjectName(u"send_button")

        self.verticalLayout.addWidget(self.send_button)

        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 800, 22))
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MainWindow", None))
        self.mode_button.setText(QCoreApplication.translate("MainWindow", u"Clear Chat \U0001f9f9", None))
        self.clear_button.setText(QCoreApplication.translate("MainWindow", u"\U0001f319 Mode", None))
        self.send_button.setText(QCoreApplication.translate("MainWindow", u"Send \U0001f6eb", None))
    # retranslateUi

