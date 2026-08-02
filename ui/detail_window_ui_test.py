# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'detail_window.ui'
##
## Created by: Qt User Interface Compiler version 6.10.0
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
from PySide6.QtWidgets import (QAbstractSpinBox, QApplication, QCheckBox, QComboBox,
    QDateEdit, QDateTimeEdit, QDialog, QFrame,
    QGridLayout, QGroupBox, QHBoxLayout, QHeaderView,
    QLabel, QLayout, QLineEdit, QListView,
    QListWidget, QListWidgetItem, QPushButton, QRadioButton,
    QScrollArea, QSizePolicy, QSpacerItem, QSpinBox,
    QSplitter, QTabWidget, QTableWidget, QTableWidgetItem,
    QTextEdit, QVBoxLayout, QWidget)

class Ui_DetailWindow(object):
    def setupUi(self, DetailWindow):
        if not DetailWindow.objectName():
            DetailWindow.setObjectName(u"DetailWindow")
        DetailWindow.resize(1442, 934)
        DetailWindow.setMinimumSize(QSize(1000, 700))
        self.verticalLayout_main = QVBoxLayout(DetailWindow)
        self.verticalLayout_main.setObjectName(u"verticalLayout_main")
        self.tabWidget = QTabWidget(DetailWindow)
        self.tabWidget.setObjectName(u"tabWidget")
        self.tab_main = QWidget()
        self.tab_main.setObjectName(u"tab_main")
        self.verticalLayout_tab1 = QVBoxLayout(self.tab_main)
        self.verticalLayout_tab1.setObjectName(u"verticalLayout_tab1")
        self.horizontalSpacer_12 = QSpacerItem(40, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.verticalLayout_tab1.addItem(self.horizontalSpacer_12)

        self.label_num_exp = QLabel(self.tab_main)
        self.label_num_exp.setObjectName(u"label_num_exp")
        font = QFont()
        font.setPointSize(11)
        font.setBold(True)
        self.label_num_exp.setFont(font)
        self.label_num_exp.setAlignment(Qt.AlignCenter)

        self.verticalLayout_tab1.addWidget(self.label_num_exp)

        self.gridLayout_main_params = QGridLayout()
        self.gridLayout_main_params.setObjectName(u"gridLayout_main_params")
        self.labelResourceDesc = QLabel(self.tab_main)
        self.labelResourceDesc.setObjectName(u"labelResourceDesc")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.labelResourceDesc.sizePolicy().hasHeightForWidth())
        self.labelResourceDesc.setSizePolicy(sizePolicy)
        self.labelResourceDesc.setAlignment(Qt.AlignCenter)

        self.gridLayout_main_params.addWidget(self.labelResourceDesc, 7, 9, 1, 1)

        self.lineEditResource = QLineEdit(self.tab_main)
        self.lineEditResource.setObjectName(u"lineEditResource")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.lineEditResource.sizePolicy().hasHeightForWidth())
        self.lineEditResource.setSizePolicy(sizePolicy1)
        self.lineEditResource.setMaximumSize(QSize(180, 16777215))

        self.gridLayout_main_params.addWidget(self.lineEditResource, 7, 10, 1, 1)

        self.comboBoxTestMethodology = QComboBox(self.tab_main)
        self.comboBoxTestMethodology.setObjectName(u"comboBoxTestMethodology")

        self.gridLayout_main_params.addWidget(self.comboBoxTestMethodology, 8, 3, 1, 7)

        self.spinBoxTemp = QSpinBox(self.tab_main)
        self.spinBoxTemp.setObjectName(u"spinBoxTemp")
        sizePolicy1.setHeightForWidth(self.spinBoxTemp.sizePolicy().hasHeightForWidth())
        self.spinBoxTemp.setSizePolicy(sizePolicy1)
        self.spinBoxTemp.setMaximumSize(QSize(180, 16777215))
        self.spinBoxTemp.setMinimum(-150)
        self.spinBoxTemp.setMaximum(1000)

        self.gridLayout_main_params.addWidget(self.spinBoxTemp, 6, 10, 1, 1)

        self.comboBoxTestType = QComboBox(self.tab_main)
        self.comboBoxTestType.addItem("")
        self.comboBoxTestType.addItem("")
        self.comboBoxTestType.addItem("")
        self.comboBoxTestType.addItem("")
        self.comboBoxTestType.addItem("")
        self.comboBoxTestType.setObjectName(u"comboBoxTestType")

        self.gridLayout_main_params.addWidget(self.comboBoxTestType, 5, 3, 1, 5)

        self.horizontalSpacer_11 = QSpacerItem(20, 20, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_11, 4, 6, 1, 1)

        self.label_dn = QLabel(self.tab_main)
        self.label_dn.setObjectName(u"label_dn")

        self.gridLayout_main_params.addWidget(self.label_dn, 4, 1, 1, 1)

        self.lineEditModifiedBy = QLineEdit(self.tab_main)
        self.lineEditModifiedBy.setObjectName(u"lineEditModifiedBy")
        self.lineEditModifiedBy.setMinimumSize(QSize(0, 0))
        self.lineEditModifiedBy.setReadOnly(True)

        self.gridLayout_main_params.addWidget(self.lineEditModifiedBy, 2, 3, 1, 1)

        self.btnAddMethodology = QPushButton(self.tab_main)
        self.btnAddMethodology.setObjectName(u"btnAddMethodology")
        sizePolicy1.setHeightForWidth(self.btnAddMethodology.sizePolicy().hasHeightForWidth())
        self.btnAddMethodology.setSizePolicy(sizePolicy1)
        self.btnAddMethodology.setMaximumSize(QSize(180, 16777215))

        self.gridLayout_main_params.addWidget(self.btnAddMethodology, 8, 10, 1, 1)

        self.dateEditLastModified = QDateTimeEdit(self.tab_main)
        self.dateEditLastModified.setObjectName(u"dateEditLastModified")
        self.dateEditLastModified.setMinimumSize(QSize(130, 0))
        self.dateEditLastModified.setReadOnly(True)
        self.dateEditLastModified.setButtonSymbols(QAbstractSpinBox.NoButtons)

        self.gridLayout_main_params.addWidget(self.dateEditLastModified, 1, 3, 1, 1)

        self.horizontalSpacer_7 = QSpacerItem(10, 20, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_7, 2, 0, 1, 1)

        self.label_name = QLabel(self.tab_main)
        self.label_name.setObjectName(u"label_name")

        self.gridLayout_main_params.addWidget(self.label_name, 9, 1, 1, 1)

        self.horizontalSpacer_9 = QSpacerItem(20, 20, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_9, 4, 4, 1, 1)

        self.horizontalSpacer_5 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_5, 10, 10, 1, 1)

        self.horizontalSpacer_10 = QSpacerItem(20, 20, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_10, 2, 2, 1, 1)

        self.horizontalSpacer_4 = QSpacerItem(50, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_4, 0, 3, 1, 1)

        self.label_pn = QLabel(self.tab_main)
        self.label_pn.setObjectName(u"label_pn")

        self.gridLayout_main_params.addWidget(self.label_pn, 4, 5, 1, 1)

        self.dateEditEnd = QDateEdit(self.tab_main)
        self.dateEditEnd.setObjectName(u"dateEditEnd")
        self.dateEditEnd.setMinimumSize(QSize(90, 0))
        self.dateEditEnd.setCalendarPopup(True)

        self.gridLayout_main_params.addWidget(self.dateEditEnd, 2, 7, 1, 1)

        self.comboBoxStatus = QComboBox(self.tab_main)
        self.comboBoxStatus.addItem("")
        self.comboBoxStatus.addItem("")
        self.comboBoxStatus.addItem("")
        self.comboBoxStatus.addItem("")
        self.comboBoxStatus.setObjectName(u"comboBoxStatus")
        self.comboBoxStatus.setMaximumSize(QSize(180, 16777215))

        self.gridLayout_main_params.addWidget(self.comboBoxStatus, 1, 10, 1, 1)

        self.dateEditStart = QDateEdit(self.tab_main)
        self.dateEditStart.setObjectName(u"dateEditStart")
        self.dateEditStart.setMinimumSize(QSize(100, 0))
        self.dateEditStart.setCalendarPopup(True)

        self.gridLayout_main_params.addWidget(self.dateEditStart, 1, 7, 1, 1)

        self.lineEditDN = QLineEdit(self.tab_main)
        self.lineEditDN.setObjectName(u"lineEditDN")
        self.lineEditDN.setMaximumSize(QSize(16777215, 16777215))

        self.gridLayout_main_params.addWidget(self.lineEditDN, 4, 3, 1, 1)

        self.label_data_time = QLabel(self.tab_main)
        self.label_data_time.setObjectName(u"label_data_time")
        self.label_data_time.setMinimumSize(QSize(0, 0))

        self.gridLayout_main_params.addWidget(self.label_data_time, 1, 1, 1, 1)

        self.label_test_type = QLabel(self.tab_main)
        self.label_test_type.setObjectName(u"label_test_type")

        self.gridLayout_main_params.addWidget(self.label_test_type, 5, 1, 1, 1)

        self.lineEditPN = QLineEdit(self.tab_main)
        self.lineEditPN.setObjectName(u"lineEditPN")

        self.gridLayout_main_params.addWidget(self.lineEditPN, 4, 7, 1, 1)

        self.label_user_mod_last = QLabel(self.tab_main)
        self.label_user_mod_last.setObjectName(u"label_user_mod_last")
        self.label_user_mod_last.setMinimumSize(QSize(0, 0))
        self.label_user_mod_last.setMaximumSize(QSize(16777215, 16777215))

        self.gridLayout_main_params.addWidget(self.label_user_mod_last, 2, 1, 1, 1)

        self.horizontalSpacer_8 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_8, 1, 12, 1, 1)

        self.horizontalSpacer_15 = QSpacerItem(20, 20, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_15, 1, 8, 1, 1)

        self.label_end = QLabel(self.tab_main)
        self.label_end.setObjectName(u"label_end")
        self.label_end.setMinimumSize(QSize(77, 0))

        self.gridLayout_main_params.addWidget(self.label_end, 2, 5, 1, 1)

        self.horizontalSpacer_6 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_6, 3, 10, 1, 1)

        self.label_start = QLabel(self.tab_main)
        self.label_start.setObjectName(u"label_start")
        self.label_start.setMinimumSize(QSize(0, 0))

        self.gridLayout_main_params.addWidget(self.label_start, 1, 5, 1, 1)

        self.label = QLabel(self.tab_main)
        self.label.setObjectName(u"label")

        self.gridLayout_main_params.addWidget(self.label, 8, 1, 1, 1)

        self.label_status = QLabel(self.tab_main)
        self.label_status.setObjectName(u"label_status")

        self.gridLayout_main_params.addWidget(self.label_status, 1, 9, 1, 1)

        self.label_5 = QLabel(self.tab_main)
        self.label_5.setObjectName(u"label_5")

        self.gridLayout_main_params.addWidget(self.label_5, 6, 3, 1, 1)

        self.comboBoxLoadMethod = QComboBox(self.tab_main)
        self.comboBoxLoadMethod.addItem("")
        self.comboBoxLoadMethod.addItem("")
        self.comboBoxLoadMethod.setObjectName(u"comboBoxLoadMethod")
        self.comboBoxLoadMethod.setMaximumSize(QSize(180, 16777215))

        self.gridLayout_main_params.addWidget(self.comboBoxLoadMethod, 5, 10, 1, 1)

        self.label_6 = QLabel(self.tab_main)
        self.label_6.setObjectName(u"label_6")

        self.gridLayout_main_params.addWidget(self.label_6, 5, 9, 1, 1)

        self.lineEditTestName = QLineEdit(self.tab_main)
        self.lineEditTestName.setObjectName(u"lineEditTestName")
        sizePolicy2 = QSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Fixed)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(0)
        sizePolicy2.setHeightForWidth(self.lineEditTestName.sizePolicy().hasHeightForWidth())
        self.lineEditTestName.setSizePolicy(sizePolicy2)

        self.gridLayout_main_params.addWidget(self.lineEditTestName, 9, 3, 1, 8)

        self.lineEditMedium = QLineEdit(self.tab_main)
        self.lineEditMedium.setObjectName(u"lineEditMedium")

        self.gridLayout_main_params.addWidget(self.lineEditMedium, 7, 3, 1, 1)

        self.labelTemp = QLabel(self.tab_main)
        self.labelTemp.setObjectName(u"labelTemp")
        sizePolicy1.setHeightForWidth(self.labelTemp.sizePolicy().hasHeightForWidth())
        self.labelTemp.setSizePolicy(sizePolicy1)
        self.labelTemp.setMinimumSize(QSize(0, 20))
        self.labelTemp.setAlignment(Qt.AlignLeading|Qt.AlignLeft|Qt.AlignVCenter)

        self.gridLayout_main_params.addWidget(self.labelTemp, 6, 9, 1, 1)

        self.checkBoxHeat = QCheckBox(self.tab_main)
        self.checkBoxHeat.setObjectName(u"checkBoxHeat")
        self.checkBoxHeat.setMinimumSize(QSize(20, 0))

        self.gridLayout_main_params.addWidget(self.checkBoxHeat, 6, 7, 1, 1)

        self.label_resource = QLabel(self.tab_main)
        self.label_resource.setObjectName(u"label_resource")
        self.label_resource.setMinimumSize(QSize(20, 0))

        self.gridLayout_main_params.addWidget(self.label_resource, 7, 5, 1, 1)

        self.checkBoxResource = QCheckBox(self.tab_main)
        self.checkBoxResource.setObjectName(u"checkBoxResource")
        self.checkBoxResource.setEnabled(True)
        sizePolicy3 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy3.setHorizontalStretch(0)
        sizePolicy3.setVerticalStretch(0)
        sizePolicy3.setHeightForWidth(self.checkBoxResource.sizePolicy().hasHeightForWidth())
        self.checkBoxResource.setSizePolicy(sizePolicy3)
        self.checkBoxResource.setMinimumSize(QSize(20, 0))
        self.checkBoxResource.setTristate(False)

        self.gridLayout_main_params.addWidget(self.checkBoxResource, 7, 7, 1, 1)

        self.label_2 = QLabel(self.tab_main)
        self.label_2.setObjectName(u"label_2")

        self.gridLayout_main_params.addWidget(self.label_2, 6, 1, 1, 1)

        self.label_heat = QLabel(self.tab_main)
        self.label_heat.setObjectName(u"label_heat")
        sizePolicy4 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy4.setHorizontalStretch(0)
        sizePolicy4.setVerticalStretch(0)
        sizePolicy4.setHeightForWidth(self.label_heat.sizePolicy().hasHeightForWidth())
        self.label_heat.setSizePolicy(sizePolicy4)
        self.label_heat.setMinimumSize(QSize(0, 0))

        self.gridLayout_main_params.addWidget(self.label_heat, 6, 5, 1, 1)

        self.horizontalSpacer_16 = QSpacerItem(10, 20, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

        self.gridLayout_main_params.addItem(self.horizontalSpacer_16, 1, 11, 1, 1)


        self.verticalLayout_tab1.addLayout(self.gridLayout_main_params)

        self.groupBox_goal = QGroupBox(self.tab_main)
        self.groupBox_goal.setObjectName(u"groupBox_goal")
        self.verticalLayout_goal = QVBoxLayout(self.groupBox_goal)
        self.verticalLayout_goal.setObjectName(u"verticalLayout_goal")
        self.textEditGoal = QTextEdit(self.groupBox_goal)
        self.textEditGoal.setObjectName(u"textEditGoal")

        self.verticalLayout_goal.addWidget(self.textEditGoal)


        self.verticalLayout_tab1.addWidget(self.groupBox_goal)

        self.groupBox_objects = QGroupBox(self.tab_main)
        self.groupBox_objects.setObjectName(u"groupBox_objects")
        self.horizontalLayout_objects = QHBoxLayout(self.groupBox_objects)
        self.horizontalLayout_objects.setObjectName(u"horizontalLayout_objects")
        self.tableWidgetSpec = QTableWidget(self.groupBox_objects)
        if (self.tableWidgetSpec.columnCount() < 3):
            self.tableWidgetSpec.setColumnCount(3)
        __qtablewidgetitem = QTableWidgetItem()
        self.tableWidgetSpec.setHorizontalHeaderItem(0, __qtablewidgetitem)
        __qtablewidgetitem1 = QTableWidgetItem()
        self.tableWidgetSpec.setHorizontalHeaderItem(1, __qtablewidgetitem1)
        __qtablewidgetitem2 = QTableWidgetItem()
        self.tableWidgetSpec.setHorizontalHeaderItem(2, __qtablewidgetitem2)
        self.tableWidgetSpec.setObjectName(u"tableWidgetSpec")
        self.tableWidgetSpec.setColumnCount(3)

        self.horizontalLayout_objects.addWidget(self.tableWidgetSpec)

        self.verticalLayout_object_buttons = QVBoxLayout()
        self.verticalLayout_object_buttons.setObjectName(u"verticalLayout_object_buttons")
        self.btnAddObject = QPushButton(self.groupBox_objects)
        self.btnAddObject.setObjectName(u"btnAddObject")

        self.verticalLayout_object_buttons.addWidget(self.btnAddObject)

        self.btnDeleteObject = QPushButton(self.groupBox_objects)
        self.btnDeleteObject.setObjectName(u"btnDeleteObject")

        self.verticalLayout_object_buttons.addWidget(self.btnDeleteObject)

        self.verticalSpacer_objects = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_object_buttons.addItem(self.verticalSpacer_objects)


        self.horizontalLayout_objects.addLayout(self.verticalLayout_object_buttons)


        self.verticalLayout_tab1.addWidget(self.groupBox_objects)

        self.tabWidget.addTab(self.tab_main, "")
        self.tab_task = QWidget()
        self.tab_task.setObjectName(u"tab_task")
        self.verticalLayout_tab2 = QVBoxLayout(self.tab_task)
        self.verticalLayout_tab2.setObjectName(u"verticalLayout_tab2")
        self.groupBox_task = QGroupBox(self.tab_task)
        self.groupBox_task.setObjectName(u"groupBox_task")
        self.vboxLayout = QVBoxLayout(self.groupBox_task)
        self.vboxLayout.setObjectName(u"vboxLayout")
        self.textEditTasks = QTextEdit(self.groupBox_task)
        self.textEditTasks.setObjectName(u"textEditTasks")

        self.vboxLayout.addWidget(self.textEditTasks)

        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_2.addItem(self.horizontalSpacer)

        self.label_3 = QLabel(self.groupBox_task)
        self.label_3.setObjectName(u"label_3")

        self.horizontalLayout_2.addWidget(self.label_3)

        self.comboBoxIssuedBy = QComboBox(self.groupBox_task)
        self.comboBoxIssuedBy.setObjectName(u"comboBoxIssuedBy")
        self.comboBoxIssuedBy.setMaximumSize(QSize(250, 16777215))

        self.horizontalLayout_2.addWidget(self.comboBoxIssuedBy)

        self.horizontalLayout_2.setStretch(0, 1)
        self.horizontalLayout_2.setStretch(2, 1)

        self.vboxLayout.addLayout(self.horizontalLayout_2)


        self.verticalLayout_tab2.addWidget(self.groupBox_task)

        self.groupBox_construction = QGroupBox(self.tab_task)
        self.groupBox_construction.setObjectName(u"groupBox_construction")
        self.vboxLayout1 = QVBoxLayout(self.groupBox_construction)
        self.vboxLayout1.setObjectName(u"vboxLayout1")
        self.textEditConstruction = QTextEdit(self.groupBox_construction)
        self.textEditConstruction.setObjectName(u"textEditConstruction")

        self.vboxLayout1.addWidget(self.textEditConstruction)


        self.verticalLayout_tab2.addWidget(self.groupBox_construction)

        self.groupBox_photos_construction = QGroupBox(self.tab_task)
        self.groupBox_photos_construction.setObjectName(u"groupBox_photos_construction")
        self.vboxLayout2 = QVBoxLayout(self.groupBox_photos_construction)
        self.vboxLayout2.setObjectName(u"vboxLayout2")
        self.splitter_construction = QSplitter(self.groupBox_photos_construction)
        self.splitter_construction.setObjectName(u"splitter_construction")
        self.splitter_construction.setOrientation(Qt.Horizontal)
        self.listWidgetPhotos = QListWidget(self.splitter_construction)
        self.listWidgetPhotos.setObjectName(u"listWidgetPhotos")
        self.listWidgetPhotos.setIconSize(QSize(80, 80))
        self.listWidgetPhotos.setResizeMode(QListView.Adjust)
        self.listWidgetPhotos.setViewMode(QListView.IconMode)
        self.splitter_construction.addWidget(self.listWidgetPhotos)
        self.labelConstructionPreview = QLabel(self.splitter_construction)
        self.labelConstructionPreview.setObjectName(u"labelConstructionPreview")
        self.labelConstructionPreview.setMinimumSize(QSize(300, 300))
        self.labelConstructionPreview.setScaledContents(False)
        self.labelConstructionPreview.setAlignment(Qt.AlignCenter)
        self.splitter_construction.addWidget(self.labelConstructionPreview)

        self.vboxLayout2.addWidget(self.splitter_construction)

        self.hboxLayout = QHBoxLayout()
        self.hboxLayout.setObjectName(u"hboxLayout")
        self.btnAddConstructionPhoto = QPushButton(self.groupBox_photos_construction)
        self.btnAddConstructionPhoto.setObjectName(u"btnAddConstructionPhoto")

        self.hboxLayout.addWidget(self.btnAddConstructionPhoto)

        self.btnDeleteConstructionPhoto = QPushButton(self.groupBox_photos_construction)
        self.btnDeleteConstructionPhoto.setObjectName(u"btnDeleteConstructionPhoto")

        self.hboxLayout.addWidget(self.btnDeleteConstructionPhoto)

        self.horizontalSpacer_construction = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.hboxLayout.addItem(self.horizontalSpacer_construction)


        self.vboxLayout2.addLayout(self.hboxLayout)


        self.verticalLayout_tab2.addWidget(self.groupBox_photos_construction)

        self.tabWidget.addTab(self.tab_task, "")
        self.tab_equipment = QWidget()
        self.tab_equipment.setObjectName(u"tab_equipment")
        self.verticalLayout_4 = QVBoxLayout(self.tab_equipment)
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.verticalLayout_equip = QVBoxLayout()
        self.verticalLayout_equip.setObjectName(u"verticalLayout_equip")
        self.groupBox_links = QGroupBox(self.tab_equipment)
        self.groupBox_links.setObjectName(u"groupBox_links")
        self.horizontalLayout = QHBoxLayout(self.groupBox_links)
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.listWidgetLinks = QListWidget(self.groupBox_links)
        self.listWidgetLinks.setObjectName(u"listWidgetLinks")

        self.horizontalLayout.addWidget(self.listWidgetLinks)

        self.verticalLayout_3 = QVBoxLayout()
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.btnTestMap = QPushButton(self.groupBox_links)
        self.btnTestMap.setObjectName(u"btnTestMap")

        self.verticalLayout_3.addWidget(self.btnTestMap)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_3.addItem(self.verticalSpacer)


        self.horizontalLayout.addLayout(self.verticalLayout_3)


        self.verticalLayout_equip.addWidget(self.groupBox_links)

        self.groupBox_equip = QGroupBox(self.tab_equipment)
        self.groupBox_equip.setObjectName(u"groupBox_equip")
        self.horizontalLayout_5 = QHBoxLayout(self.groupBox_equip)
        self.horizontalLayout_5.setObjectName(u"horizontalLayout_5")
        self.tableWidgetEquipment = QTableWidget(self.groupBox_equip)
        if (self.tableWidgetEquipment.columnCount() < 3):
            self.tableWidgetEquipment.setColumnCount(3)
        __qtablewidgetitem3 = QTableWidgetItem()
        __qtablewidgetitem3.setTextAlignment(Qt.AlignCenter);
        self.tableWidgetEquipment.setHorizontalHeaderItem(0, __qtablewidgetitem3)
        __qtablewidgetitem4 = QTableWidgetItem()
        self.tableWidgetEquipment.setHorizontalHeaderItem(1, __qtablewidgetitem4)
        __qtablewidgetitem5 = QTableWidgetItem()
        __qtablewidgetitem5.setTextAlignment(Qt.AlignCenter);
        self.tableWidgetEquipment.setHorizontalHeaderItem(2, __qtablewidgetitem5)
        self.tableWidgetEquipment.setObjectName(u"tableWidgetEquipment")

        self.horizontalLayout_5.addWidget(self.tableWidgetEquipment)

        self.verticalLayout_2 = QVBoxLayout()
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.btnAddEquipment = QPushButton(self.groupBox_equip)
        self.btnAddEquipment.setObjectName(u"btnAddEquipment")
        self.btnAddEquipment.setMinimumSize(QSize(100, 0))

        self.verticalLayout_2.addWidget(self.btnAddEquipment)

        self.btnRemoveEquipment = QPushButton(self.groupBox_equip)
        self.btnRemoveEquipment.setObjectName(u"btnRemoveEquipment")
        self.btnRemoveEquipment.setMinimumSize(QSize(100, 0))

        self.verticalLayout_2.addWidget(self.btnRemoveEquipment)

        self.verticalSpacer_2 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_2.addItem(self.verticalSpacer_2)


        self.horizontalLayout_5.addLayout(self.verticalLayout_2)


        self.verticalLayout_equip.addWidget(self.groupBox_equip)

        self.groupBoxTorque = QGroupBox(self.tab_equipment)
        self.groupBoxTorque.setObjectName(u"groupBoxTorque")
        self.gridLayout = QGridLayout(self.groupBoxTorque)
        self.gridLayout.setObjectName(u"gridLayout")
        self.groupBoxTorqueInput = QGroupBox(self.groupBoxTorque)
        self.groupBoxTorqueInput.setObjectName(u"groupBoxTorqueInput")
        self.verticalLayout_5 = QVBoxLayout(self.groupBoxTorqueInput)
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.tableWidgetTorqueInput = QTableWidget(self.groupBoxTorqueInput)
        if (self.tableWidgetTorqueInput.columnCount() < 4):
            self.tableWidgetTorqueInput.setColumnCount(4)
        __qtablewidgetitem6 = QTableWidgetItem()
        self.tableWidgetTorqueInput.setHorizontalHeaderItem(0, __qtablewidgetitem6)
        __qtablewidgetitem7 = QTableWidgetItem()
        self.tableWidgetTorqueInput.setHorizontalHeaderItem(1, __qtablewidgetitem7)
        __qtablewidgetitem8 = QTableWidgetItem()
        self.tableWidgetTorqueInput.setHorizontalHeaderItem(2, __qtablewidgetitem8)
        __qtablewidgetitem9 = QTableWidgetItem()
        self.tableWidgetTorqueInput.setHorizontalHeaderItem(3, __qtablewidgetitem9)
        self.tableWidgetTorqueInput.setObjectName(u"tableWidgetTorqueInput")

        self.verticalLayout_5.addWidget(self.tableWidgetTorqueInput)

        self.horizontalLayout_6 = QHBoxLayout()
        self.horizontalLayout_6.setObjectName(u"horizontalLayout_6")
        self.horizontalSpacer_3 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_6.addItem(self.horizontalSpacer_3)

        self.btnAddRowInput = QPushButton(self.groupBoxTorqueInput)
        self.btnAddRowInput.setObjectName(u"btnAddRowInput")

        self.horizontalLayout_6.addWidget(self.btnAddRowInput)

        self.btnRemoveRowInput = QPushButton(self.groupBoxTorqueInput)
        self.btnRemoveRowInput.setObjectName(u"btnRemoveRowInput")

        self.horizontalLayout_6.addWidget(self.btnRemoveRowInput)


        self.verticalLayout_5.addLayout(self.horizontalLayout_6)


        self.gridLayout.addWidget(self.groupBoxTorqueInput, 1, 0, 1, 1)

        self.groupBoxTorqueoutput = QGroupBox(self.groupBoxTorque)
        self.groupBoxTorqueoutput.setObjectName(u"groupBoxTorqueoutput")
        self.verticalLayout_6 = QVBoxLayout(self.groupBoxTorqueoutput)
        self.verticalLayout_6.setObjectName(u"verticalLayout_6")
        self.tableWidgetTorqueOutput = QTableWidget(self.groupBoxTorqueoutput)
        if (self.tableWidgetTorqueOutput.columnCount() < 3):
            self.tableWidgetTorqueOutput.setColumnCount(3)
        __qtablewidgetitem10 = QTableWidgetItem()
        self.tableWidgetTorqueOutput.setHorizontalHeaderItem(0, __qtablewidgetitem10)
        __qtablewidgetitem11 = QTableWidgetItem()
        self.tableWidgetTorqueOutput.setHorizontalHeaderItem(1, __qtablewidgetitem11)
        __qtablewidgetitem12 = QTableWidgetItem()
        self.tableWidgetTorqueOutput.setHorizontalHeaderItem(2, __qtablewidgetitem12)
        self.tableWidgetTorqueOutput.setObjectName(u"tableWidgetTorqueOutput")

        self.verticalLayout_6.addWidget(self.tableWidgetTorqueOutput)

        self.horizontalLayout_7 = QHBoxLayout()
        self.horizontalLayout_7.setObjectName(u"horizontalLayout_7")
        self.horizontalSpacer_14 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_7.addItem(self.horizontalSpacer_14)

        self.btnAddRowOutput = QPushButton(self.groupBoxTorqueoutput)
        self.btnAddRowOutput.setObjectName(u"btnAddRowOutput")

        self.horizontalLayout_7.addWidget(self.btnAddRowOutput)

        self.btnRemoveRowOutput = QPushButton(self.groupBoxTorqueoutput)
        self.btnRemoveRowOutput.setObjectName(u"btnRemoveRowOutput")

        self.horizontalLayout_7.addWidget(self.btnRemoveRowOutput)


        self.verticalLayout_6.addLayout(self.horizontalLayout_7)


        self.gridLayout.addWidget(self.groupBoxTorqueoutput, 1, 1, 1, 1)

        self.checkBoxTorqueTest = QCheckBox(self.groupBoxTorque)
        self.checkBoxTorqueTest.setObjectName(u"checkBoxTorqueTest")

        self.gridLayout.addWidget(self.checkBoxTorqueTest, 0, 0, 1, 1)


        self.verticalLayout_equip.addWidget(self.groupBoxTorque)


        self.verticalLayout_4.addLayout(self.verticalLayout_equip)

        self.tabWidget.addTab(self.tab_equipment, "")
        self.tab_test = QWidget()
        self.tab_test.setObjectName(u"tab_test")
        self.verticalLayout_tab_test = QVBoxLayout(self.tab_test)
        self.verticalLayout_tab_test.setObjectName(u"verticalLayout_tab_test")
        self.verticalLayout_tab_test.setContentsMargins(0, 0, 0, 0)
        self.scrollArea_test = QScrollArea(self.tab_test)
        self.scrollArea_test.setObjectName(u"scrollArea_test")
        self.scrollArea_test.setFrameShape(QFrame.NoFrame)
        self.scrollArea_test.setWidgetResizable(True)
        self.scrollAreaWidgetContents_test = QWidget()
        self.scrollAreaWidgetContents_test.setObjectName(u"scrollAreaWidgetContents_test")
        self.scrollAreaWidgetContents_test.setGeometry(QRect(0, 0, 1401, 1002))
        self.verticalLayout_test_scroll = QVBoxLayout(self.scrollAreaWidgetContents_test)
        self.verticalLayout_test_scroll.setObjectName(u"verticalLayout_test_scroll")
        self.groupBox_load_schemes = QGroupBox(self.scrollAreaWidgetContents_test)
        self.groupBox_load_schemes.setObjectName(u"groupBox_load_schemes")
        self.horizontalLayout_load_schemes = QHBoxLayout(self.groupBox_load_schemes)
        self.horizontalLayout_load_schemes.setObjectName(u"horizontalLayout_load_schemes")
        self.horizontalSpacer_18 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_load_schemes.addItem(self.horizontalSpacer_18)

        self.verticalLayout_8 = QVBoxLayout()
        self.verticalLayout_8.setObjectName(u"verticalLayout_8")
        self.labelLoadScheme1 = QLabel(self.groupBox_load_schemes)
        self.labelLoadScheme1.setObjectName(u"labelLoadScheme1")
        self.labelLoadScheme1.setMinimumSize(QSize(300, 170))
        self.labelLoadScheme1.setFrameShape(QFrame.NoFrame)
        self.labelLoadScheme1.setPixmap(QPixmap(u"C:/Users/Agent Dedstroer/Desktop/\u0444\u043e\u0442\u043e/\u0441\u0445\u0435\u043c\u044b/convertico-1_256x256.png"))
        self.labelLoadScheme1.setScaledContents(False)
        self.labelLoadScheme1.setAlignment(Qt.AlignCenter)

        self.verticalLayout_8.addWidget(self.labelLoadScheme1)

        self.label_7 = QLabel(self.groupBox_load_schemes)
        self.label_7.setObjectName(u"label_7")
        self.label_7.setTextFormat(Qt.RichText)
        self.label_7.setAlignment(Qt.AlignCenter)

        self.verticalLayout_8.addWidget(self.label_7)

        self.label_8 = QLabel(self.groupBox_load_schemes)
        self.label_8.setObjectName(u"label_8")
        self.label_8.setAlignment(Qt.AlignCenter)

        self.verticalLayout_8.addWidget(self.label_8)


        self.horizontalLayout_load_schemes.addLayout(self.verticalLayout_8)

        self.horizontalSpacer_22 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_load_schemes.addItem(self.horizontalSpacer_22)

        self.line = QFrame(self.groupBox_load_schemes)
        self.line.setObjectName(u"line")
        self.line.setFrameShape(QFrame.Shape.VLine)
        self.line.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_load_schemes.addWidget(self.line)

        self.horizontalSpacer_17 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_load_schemes.addItem(self.horizontalSpacer_17)

        self.verticalLayout_9 = QVBoxLayout()
        self.verticalLayout_9.setObjectName(u"verticalLayout_9")
        self.labelLoadScheme2 = QLabel(self.groupBox_load_schemes)
        self.labelLoadScheme2.setObjectName(u"labelLoadScheme2")
        self.labelLoadScheme2.setMinimumSize(QSize(300, 150))
        self.labelLoadScheme2.setFrameShape(QFrame.NoFrame)
        self.labelLoadScheme2.setPixmap(QPixmap(u"C:/Users/Agent Dedstroer/Desktop/\u0444\u043e\u0442\u043e/\u0441\u0445\u0435\u043c\u044b/convertico-2_256x256.png"))
        self.labelLoadScheme2.setScaledContents(False)
        self.labelLoadScheme2.setAlignment(Qt.AlignCenter)

        self.verticalLayout_9.addWidget(self.labelLoadScheme2)

        self.label_10 = QLabel(self.groupBox_load_schemes)
        self.label_10.setObjectName(u"label_10")
        self.label_10.setAlignment(Qt.AlignCenter)

        self.verticalLayout_9.addWidget(self.label_10)

        self.label_9 = QLabel(self.groupBox_load_schemes)
        self.label_9.setObjectName(u"label_9")
        self.label_9.setAlignment(Qt.AlignCenter)

        self.verticalLayout_9.addWidget(self.label_9)


        self.horizontalLayout_load_schemes.addLayout(self.verticalLayout_9)

        self.horizontalSpacer_23 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_load_schemes.addItem(self.horizontalSpacer_23)

        self.line_2 = QFrame(self.groupBox_load_schemes)
        self.line_2.setObjectName(u"line_2")
        self.line_2.setFrameShape(QFrame.Shape.VLine)
        self.line_2.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_load_schemes.addWidget(self.line_2)

        self.horizontalSpacer_19 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_load_schemes.addItem(self.horizontalSpacer_19)

        self.verticalLayout_10 = QVBoxLayout()
        self.verticalLayout_10.setObjectName(u"verticalLayout_10")
        self.labelLoadScheme3 = QLabel(self.groupBox_load_schemes)
        self.labelLoadScheme3.setObjectName(u"labelLoadScheme3")
        self.labelLoadScheme3.setMinimumSize(QSize(300, 150))
        self.labelLoadScheme3.setFrameShape(QFrame.NoFrame)
        self.labelLoadScheme3.setPixmap(QPixmap(u"C:/Users/Agent Dedstroer/Desktop/\u0444\u043e\u0442\u043e/\u0441\u0445\u0435\u043c\u044b/convertico-3_256x256.png"))
        self.labelLoadScheme3.setScaledContents(False)
        self.labelLoadScheme3.setAlignment(Qt.AlignCenter)

        self.verticalLayout_10.addWidget(self.labelLoadScheme3)

        self.label_12 = QLabel(self.groupBox_load_schemes)
        self.label_12.setObjectName(u"label_12")
        self.label_12.setAlignment(Qt.AlignCenter)

        self.verticalLayout_10.addWidget(self.label_12)

        self.label_11 = QLabel(self.groupBox_load_schemes)
        self.label_11.setObjectName(u"label_11")
        self.label_11.setAlignment(Qt.AlignCenter)

        self.verticalLayout_10.addWidget(self.label_11)


        self.horizontalLayout_load_schemes.addLayout(self.verticalLayout_10)

        self.horizontalSpacer_24 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_load_schemes.addItem(self.horizontalSpacer_24)

        self.line_3 = QFrame(self.groupBox_load_schemes)
        self.line_3.setObjectName(u"line_3")
        self.line_3.setFrameShape(QFrame.Shape.VLine)
        self.line_3.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_load_schemes.addWidget(self.line_3)

        self.horizontalSpacer_20 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_load_schemes.addItem(self.horizontalSpacer_20)

        self.verticalLayout_11 = QVBoxLayout()
        self.verticalLayout_11.setObjectName(u"verticalLayout_11")
        self.labelLoadScheme4 = QLabel(self.groupBox_load_schemes)
        self.labelLoadScheme4.setObjectName(u"labelLoadScheme4")
        self.labelLoadScheme4.setMinimumSize(QSize(300, 150))
        self.labelLoadScheme4.setFrameShape(QFrame.NoFrame)
        self.labelLoadScheme4.setPixmap(QPixmap(u"C:/Users/Agent Dedstroer/Desktop/\u0444\u043e\u0442\u043e/\u0441\u0445\u0435\u043c\u044b/convertico-4_256x256.png"))
        self.labelLoadScheme4.setScaledContents(False)
        self.labelLoadScheme4.setAlignment(Qt.AlignCenter)

        self.verticalLayout_11.addWidget(self.labelLoadScheme4)

        self.label_14 = QLabel(self.groupBox_load_schemes)
        self.label_14.setObjectName(u"label_14")
        self.label_14.setAlignment(Qt.AlignCenter)

        self.verticalLayout_11.addWidget(self.label_14)

        self.label_13 = QLabel(self.groupBox_load_schemes)
        self.label_13.setObjectName(u"label_13")
        self.label_13.setAlignment(Qt.AlignCenter)

        self.verticalLayout_11.addWidget(self.label_13)


        self.horizontalLayout_load_schemes.addLayout(self.verticalLayout_11)

        self.horizontalSpacer_21 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_load_schemes.addItem(self.horizontalSpacer_21)


        self.verticalLayout_test_scroll.addWidget(self.groupBox_load_schemes)

        self.layout_control = QHBoxLayout()
        self.layout_control.setObjectName(u"layout_control")
        self.groupBox_input = QGroupBox(self.scrollAreaWidgetContents_test)
        self.groupBox_input.setObjectName(u"groupBox_input")
        sizePolicy5 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        sizePolicy5.setHorizontalStretch(1)
        sizePolicy5.setVerticalStretch(0)
        sizePolicy5.setHeightForWidth(self.groupBox_input.sizePolicy().hasHeightForWidth())
        self.groupBox_input.setSizePolicy(sizePolicy5)
        self.groupBox_input.setMinimumSize(QSize(0, 380))
        self.verticalLayout_input = QVBoxLayout(self.groupBox_input)
        self.verticalLayout_input.setObjectName(u"verticalLayout_input")
        self.verticalLayout_medium_input_header = QVBoxLayout()
        self.verticalLayout_medium_input_header.setObjectName(u"verticalLayout_medium_input_header")
        self.horizontalLayout_status_input = QHBoxLayout()
        self.horizontalLayout_status_input.setObjectName(u"horizontalLayout_status_input")
        self.horizontalSpacer_status_input = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_status_input.addItem(self.horizontalSpacer_status_input)

        self.labelInputStatus = QLabel(self.groupBox_input)
        self.labelInputStatus.setObjectName(u"labelInputStatus")
        self.labelInputStatus.setMinimumSize(QSize(140, 24))
        font1 = QFont()
        font1.setPointSize(10)
        font1.setBold(True)
        self.labelInputStatus.setFont(font1)
        self.labelInputStatus.setStyleSheet(u"color: gray;")
        self.labelInputStatus.setAlignment(Qt.AlignCenter)

        self.horizontalLayout_status_input.addWidget(self.labelInputStatus)


        self.verticalLayout_medium_input_header.addLayout(self.horizontalLayout_status_input)

        self.horizontalLayout_rniz_input = QHBoxLayout()
        self.horizontalLayout_rniz_input.setObjectName(u"horizontalLayout_rniz_input")
        self.label_rniz_input = QLabel(self.groupBox_input)
        self.label_rniz_input.setObjectName(u"label_rniz_input")
        self.label_rniz_input.setMinimumSize(QSize(90, 0))

        self.horizontalLayout_rniz_input.addWidget(self.label_rniz_input)

        self.comboBoxMediumLow_input = QComboBox(self.groupBox_input)
        self.comboBoxMediumLow_input.addItem("")
        self.comboBoxMediumLow_input.addItem("")
        self.comboBoxMediumLow_input.addItem("")
        self.comboBoxMediumLow_input.addItem("")
        self.comboBoxMediumLow_input.addItem("")
        self.comboBoxMediumLow_input.addItem("")
        self.comboBoxMediumLow_input.setObjectName(u"comboBoxMediumLow_input")

        self.horizontalLayout_rniz_input.addWidget(self.comboBoxMediumLow_input)

        self.label_rvys_input = QLabel(self.groupBox_input)
        self.label_rvys_input.setObjectName(u"label_rvys_input")
        self.label_rvys_input.setMinimumSize(QSize(90, 0))

        self.horizontalLayout_rniz_input.addWidget(self.label_rvys_input)

        self.comboBoxMediumHigh_input = QComboBox(self.groupBox_input)
        self.comboBoxMediumHigh_input.addItem("")
        self.comboBoxMediumHigh_input.addItem("")
        self.comboBoxMediumHigh_input.addItem("")
        self.comboBoxMediumHigh_input.addItem("")
        self.comboBoxMediumHigh_input.addItem("")
        self.comboBoxMediumHigh_input.addItem("")
        self.comboBoxMediumHigh_input.setObjectName(u"comboBoxMediumHigh_input")

        self.horizontalLayout_rniz_input.addWidget(self.comboBoxMediumHigh_input)


        self.verticalLayout_medium_input_header.addLayout(self.horizontalLayout_rniz_input)


        self.verticalLayout_input.addLayout(self.verticalLayout_medium_input_header)

        self.tableWidget = QTableWidget(self.groupBox_input)
        if (self.tableWidget.columnCount() < 2):
            self.tableWidget.setColumnCount(2)
        __qtablewidgetitem13 = QTableWidgetItem()
        self.tableWidget.setHorizontalHeaderItem(0, __qtablewidgetitem13)
        __qtablewidgetitem14 = QTableWidgetItem()
        self.tableWidget.setHorizontalHeaderItem(1, __qtablewidgetitem14)
        if (self.tableWidget.rowCount() < 5):
            self.tableWidget.setRowCount(5)
        font2 = QFont()
        font2.setBold(True)
        __qtablewidgetitem15 = QTableWidgetItem()
        __qtablewidgetitem15.setFont(font2);
        self.tableWidget.setVerticalHeaderItem(0, __qtablewidgetitem15)
        __qtablewidgetitem16 = QTableWidgetItem()
        self.tableWidget.setVerticalHeaderItem(1, __qtablewidgetitem16)
        __qtablewidgetitem17 = QTableWidgetItem()
        self.tableWidget.setVerticalHeaderItem(2, __qtablewidgetitem17)
        __qtablewidgetitem18 = QTableWidgetItem()
        self.tableWidget.setVerticalHeaderItem(3, __qtablewidgetitem18)
        __qtablewidgetitem19 = QTableWidgetItem()
        self.tableWidget.setVerticalHeaderItem(4, __qtablewidgetitem19)
        __qtablewidgetitem20 = QTableWidgetItem()
        self.tableWidget.setItem(0, 0, __qtablewidgetitem20)
        __qtablewidgetitem21 = QTableWidgetItem()
        self.tableWidget.setItem(0, 1, __qtablewidgetitem21)
        self.tableWidget.setObjectName(u"tableWidget")
        self.tableWidget.horizontalHeader().setDefaultSectionSize(100)

        self.verticalLayout_input.addWidget(self.tableWidget)

        self.line_input_bottom = QFrame(self.groupBox_input)
        self.line_input_bottom.setObjectName(u"line_input_bottom")
        self.line_input_bottom.setFrameShape(QFrame.Shape.HLine)
        self.line_input_bottom.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_input.addWidget(self.line_input_bottom)

        self.label_seal_test_title_input = QLabel(self.groupBox_input)
        self.label_seal_test_title_input.setObjectName(u"label_seal_test_title_input")
        self.label_seal_test_title_input.setFont(font2)

        self.verticalLayout_input.addWidget(self.label_seal_test_title_input)

        self.horizontalLayout_seal_closure_input = QHBoxLayout()
        self.horizontalLayout_seal_closure_input.setObjectName(u"horizontalLayout_seal_closure_input")
        self.label_seal_closure_input = QLabel(self.groupBox_input)
        self.label_seal_closure_input.setObjectName(u"label_seal_closure_input")

        self.horizontalLayout_seal_closure_input.addWidget(self.label_seal_closure_input)

        self.horizontalSpacer_seal_closure_input = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_seal_closure_input.addItem(self.horizontalSpacer_seal_closure_input)

        self.radioButtonClosurePassed_input = QRadioButton(self.groupBox_input)
        self.radioButtonClosurePassed_input.setObjectName(u"radioButtonClosurePassed_input")
        self.radioButtonClosurePassed_input.setStyleSheet(u"color: #2e7d32; font-weight: bold;")

        self.horizontalLayout_seal_closure_input.addWidget(self.radioButtonClosurePassed_input)

        self.radioButtonClosureFailed_input = QRadioButton(self.groupBox_input)
        self.radioButtonClosureFailed_input.setObjectName(u"radioButtonClosureFailed_input")
        self.radioButtonClosureFailed_input.setStyleSheet(u"color: #c62828; font-weight: bold;")

        self.horizontalLayout_seal_closure_input.addWidget(self.radioButtonClosureFailed_input)

        self.radioButtonClosureNotTested_input = QRadioButton(self.groupBox_input)
        self.radioButtonClosureNotTested_input.setObjectName(u"radioButtonClosureNotTested_input")
        self.radioButtonClosureNotTested_input.setStyleSheet(u"color: gray;")

        self.horizontalLayout_seal_closure_input.addWidget(self.radioButtonClosureNotTested_input)


        self.verticalLayout_input.addLayout(self.horizontalLayout_seal_closure_input)

        self.horizontalLayout_seal_external_input = QHBoxLayout()
        self.horizontalLayout_seal_external_input.setObjectName(u"horizontalLayout_seal_external_input")
        self.label_seal_external_input = QLabel(self.groupBox_input)
        self.label_seal_external_input.setObjectName(u"label_seal_external_input")

        self.horizontalLayout_seal_external_input.addWidget(self.label_seal_external_input)

        self.horizontalSpacer_seal_external_input = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_seal_external_input.addItem(self.horizontalSpacer_seal_external_input)

        self.radioButtonExternalPassed_input = QRadioButton(self.groupBox_input)
        self.radioButtonExternalPassed_input.setObjectName(u"radioButtonExternalPassed_input")
        self.radioButtonExternalPassed_input.setStyleSheet(u"color: #2e7d32; font-weight: bold;")

        self.horizontalLayout_seal_external_input.addWidget(self.radioButtonExternalPassed_input)

        self.radioButtonExternalFailed_input = QRadioButton(self.groupBox_input)
        self.radioButtonExternalFailed_input.setObjectName(u"radioButtonExternalFailed_input")
        self.radioButtonExternalFailed_input.setStyleSheet(u"color: #c62828; font-weight: bold;")

        self.horizontalLayout_seal_external_input.addWidget(self.radioButtonExternalFailed_input)

        self.radioButtonExternalNotTested_input = QRadioButton(self.groupBox_input)
        self.radioButtonExternalNotTested_input.setObjectName(u"radioButtonExternalNotTested_input")
        self.radioButtonExternalNotTested_input.setStyleSheet(u"color: gray;")

        self.horizontalLayout_seal_external_input.addWidget(self.radioButtonExternalNotTested_input)


        self.verticalLayout_input.addLayout(self.horizontalLayout_seal_external_input)

        self.verticalLayout_input.setStretch(1, 1)

        self.layout_control.addWidget(self.groupBox_input)

        self.groupBox_intermediate = QGroupBox(self.scrollAreaWidgetContents_test)
        self.groupBox_intermediate.setObjectName(u"groupBox_intermediate")
        sizePolicy5.setHeightForWidth(self.groupBox_intermediate.sizePolicy().hasHeightForWidth())
        self.groupBox_intermediate.setSizePolicy(sizePolicy5)
        self.groupBox_intermediate.setMinimumSize(QSize(0, 380))
        self.verticalLayout_intermediate = QVBoxLayout(self.groupBox_intermediate)
        self.verticalLayout_intermediate.setObjectName(u"verticalLayout_intermediate")
        self.verticalLayout_medium_intermediate_header = QVBoxLayout()
        self.verticalLayout_medium_intermediate_header.setObjectName(u"verticalLayout_medium_intermediate_header")
        self.horizontalLayout_status_intermediate = QHBoxLayout()
        self.horizontalLayout_status_intermediate.setObjectName(u"horizontalLayout_status_intermediate")
        self.horizontalSpacer_status_intermediate = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_status_intermediate.addItem(self.horizontalSpacer_status_intermediate)

        self.labelIntermediateStatus = QLabel(self.groupBox_intermediate)
        self.labelIntermediateStatus.setObjectName(u"labelIntermediateStatus")
        self.labelIntermediateStatus.setMinimumSize(QSize(140, 24))
        self.labelIntermediateStatus.setFont(font1)
        self.labelIntermediateStatus.setStyleSheet(u"color: gray;")
        self.labelIntermediateStatus.setAlignment(Qt.AlignCenter)

        self.horizontalLayout_status_intermediate.addWidget(self.labelIntermediateStatus)


        self.verticalLayout_medium_intermediate_header.addLayout(self.horizontalLayout_status_intermediate)

        self.horizontalLayout_rniz_intermediate = QHBoxLayout()
        self.horizontalLayout_rniz_intermediate.setObjectName(u"horizontalLayout_rniz_intermediate")
        self.label_rniz_intermediate = QLabel(self.groupBox_intermediate)
        self.label_rniz_intermediate.setObjectName(u"label_rniz_intermediate")
        self.label_rniz_intermediate.setMinimumSize(QSize(90, 0))

        self.horizontalLayout_rniz_intermediate.addWidget(self.label_rniz_intermediate)

        self.comboBoxMediumLow_intermediate = QComboBox(self.groupBox_intermediate)
        self.comboBoxMediumLow_intermediate.addItem("")
        self.comboBoxMediumLow_intermediate.addItem("")
        self.comboBoxMediumLow_intermediate.addItem("")
        self.comboBoxMediumLow_intermediate.addItem("")
        self.comboBoxMediumLow_intermediate.addItem("")
        self.comboBoxMediumLow_intermediate.addItem("")
        self.comboBoxMediumLow_intermediate.setObjectName(u"comboBoxMediumLow_intermediate")

        self.horizontalLayout_rniz_intermediate.addWidget(self.comboBoxMediumLow_intermediate)

        self.label_rvys_intermediate = QLabel(self.groupBox_intermediate)
        self.label_rvys_intermediate.setObjectName(u"label_rvys_intermediate")
        self.label_rvys_intermediate.setMinimumSize(QSize(90, 0))

        self.horizontalLayout_rniz_intermediate.addWidget(self.label_rvys_intermediate)

        self.comboBoxMediumHigh_intermediate = QComboBox(self.groupBox_intermediate)
        self.comboBoxMediumHigh_intermediate.addItem("")
        self.comboBoxMediumHigh_intermediate.addItem("")
        self.comboBoxMediumHigh_intermediate.addItem("")
        self.comboBoxMediumHigh_intermediate.addItem("")
        self.comboBoxMediumHigh_intermediate.addItem("")
        self.comboBoxMediumHigh_intermediate.addItem("")
        self.comboBoxMediumHigh_intermediate.setObjectName(u"comboBoxMediumHigh_intermediate")

        self.horizontalLayout_rniz_intermediate.addWidget(self.comboBoxMediumHigh_intermediate)


        self.verticalLayout_medium_intermediate_header.addLayout(self.horizontalLayout_rniz_intermediate)


        self.verticalLayout_intermediate.addLayout(self.verticalLayout_medium_intermediate_header)

        self.tableWidget_2 = QTableWidget(self.groupBox_intermediate)
        if (self.tableWidget_2.columnCount() < 2):
            self.tableWidget_2.setColumnCount(2)
        __qtablewidgetitem22 = QTableWidgetItem()
        self.tableWidget_2.setHorizontalHeaderItem(0, __qtablewidgetitem22)
        __qtablewidgetitem23 = QTableWidgetItem()
        self.tableWidget_2.setHorizontalHeaderItem(1, __qtablewidgetitem23)
        if (self.tableWidget_2.rowCount() < 1):
            self.tableWidget_2.setRowCount(1)
        __qtablewidgetitem24 = QTableWidgetItem()
        __qtablewidgetitem24.setFont(font2);
        self.tableWidget_2.setVerticalHeaderItem(0, __qtablewidgetitem24)
        __qtablewidgetitem25 = QTableWidgetItem()
        self.tableWidget_2.setItem(0, 0, __qtablewidgetitem25)
        __qtablewidgetitem26 = QTableWidgetItem()
        self.tableWidget_2.setItem(0, 1, __qtablewidgetitem26)
        self.tableWidget_2.setObjectName(u"tableWidget_2")

        self.verticalLayout_intermediate.addWidget(self.tableWidget_2)

        self.line_intermediate_bottom = QFrame(self.groupBox_intermediate)
        self.line_intermediate_bottom.setObjectName(u"line_intermediate_bottom")
        self.line_intermediate_bottom.setFrameShape(QFrame.Shape.HLine)
        self.line_intermediate_bottom.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_intermediate.addWidget(self.line_intermediate_bottom)

        self.label_seal_test_title_intermediate = QLabel(self.groupBox_intermediate)
        self.label_seal_test_title_intermediate.setObjectName(u"label_seal_test_title_intermediate")
        self.label_seal_test_title_intermediate.setFont(font2)

        self.verticalLayout_intermediate.addWidget(self.label_seal_test_title_intermediate)

        self.horizontalLayout_seal_closure_intermediate = QHBoxLayout()
        self.horizontalLayout_seal_closure_intermediate.setObjectName(u"horizontalLayout_seal_closure_intermediate")
        self.label_seal_closure_intermediate = QLabel(self.groupBox_intermediate)
        self.label_seal_closure_intermediate.setObjectName(u"label_seal_closure_intermediate")

        self.horizontalLayout_seal_closure_intermediate.addWidget(self.label_seal_closure_intermediate)

        self.horizontalSpacer_seal_closure_intermediate = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_seal_closure_intermediate.addItem(self.horizontalSpacer_seal_closure_intermediate)

        self.radioButtonClosurePassed_intermediate = QRadioButton(self.groupBox_intermediate)
        self.radioButtonClosurePassed_intermediate.setObjectName(u"radioButtonClosurePassed_intermediate")
        self.radioButtonClosurePassed_intermediate.setStyleSheet(u"color: #2e7d32; font-weight: bold;")

        self.horizontalLayout_seal_closure_intermediate.addWidget(self.radioButtonClosurePassed_intermediate)

        self.radioButtonClosureFailed_intermediate = QRadioButton(self.groupBox_intermediate)
        self.radioButtonClosureFailed_intermediate.setObjectName(u"radioButtonClosureFailed_intermediate")
        self.radioButtonClosureFailed_intermediate.setStyleSheet(u"color: #c62828; font-weight: bold;")

        self.horizontalLayout_seal_closure_intermediate.addWidget(self.radioButtonClosureFailed_intermediate)

        self.radioButtonClosureNotTested_intermediate = QRadioButton(self.groupBox_intermediate)
        self.radioButtonClosureNotTested_intermediate.setObjectName(u"radioButtonClosureNotTested_intermediate")
        self.radioButtonClosureNotTested_intermediate.setStyleSheet(u"color: gray;")

        self.horizontalLayout_seal_closure_intermediate.addWidget(self.radioButtonClosureNotTested_intermediate)


        self.verticalLayout_intermediate.addLayout(self.horizontalLayout_seal_closure_intermediate)

        self.horizontalLayout_seal_external_intermediate = QHBoxLayout()
        self.horizontalLayout_seal_external_intermediate.setObjectName(u"horizontalLayout_seal_external_intermediate")
        self.label_seal_external_intermediate = QLabel(self.groupBox_intermediate)
        self.label_seal_external_intermediate.setObjectName(u"label_seal_external_intermediate")

        self.horizontalLayout_seal_external_intermediate.addWidget(self.label_seal_external_intermediate)

        self.horizontalSpacer_seal_external_intermediate = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_seal_external_intermediate.addItem(self.horizontalSpacer_seal_external_intermediate)

        self.radioButtonExternalPassed_intermediate = QRadioButton(self.groupBox_intermediate)
        self.radioButtonExternalPassed_intermediate.setObjectName(u"radioButtonExternalPassed_intermediate")
        self.radioButtonExternalPassed_intermediate.setStyleSheet(u"color: #2e7d32; font-weight: bold;")

        self.horizontalLayout_seal_external_intermediate.addWidget(self.radioButtonExternalPassed_intermediate)

        self.radioButtonExternalFailed_intermediate = QRadioButton(self.groupBox_intermediate)
        self.radioButtonExternalFailed_intermediate.setObjectName(u"radioButtonExternalFailed_intermediate")
        self.radioButtonExternalFailed_intermediate.setStyleSheet(u"color: #c62828; font-weight: bold;")

        self.horizontalLayout_seal_external_intermediate.addWidget(self.radioButtonExternalFailed_intermediate)

        self.radioButtonExternalNotTested_intermediate = QRadioButton(self.groupBox_intermediate)
        self.radioButtonExternalNotTested_intermediate.setObjectName(u"radioButtonExternalNotTested_intermediate")
        self.radioButtonExternalNotTested_intermediate.setStyleSheet(u"color: gray;")

        self.horizontalLayout_seal_external_intermediate.addWidget(self.radioButtonExternalNotTested_intermediate)


        self.verticalLayout_intermediate.addLayout(self.horizontalLayout_seal_external_intermediate)

        self.verticalLayout_intermediate.setStretch(1, 1)

        self.layout_control.addWidget(self.groupBox_intermediate)

        self.groupBox_output = QGroupBox(self.scrollAreaWidgetContents_test)
        self.groupBox_output.setObjectName(u"groupBox_output")
        sizePolicy5.setHeightForWidth(self.groupBox_output.sizePolicy().hasHeightForWidth())
        self.groupBox_output.setSizePolicy(sizePolicy5)
        self.groupBox_output.setMinimumSize(QSize(0, 380))
        self.verticalLayout_output = QVBoxLayout(self.groupBox_output)
        self.verticalLayout_output.setObjectName(u"verticalLayout_output")
        self.verticalLayout_medium_output_header = QVBoxLayout()
        self.verticalLayout_medium_output_header.setObjectName(u"verticalLayout_medium_output_header")
        self.horizontalLayout_status_output = QHBoxLayout()
        self.horizontalLayout_status_output.setObjectName(u"horizontalLayout_status_output")
        self.horizontalSpacer_status_output = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_status_output.addItem(self.horizontalSpacer_status_output)

        self.labelOutputStatus = QLabel(self.groupBox_output)
        self.labelOutputStatus.setObjectName(u"labelOutputStatus")
        self.labelOutputStatus.setMinimumSize(QSize(140, 24))
        self.labelOutputStatus.setFont(font1)
        self.labelOutputStatus.setStyleSheet(u"color: gray;")
        self.labelOutputStatus.setAlignment(Qt.AlignCenter)

        self.horizontalLayout_status_output.addWidget(self.labelOutputStatus)


        self.verticalLayout_medium_output_header.addLayout(self.horizontalLayout_status_output)

        self.horizontalLayout_rniz_output = QHBoxLayout()
        self.horizontalLayout_rniz_output.setObjectName(u"horizontalLayout_rniz_output")
        self.label_rniz_output = QLabel(self.groupBox_output)
        self.label_rniz_output.setObjectName(u"label_rniz_output")
        self.label_rniz_output.setMinimumSize(QSize(90, 0))

        self.horizontalLayout_rniz_output.addWidget(self.label_rniz_output)

        self.comboBoxMediumLow_output = QComboBox(self.groupBox_output)
        self.comboBoxMediumLow_output.addItem("")
        self.comboBoxMediumLow_output.addItem("")
        self.comboBoxMediumLow_output.addItem("")
        self.comboBoxMediumLow_output.addItem("")
        self.comboBoxMediumLow_output.addItem("")
        self.comboBoxMediumLow_output.addItem("")
        self.comboBoxMediumLow_output.setObjectName(u"comboBoxMediumLow_output")

        self.horizontalLayout_rniz_output.addWidget(self.comboBoxMediumLow_output)

        self.label_rvys_output = QLabel(self.groupBox_output)
        self.label_rvys_output.setObjectName(u"label_rvys_output")
        self.label_rvys_output.setMinimumSize(QSize(90, 0))

        self.horizontalLayout_rniz_output.addWidget(self.label_rvys_output)

        self.comboBoxMediumHigh_output = QComboBox(self.groupBox_output)
        self.comboBoxMediumHigh_output.addItem("")
        self.comboBoxMediumHigh_output.addItem("")
        self.comboBoxMediumHigh_output.addItem("")
        self.comboBoxMediumHigh_output.addItem("")
        self.comboBoxMediumHigh_output.addItem("")
        self.comboBoxMediumHigh_output.addItem("")
        self.comboBoxMediumHigh_output.setObjectName(u"comboBoxMediumHigh_output")

        self.horizontalLayout_rniz_output.addWidget(self.comboBoxMediumHigh_output)


        self.verticalLayout_medium_output_header.addLayout(self.horizontalLayout_rniz_output)


        self.verticalLayout_output.addLayout(self.verticalLayout_medium_output_header)

        self.tableWidget_3 = QTableWidget(self.groupBox_output)
        if (self.tableWidget_3.columnCount() < 2):
            self.tableWidget_3.setColumnCount(2)
        __qtablewidgetitem27 = QTableWidgetItem()
        self.tableWidget_3.setHorizontalHeaderItem(0, __qtablewidgetitem27)
        __qtablewidgetitem28 = QTableWidgetItem()
        self.tableWidget_3.setHorizontalHeaderItem(1, __qtablewidgetitem28)
        if (self.tableWidget_3.rowCount() < 1):
            self.tableWidget_3.setRowCount(1)
        __qtablewidgetitem29 = QTableWidgetItem()
        __qtablewidgetitem29.setFont(font2);
        self.tableWidget_3.setVerticalHeaderItem(0, __qtablewidgetitem29)
        __qtablewidgetitem30 = QTableWidgetItem()
        self.tableWidget_3.setItem(0, 0, __qtablewidgetitem30)
        __qtablewidgetitem31 = QTableWidgetItem()
        self.tableWidget_3.setItem(0, 1, __qtablewidgetitem31)
        self.tableWidget_3.setObjectName(u"tableWidget_3")

        self.verticalLayout_output.addWidget(self.tableWidget_3)

        self.line_output_bottom = QFrame(self.groupBox_output)
        self.line_output_bottom.setObjectName(u"line_output_bottom")
        self.line_output_bottom.setFrameShape(QFrame.Shape.HLine)
        self.line_output_bottom.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_output.addWidget(self.line_output_bottom)

        self.label_seal_test_title_output = QLabel(self.groupBox_output)
        self.label_seal_test_title_output.setObjectName(u"label_seal_test_title_output")
        self.label_seal_test_title_output.setFont(font2)

        self.verticalLayout_output.addWidget(self.label_seal_test_title_output)

        self.horizontalLayout_seal_closure_output = QHBoxLayout()
        self.horizontalLayout_seal_closure_output.setObjectName(u"horizontalLayout_seal_closure_output")
        self.label_seal_closure_output = QLabel(self.groupBox_output)
        self.label_seal_closure_output.setObjectName(u"label_seal_closure_output")

        self.horizontalLayout_seal_closure_output.addWidget(self.label_seal_closure_output)

        self.horizontalSpacer_seal_closure_output = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_seal_closure_output.addItem(self.horizontalSpacer_seal_closure_output)

        self.radioButtonClosurePassed_output = QRadioButton(self.groupBox_output)
        self.radioButtonClosurePassed_output.setObjectName(u"radioButtonClosurePassed_output")
        self.radioButtonClosurePassed_output.setStyleSheet(u"color: #2e7d32; font-weight: bold;")

        self.horizontalLayout_seal_closure_output.addWidget(self.radioButtonClosurePassed_output)

        self.radioButtonClosureFailed_output = QRadioButton(self.groupBox_output)
        self.radioButtonClosureFailed_output.setObjectName(u"radioButtonClosureFailed_output")
        self.radioButtonClosureFailed_output.setStyleSheet(u"color: #c62828; font-weight: bold;")

        self.horizontalLayout_seal_closure_output.addWidget(self.radioButtonClosureFailed_output)

        self.radioButtonClosureNotTested_output = QRadioButton(self.groupBox_output)
        self.radioButtonClosureNotTested_output.setObjectName(u"radioButtonClosureNotTested_output")
        self.radioButtonClosureNotTested_output.setStyleSheet(u"color: gray;")

        self.horizontalLayout_seal_closure_output.addWidget(self.radioButtonClosureNotTested_output)


        self.verticalLayout_output.addLayout(self.horizontalLayout_seal_closure_output)

        self.horizontalLayout_seal_external_output = QHBoxLayout()
        self.horizontalLayout_seal_external_output.setObjectName(u"horizontalLayout_seal_external_output")
        self.label_seal_external_output = QLabel(self.groupBox_output)
        self.label_seal_external_output.setObjectName(u"label_seal_external_output")

        self.horizontalLayout_seal_external_output.addWidget(self.label_seal_external_output)

        self.horizontalSpacer_seal_external_output = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_seal_external_output.addItem(self.horizontalSpacer_seal_external_output)

        self.radioButtonExternalPassed_output = QRadioButton(self.groupBox_output)
        self.radioButtonExternalPassed_output.setObjectName(u"radioButtonExternalPassed_output")
        self.radioButtonExternalPassed_output.setStyleSheet(u"color: #2e7d32; font-weight: bold;")

        self.horizontalLayout_seal_external_output.addWidget(self.radioButtonExternalPassed_output)

        self.radioButtonExternalFailed_output = QRadioButton(self.groupBox_output)
        self.radioButtonExternalFailed_output.setObjectName(u"radioButtonExternalFailed_output")
        self.radioButtonExternalFailed_output.setStyleSheet(u"color: #c62828; font-weight: bold;")

        self.horizontalLayout_seal_external_output.addWidget(self.radioButtonExternalFailed_output)

        self.radioButtonExternalNotTested_output = QRadioButton(self.groupBox_output)
        self.radioButtonExternalNotTested_output.setObjectName(u"radioButtonExternalNotTested_output")
        self.radioButtonExternalNotTested_output.setStyleSheet(u"color: gray;")

        self.horizontalLayout_seal_external_output.addWidget(self.radioButtonExternalNotTested_output)


        self.verticalLayout_output.addLayout(self.horizontalLayout_seal_external_output)

        self.verticalLayout_output.setStretch(1, 1)

        self.layout_control.addWidget(self.groupBox_output)

        self.layout_control.setStretch(0, 1)
        self.layout_control.setStretch(1, 1)
        self.layout_control.setStretch(2, 1)

        self.verticalLayout_test_scroll.addLayout(self.layout_control)

        self.groupBox_cycles = QGroupBox(self.scrollAreaWidgetContents_test)
        self.groupBox_cycles.setObjectName(u"groupBox_cycles")
        sizePolicy6 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        sizePolicy6.setHorizontalStretch(0)
        sizePolicy6.setVerticalStretch(50)
        sizePolicy6.setHeightForWidth(self.groupBox_cycles.sizePolicy().hasHeightForWidth())
        self.groupBox_cycles.setSizePolicy(sizePolicy6)
        self.groupBox_cycles.setMinimumSize(QSize(0, 185))
        self.verticalLayout_7 = QVBoxLayout(self.groupBox_cycles)
        self.verticalLayout_7.setObjectName(u"verticalLayout_7")
        self.horizontalLayout_9 = QHBoxLayout()
        self.horizontalLayout_9.setObjectName(u"horizontalLayout_9")
        self.horizontalLayout_9.setSizeConstraint(QLayout.SetDefaultConstraint)
        self.tableWidget_4 = QTableWidget(self.groupBox_cycles)
        if (self.tableWidget_4.columnCount() < 4):
            self.tableWidget_4.setColumnCount(4)
        __qtablewidgetitem32 = QTableWidgetItem()
        self.tableWidget_4.setHorizontalHeaderItem(0, __qtablewidgetitem32)
        __qtablewidgetitem33 = QTableWidgetItem()
        self.tableWidget_4.setHorizontalHeaderItem(1, __qtablewidgetitem33)
        __qtablewidgetitem34 = QTableWidgetItem()
        self.tableWidget_4.setHorizontalHeaderItem(2, __qtablewidgetitem34)
        __qtablewidgetitem35 = QTableWidgetItem()
        self.tableWidget_4.setHorizontalHeaderItem(3, __qtablewidgetitem35)
        if (self.tableWidget_4.rowCount() < 2):
            self.tableWidget_4.setRowCount(2)
        __qtablewidgetitem36 = QTableWidgetItem()
        self.tableWidget_4.setVerticalHeaderItem(0, __qtablewidgetitem36)
        __qtablewidgetitem37 = QTableWidgetItem()
        self.tableWidget_4.setVerticalHeaderItem(1, __qtablewidgetitem37)
        self.tableWidget_4.setObjectName(u"tableWidget_4")
        self.tableWidget_4.setMinimumSize(QSize(0, 100))
        self.tableWidget_4.setTextElideMode(Qt.ElideLeft)
        self.tableWidget_4.setCornerButtonEnabled(False)
        self.tableWidget_4.horizontalHeader().setStretchLastSection(True)

        self.horizontalLayout_9.addWidget(self.tableWidget_4)

        self.verticalLayout_cycles_right = QVBoxLayout()
        self.verticalLayout_cycles_right.setObjectName(u"verticalLayout_cycles_right")
        self.verticalLayout_cycles_right.setSizeConstraint(QLayout.SetMinimumSize)
        self.label_failure_node = QLabel(self.groupBox_cycles)
        self.label_failure_node.setObjectName(u"label_failure_node")

        self.verticalLayout_cycles_right.addWidget(self.label_failure_node)

        self.comboBoxFailureNode = QComboBox(self.groupBox_cycles)
        self.comboBoxFailureNode.setObjectName(u"comboBoxFailureNode")
        self.comboBoxFailureNode.setMaximumSize(QSize(220, 16777215))
        self.comboBoxFailureNode.setEditable(True)

        self.verticalLayout_cycles_right.addWidget(self.comboBoxFailureNode)

        self.label_failure_cycle = QLabel(self.groupBox_cycles)
        self.label_failure_cycle.setObjectName(u"label_failure_cycle")

        self.verticalLayout_cycles_right.addWidget(self.label_failure_cycle)

        self.lineEditFailureCycle = QLineEdit(self.groupBox_cycles)
        self.lineEditFailureCycle.setObjectName(u"lineEditFailureCycle")
        self.lineEditFailureCycle.setMaximumSize(QSize(220, 16777215))

        self.verticalLayout_cycles_right.addWidget(self.lineEditFailureCycle)

        self.verticalSpacer_cycles_right = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_cycles_right.addItem(self.verticalSpacer_cycles_right)


        self.horizontalLayout_9.addLayout(self.verticalLayout_cycles_right)


        self.verticalLayout_7.addLayout(self.horizontalLayout_9)

        self.line_cycles_bottom = QFrame(self.groupBox_cycles)
        self.line_cycles_bottom.setObjectName(u"line_cycles_bottom")
        self.line_cycles_bottom.setFrameShape(QFrame.Shape.HLine)
        self.line_cycles_bottom.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_7.addWidget(self.line_cycles_bottom)

        self.horizontalLayout_resource_test = QHBoxLayout()
        self.horizontalLayout_resource_test.setObjectName(u"horizontalLayout_resource_test")
        self.label_resource_test_title = QLabel(self.groupBox_cycles)
        self.label_resource_test_title.setObjectName(u"label_resource_test_title")
        self.label_resource_test_title.setFont(font2)

        self.horizontalLayout_resource_test.addWidget(self.label_resource_test_title)

        self.radioButtonResourcePassed = QRadioButton(self.groupBox_cycles)
        self.radioButtonResourcePassed.setObjectName(u"radioButtonResourcePassed")
        self.radioButtonResourcePassed.setStyleSheet(u"color: #2e7d32; font-weight: bold;")

        self.horizontalLayout_resource_test.addWidget(self.radioButtonResourcePassed)

        self.radioButtonResourceFailed = QRadioButton(self.groupBox_cycles)
        self.radioButtonResourceFailed.setObjectName(u"radioButtonResourceFailed")
        self.radioButtonResourceFailed.setStyleSheet(u"color: #c62828; font-weight: bold;")

        self.horizontalLayout_resource_test.addWidget(self.radioButtonResourceFailed)

        self.radioButtonResourceNotTested = QRadioButton(self.groupBox_cycles)
        self.radioButtonResourceNotTested.setObjectName(u"radioButtonResourceNotTested")
        self.radioButtonResourceNotTested.setStyleSheet(u"color: gray;")

        self.horizontalLayout_resource_test.addWidget(self.radioButtonResourceNotTested)

        self.horizontalSpacer_resource = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_resource_test.addItem(self.horizontalSpacer_resource)

        self.labelResourceStatus = QLabel(self.groupBox_cycles)
        self.labelResourceStatus.setObjectName(u"labelResourceStatus")
        self.labelResourceStatus.setMinimumSize(QSize(140, 24))
        self.labelResourceStatus.setFont(font1)
        self.labelResourceStatus.setStyleSheet(u"color: gray;")
        self.labelResourceStatus.setAlignment(Qt.AlignCenter)

        self.horizontalLayout_resource_test.addWidget(self.labelResourceStatus)


        self.verticalLayout_7.addLayout(self.horizontalLayout_resource_test)


        self.verticalLayout_test_scroll.addWidget(self.groupBox_cycles)

        self.groupBox = QGroupBox(self.scrollAreaWidgetContents_test)
        self.groupBox.setObjectName(u"groupBox")
        sizePolicy4.setHeightForWidth(self.groupBox.sizePolicy().hasHeightForWidth())
        self.groupBox.setSizePolicy(sizePolicy4)
        self.groupBox.setMinimumSize(QSize(0, 150))
        self.verticalLayout = QVBoxLayout(self.groupBox)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.textEdit = QTextEdit(self.groupBox)
        self.textEdit.setObjectName(u"textEdit")

        self.verticalLayout.addWidget(self.textEdit)

        self.horizontalLayout_3 = QHBoxLayout()
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_3.addItem(self.horizontalSpacer_2)

        self.label_4 = QLabel(self.groupBox)
        self.label_4.setObjectName(u"label_4")

        self.horizontalLayout_3.addWidget(self.label_4)

        self.comboBoxConductedBy = QComboBox(self.groupBox)
        self.comboBoxConductedBy.setObjectName(u"comboBoxConductedBy")
        self.comboBoxConductedBy.setMaximumSize(QSize(250, 16777215))

        self.horizontalLayout_3.addWidget(self.comboBoxConductedBy)

        self.horizontalLayout_3.setStretch(0, 1)
        self.horizontalLayout_3.setStretch(2, 1)

        self.verticalLayout.addLayout(self.horizontalLayout_3)


        self.verticalLayout_test_scroll.addWidget(self.groupBox)

        self.verticalSpacer_test_bottom = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_test_scroll.addItem(self.verticalSpacer_test_bottom)

        self.verticalLayout_test_scroll.setStretch(4, 1)
        self.scrollArea_test.setWidget(self.scrollAreaWidgetContents_test)

        self.verticalLayout_tab_test.addWidget(self.scrollArea_test)

        self.tabWidget.addTab(self.tab_test, "")
        self.tab_result = QWidget()
        self.tab_result.setObjectName(u"tab_result")
        self.vboxLayout3 = QVBoxLayout(self.tab_result)
        self.vboxLayout3.setObjectName(u"vboxLayout3")
        self.groupBox_analysis = QGroupBox(self.tab_result)
        self.groupBox_analysis.setObjectName(u"groupBox_analysis")
        self.vboxLayout4 = QVBoxLayout(self.groupBox_analysis)
        self.vboxLayout4.setObjectName(u"vboxLayout4")
        self.horizontalLayout_analysis = QHBoxLayout()
        self.horizontalLayout_analysis.setObjectName(u"horizontalLayout_analysis")
        self.textEditAnalysis = QTextEdit(self.groupBox_analysis)
        self.textEditAnalysis.setObjectName(u"textEditAnalysis")

        self.horizontalLayout_analysis.addWidget(self.textEditAnalysis)

        self.verticalLayout_defects = QVBoxLayout()
        self.verticalLayout_defects.setObjectName(u"verticalLayout_defects")
        self.label_defects_title = QLabel(self.groupBox_analysis)
        self.label_defects_title.setObjectName(u"label_defects_title")
        self.label_defects_title.setFont(font2)

        self.verticalLayout_defects.addWidget(self.label_defects_title)

        self.label_defect_node_1 = QLabel(self.groupBox_analysis)
        self.label_defect_node_1.setObjectName(u"label_defect_node_1")

        self.verticalLayout_defects.addWidget(self.label_defect_node_1)

        self.comboBoxDefectNode_1 = QComboBox(self.groupBox_analysis)
        self.comboBoxDefectNode_1.setObjectName(u"comboBoxDefectNode_1")
        self.comboBoxDefectNode_1.setMaximumSize(QSize(220, 16777215))
        self.comboBoxDefectNode_1.setEditable(True)

        self.verticalLayout_defects.addWidget(self.comboBoxDefectNode_1)

        self.label_defect_category_1 = QLabel(self.groupBox_analysis)
        self.label_defect_category_1.setObjectName(u"label_defect_category_1")

        self.verticalLayout_defects.addWidget(self.label_defect_category_1)

        self.comboBoxDefectCategory_1 = QComboBox(self.groupBox_analysis)
        self.comboBoxDefectCategory_1.setObjectName(u"comboBoxDefectCategory_1")
        self.comboBoxDefectCategory_1.setMaximumSize(QSize(220, 16777215))
        self.comboBoxDefectCategory_1.setEditable(True)

        self.verticalLayout_defects.addWidget(self.comboBoxDefectCategory_1)

        self.line_defects_1 = QFrame(self.groupBox_analysis)
        self.line_defects_1.setObjectName(u"line_defects_1")
        self.line_defects_1.setFrameShape(QFrame.Shape.HLine)
        self.line_defects_1.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_defects.addWidget(self.line_defects_1)

        self.label_defect_node_2 = QLabel(self.groupBox_analysis)
        self.label_defect_node_2.setObjectName(u"label_defect_node_2")

        self.verticalLayout_defects.addWidget(self.label_defect_node_2)

        self.comboBoxDefectNode_2 = QComboBox(self.groupBox_analysis)
        self.comboBoxDefectNode_2.setObjectName(u"comboBoxDefectNode_2")
        self.comboBoxDefectNode_2.setMaximumSize(QSize(220, 16777215))
        self.comboBoxDefectNode_2.setEditable(True)

        self.verticalLayout_defects.addWidget(self.comboBoxDefectNode_2)

        self.label_defect_category_2 = QLabel(self.groupBox_analysis)
        self.label_defect_category_2.setObjectName(u"label_defect_category_2")

        self.verticalLayout_defects.addWidget(self.label_defect_category_2)

        self.comboBoxDefectCategory_2 = QComboBox(self.groupBox_analysis)
        self.comboBoxDefectCategory_2.setObjectName(u"comboBoxDefectCategory_2")
        self.comboBoxDefectCategory_2.setMaximumSize(QSize(220, 16777215))
        self.comboBoxDefectCategory_2.setEditable(True)

        self.verticalLayout_defects.addWidget(self.comboBoxDefectCategory_2)

        self.line_defects_2 = QFrame(self.groupBox_analysis)
        self.line_defects_2.setObjectName(u"line_defects_2")
        self.line_defects_2.setFrameShape(QFrame.Shape.HLine)
        self.line_defects_2.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_defects.addWidget(self.line_defects_2)

        self.label_defect_node_3 = QLabel(self.groupBox_analysis)
        self.label_defect_node_3.setObjectName(u"label_defect_node_3")

        self.verticalLayout_defects.addWidget(self.label_defect_node_3)

        self.comboBoxDefectNode_3 = QComboBox(self.groupBox_analysis)
        self.comboBoxDefectNode_3.setObjectName(u"comboBoxDefectNode_3")
        self.comboBoxDefectNode_3.setMaximumSize(QSize(220, 16777215))
        self.comboBoxDefectNode_3.setEditable(True)

        self.verticalLayout_defects.addWidget(self.comboBoxDefectNode_3)

        self.label_defect_category_3 = QLabel(self.groupBox_analysis)
        self.label_defect_category_3.setObjectName(u"label_defect_category_3")

        self.verticalLayout_defects.addWidget(self.label_defect_category_3)

        self.comboBoxDefectCategory_3 = QComboBox(self.groupBox_analysis)
        self.comboBoxDefectCategory_3.setObjectName(u"comboBoxDefectCategory_3")
        self.comboBoxDefectCategory_3.setMaximumSize(QSize(220, 16777215))
        self.comboBoxDefectCategory_3.setEditable(True)

        self.verticalLayout_defects.addWidget(self.comboBoxDefectCategory_3)

        self.verticalSpacer_defects = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_defects.addItem(self.verticalSpacer_defects)


        self.horizontalLayout_analysis.addLayout(self.verticalLayout_defects)

        self.horizontalLayout_analysis.setStretch(0, 3)
        self.horizontalLayout_analysis.setStretch(1, 1)

        self.vboxLayout4.addLayout(self.horizontalLayout_analysis)


        self.vboxLayout3.addWidget(self.groupBox_analysis)

        self.groupBox_conclusion = QGroupBox(self.tab_result)
        self.groupBox_conclusion.setObjectName(u"groupBox_conclusion")
        self.vboxLayout5 = QVBoxLayout(self.groupBox_conclusion)
        self.vboxLayout5.setObjectName(u"vboxLayout5")
        self.textEditConclusion = QTextEdit(self.groupBox_conclusion)
        self.textEditConclusion.setObjectName(u"textEditConclusion")

        self.vboxLayout5.addWidget(self.textEditConclusion)

        self.horizontalLayout_conclusion_result = QHBoxLayout()
        self.horizontalLayout_conclusion_result.setObjectName(u"horizontalLayout_conclusion_result")
        self.label_test_result = QLabel(self.groupBox_conclusion)
        self.label_test_result.setObjectName(u"label_test_result")
        self.label_test_result.setFont(font2)

        self.horizontalLayout_conclusion_result.addWidget(self.label_test_result)

        self.comboBoxTestResult = QComboBox(self.groupBox_conclusion)
        self.comboBoxTestResult.addItem("")
        self.comboBoxTestResult.addItem("")
        self.comboBoxTestResult.setObjectName(u"comboBoxTestResult")
        self.comboBoxTestResult.setMaximumSize(QSize(220, 16777215))

        self.horizontalLayout_conclusion_result.addWidget(self.comboBoxTestResult)

        self.horizontalSpacer_conclusion_result = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_conclusion_result.addItem(self.horizontalSpacer_conclusion_result)


        self.vboxLayout5.addLayout(self.horizontalLayout_conclusion_result)


        self.vboxLayout3.addWidget(self.groupBox_conclusion)

        self.groupBox_photos_result = QGroupBox(self.tab_result)
        self.groupBox_photos_result.setObjectName(u"groupBox_photos_result")
        self.vboxLayout6 = QVBoxLayout(self.groupBox_photos_result)
        self.vboxLayout6.setObjectName(u"vboxLayout6")
        self.splitter_result = QSplitter(self.groupBox_photos_result)
        self.splitter_result.setObjectName(u"splitter_result")
        self.splitter_result.setOrientation(Qt.Horizontal)
        self.listWidgetPhotos_2 = QListWidget(self.splitter_result)
        self.listWidgetPhotos_2.setObjectName(u"listWidgetPhotos_2")
        self.listWidgetPhotos_2.setIconSize(QSize(80, 80))
        self.listWidgetPhotos_2.setResizeMode(QListView.Adjust)
        self.listWidgetPhotos_2.setViewMode(QListView.IconMode)
        self.splitter_result.addWidget(self.listWidgetPhotos_2)
        self.labelResultPreview = QLabel(self.splitter_result)
        self.labelResultPreview.setObjectName(u"labelResultPreview")
        self.labelResultPreview.setMinimumSize(QSize(300, 300))
        self.labelResultPreview.setScaledContents(False)
        self.labelResultPreview.setAlignment(Qt.AlignCenter)
        self.splitter_result.addWidget(self.labelResultPreview)

        self.vboxLayout6.addWidget(self.splitter_result)

        self.hboxLayout1 = QHBoxLayout()
        self.hboxLayout1.setObjectName(u"hboxLayout1")
        self.btnAddResultPhoto = QPushButton(self.groupBox_photos_result)
        self.btnAddResultPhoto.setObjectName(u"btnAddResultPhoto")

        self.hboxLayout1.addWidget(self.btnAddResultPhoto)

        self.btnDeleteResultPhoto = QPushButton(self.groupBox_photos_result)
        self.btnDeleteResultPhoto.setObjectName(u"btnDeleteResultPhoto")

        self.hboxLayout1.addWidget(self.btnDeleteResultPhoto)

        self.horizontalSpacer_result = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.hboxLayout1.addItem(self.horizontalSpacer_result)


        self.vboxLayout6.addLayout(self.hboxLayout1)


        self.vboxLayout3.addWidget(self.groupBox_photos_result)

        self.horizontalLayout_4 = QHBoxLayout()
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.horizontalSpacer_13 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_4.addItem(self.horizontalSpacer_13)

        self.btnGenerateReport_word = QPushButton(self.tab_result)
        self.btnGenerateReport_word.setObjectName(u"btnGenerateReport_word")
        self.btnGenerateReport_word.setMinimumSize(QSize(250, 0))

        self.horizontalLayout_4.addWidget(self.btnGenerateReport_word)

        self.btnGenerateReport = QPushButton(self.tab_result)
        self.btnGenerateReport.setObjectName(u"btnGenerateReport")
        self.btnGenerateReport.setMaximumSize(QSize(250, 16777215))

        self.horizontalLayout_4.addWidget(self.btnGenerateReport)

        self.horizontalLayout_4.setStretch(2, 1)

        self.vboxLayout3.addLayout(self.horizontalLayout_4)

        self.tabWidget.addTab(self.tab_result, "")

        self.verticalLayout_main.addWidget(self.tabWidget)

        self.horizontalLayout_buttons = QHBoxLayout()
        self.horizontalLayout_buttons.setObjectName(u"horizontalLayout_buttons")
        self.horizontalSpacer_main = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_buttons.addItem(self.horizontalSpacer_main)

        self.btnCancel = QPushButton(DetailWindow)
        self.btnCancel.setObjectName(u"btnCancel")

        self.horizontalLayout_buttons.addWidget(self.btnCancel)

        self.btnOK = QPushButton(DetailWindow)
        self.btnOK.setObjectName(u"btnOK")

        self.horizontalLayout_buttons.addWidget(self.btnOK)


        self.verticalLayout_main.addLayout(self.horizontalLayout_buttons)


        self.retranslateUi(DetailWindow)

        self.tabWidget.setCurrentIndex(0)
        self.btnGenerateReport.setDefault(True)
        self.btnOK.setDefault(True)


        QMetaObject.connectSlotsByName(DetailWindow)
    # setupUi

    def retranslateUi(self, DetailWindow):
        DetailWindow.setWindowTitle(QCoreApplication.translate("DetailWindow", u"\u0414\u0435\u0442\u0430\u043b\u0438 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f", None))
        self.label_num_exp.setText(QCoreApplication.translate("DetailWindow", u"\u0418\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u0435 \u2116", None))
        self.labelResourceDesc.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e \u0446\u0438\u043a\u043b\u043e\u0432", None))
        self.spinBoxTemp.setSuffix(QCoreApplication.translate("DetailWindow", u"\u00b0C", None))
        self.comboBoxTestType.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0435\u0434\u0432\u0430\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u043e\u0435", None))
        self.comboBoxTestType.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0438\u0451\u043c\u043e\u0447\u043d\u043e\u0435", None))
        self.comboBoxTestType.setItemText(2, QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0438\u0451\u043c\u043e-\u0441\u0434\u0430\u0442\u043e\u0447\u043d\u043e\u0435", None))
        self.comboBoxTestType.setItemText(3, QCoreApplication.translate("DetailWindow", u"\u041f\u0435\u0440\u0435\u043e\u0434\u0438\u0447\u0435\u0441\u043a\u043e\u0435", None))
        self.comboBoxTestType.setItemText(4, QCoreApplication.translate("DetailWindow", u"\u0422\u0438\u043f\u043e\u0432\u043e\u0435", None))

        self.label_dn.setText(QCoreApplication.translate("DetailWindow", u"DN", None))
        self.btnAddMethodology.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c", None))
        self.label_name.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0430\u0437\u0432\u0430\u043d\u0438\u0435", None))
        self.label_pn.setText(QCoreApplication.translate("DetailWindow", u"PN", None))
        self.comboBoxStatus.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u0417\u0430\u043f\u043b\u0430\u043d\u0438\u0440\u043e\u0432\u0430\u043d\u043e", None))
        self.comboBoxStatus.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u0412 \u0440\u0430\u0431\u043e\u0442\u0435", None))
        self.comboBoxStatus.setItemText(2, QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.comboBoxStatus.setItemText(3, QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))

        self.label_data_time.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u0430\u0442\u0430 \u0438 \u0432\u0440\u0435\u043c\u044f \u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0435\u0433\u043e \u0438\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u044f:", None))
        self.label_test_type.setText(QCoreApplication.translate("DetailWindow", u"\u0412\u0438\u0434 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f \u043f\u043e \u043d\u0430\u0437\u043d\u0430\u0447\u0435\u043d\u0438\u044e:", None))
        self.label_user_mod_last.setText(QCoreApplication.translate("DetailWindow", u"\u0418\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u044f \u0432\u043d\u0435\u0441\u0435\u043d\u044b \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u0435\u043c:", None))
        self.label_end.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u0430\u0442\u0430 \u043e\u043a\u043e\u043d\u0447\u0430\u043d\u0438\u044f:", None))
        self.label_start.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u0430\u0442\u0430 \u043d\u0430\u0447\u0430\u043b\u0430:", None))
        self.label.setText(QCoreApplication.translate("DetailWindow", u"\u041c\u0435\u0442\u043e\u0434\u0438\u043a\u0430 \u043f\u0440\u043e\u0432\u0435\u0434\u0435\u043d\u0438\u044f \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f:", None))
        self.label_status.setText(QCoreApplication.translate("DetailWindow", u"\u0421\u0442\u0430\u0442\u0443\u0441 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f:", None))
        self.label_5.setText(QCoreApplication.translate("DetailWindow", u"\u0418\u0441\u043f\u044b\u0442\u0430\u0442\u0435\u043b\u044c\u043d\u0430\u044f \u0441\u0440\u0435\u0434\u0430", None))
        self.comboBoxLoadMethod.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u041f\u043d\u0435\u0432\u043c\u0430\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0439", None))
        self.comboBoxLoadMethod.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u0413\u0438\u0434\u0440\u0430\u0432\u043b\u0438\u0447\u0435\u0441\u043a\u0438\u0439", None))

        self.label_6.setText(QCoreApplication.translate("DetailWindow", u"\u041c\u0435\u0442\u043e\u0434 \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044f:", None))
        self.labelTemp.setText(QCoreApplication.translate("DetailWindow", u"\u0422\u0435\u043c\u043f\u0435\u0440\u0430\u0442\u0443\u0440\u0430          ", None))
        self.checkBoxHeat.setText("")
        self.label_resource.setText(QCoreApplication.translate("DetailWindow", u"\u0420\u0435\u0441\u0443\u0440\u0441", None))
        self.checkBoxResource.setText("")
        self.label_2.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0441\u043b\u043e\u0432\u0438\u044f \u043f\u0440\u043e\u0432\u0435\u0434\u0435\u043d\u0438\u044f \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f", None))
        self.label_heat.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0430\u0433\u0440\u0435\u0432 / \u043e\u0445\u043b\u0430\u0436\u0434\u0435\u043d\u0438\u0435", None))
        self.groupBox_goal.setTitle(QCoreApplication.translate("DetailWindow", u"\u0426\u0435\u043b\u044c \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f", None))
        self.groupBox_objects.setTitle(QCoreApplication.translate("DetailWindow", u"\u041e\u0431\u044a\u0435\u043a\u0442\u044b \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f", None))
        ___qtablewidgetitem = self.tableWidgetSpec.horizontalHeaderItem(0)
        ___qtablewidgetitem.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435", None));
        ___qtablewidgetitem1 = self.tableWidgetSpec.horizontalHeaderItem(1)
        ___qtablewidgetitem1.setText(QCoreApplication.translate("DetailWindow", u"\u041e\u0431\u043e\u0437\u043d\u0430\u0447\u0435\u043d\u0438\u0435", None));
        ___qtablewidgetitem2 = self.tableWidgetSpec.horizontalHeaderItem(2)
        ___qtablewidgetitem2.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u043e\u0434 1\u0421", None));
        self.btnAddObject.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c \u0437\u0430\u043f\u0438\u0441\u044c", None))
        self.btnDeleteObject.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0434\u0430\u043b\u0438\u0442\u044c", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_main), QCoreApplication.translate("DetailWindow", u"\u041e\u0441\u043d\u043e\u0432\u043d\u043e\u0435", None))
        self.groupBox_task.setTitle(QCoreApplication.translate("DetailWindow", u"\u0422\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0437\u0430\u0434\u0430\u043d\u0438\u0435", None))
        self.label_3.setText(QCoreApplication.translate("DetailWindow", u"\u0422\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0437\u0430\u0434\u0430\u043d\u0438\u0435 \u0432\u044b\u0434\u0430\u043b:", None))
        self.groupBox_construction.setTitle(QCoreApplication.translate("DetailWindow", u"\u041a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0442\u0438\u0432\u043d\u044b\u0435 \u043e\u0441\u043e\u0431\u0435\u043d\u043d\u043e\u0441\u0442\u0438", None))
        self.groupBox_photos_construction.setTitle(QCoreApplication.translate("DetailWindow", u"\u0424\u043e\u0442\u043e \u043a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0446\u0438\u0438", None))
        self.labelConstructionPreview.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435\u043e\u0431\u0445\u043e\u0434\u0438\u043c\u043e \u0434\u043e\u0431\u0430\u0432\u0438\u0442\u044c \u0444\u043e\u0442\u043e (\u0440\u0438\u0441), \u0432\u043d\u0435\u0441\u0435\u043d\u043d\u044b\u0445 \u0438\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u0439 \u0432 \u043a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0446\u0438\u044e \u043a\u0440\u0430\u043d\u0430", None))
        self.btnAddConstructionPhoto.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c \u0444\u043e\u0442\u043e", None))
        self.btnDeleteConstructionPhoto.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0434\u0430\u043b\u0438\u0442\u044c \u0444\u043e\u0442\u043e", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_task), QCoreApplication.translate("DetailWindow", u"\u0417\u0430\u0434\u0430\u043d\u0438\u0435", None))
        self.groupBox_links.setTitle(QCoreApplication.translate("DetailWindow", u"\u0421\u0432\u044f\u0437\u0430\u043d\u043d\u044b\u0435 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f", None))
        self.btnTestMap.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u0430\u0440\u0442\u0430 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u0439", None))
        self.groupBox_equip.setTitle(QCoreApplication.translate("DetailWindow", u"\u041e\u0441\u043d\u0430\u0441\u0442\u043a\u0430", None))
        ___qtablewidgetitem3 = self.tableWidgetEquipment.horizontalHeaderItem(0)
        ___qtablewidgetitem3.setText(QCoreApplication.translate("DetailWindow", u"\u041e\u0431\u043e\u0437\u043d\u0430\u0447\u0435\u043d\u0438\u0435", None));
        ___qtablewidgetitem4 = self.tableWidgetEquipment.horizontalHeaderItem(1)
        ___qtablewidgetitem4.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435", None));
        ___qtablewidgetitem5 = self.tableWidgetEquipment.horizontalHeaderItem(2)
        ___qtablewidgetitem5.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e", None));
        self.btnAddEquipment.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c", None))
        self.btnRemoveEquipment.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0434\u0430\u043b\u0438\u0442\u044c", None))
        self.groupBoxTorque.setTitle(QCoreApplication.translate("DetailWindow", u"\u0418\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u0435 \u043d\u0430 \u0444\u0443\u043d\u043a\u0446\u0438\u043e\u043d\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435", None))
        self.groupBoxTorqueInput.setTitle(QCoreApplication.translate("DetailWindow", u"\u0412\u0445\u043e\u0434\u043d\u043e\u0439 \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c", None))
        ___qtablewidgetitem6 = self.tableWidgetTorqueInput.horizontalHeaderItem(0)
        ___qtablewidgetitem6.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u043e\u0434\u0430\u0447\u0430", None));
        ___qtablewidgetitem7 = self.tableWidgetTorqueInput.horizontalHeaderItem(1)
        ___qtablewidgetitem7.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0435\u0440\u0435\u043f\u0430\u0434 \u0434\u0430\u0432\u043b\u0435\u043d\u0438\u044f", None));
        ___qtablewidgetitem8 = self.tableWidgetTorqueInput.horizontalHeaderItem(2)
        ___qtablewidgetitem8.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u0440\u0443\u0442\u044f\u0449\u0438\u0439 \u043c\u043e\u043c\u0435\u043d\u0442 (\u0440\u0430\u0441\u0447\u0451\u0442\u043d\u044b\u0439)", None));
        ___qtablewidgetitem9 = self.tableWidgetTorqueInput.horizontalHeaderItem(3)
        ___qtablewidgetitem9.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u0440\u0443\u0442\u044f\u0449\u0438\u0439 \u043c\u043e\u043c\u0435\u043d\u0442 (\u0444\u0430\u043a\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0439)", None));
        self.btnAddRowInput.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c", None))
        self.btnRemoveRowInput.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0434\u0430\u043b\u0438\u0442\u044c", None))
        self.groupBoxTorqueoutput.setTitle(QCoreApplication.translate("DetailWindow", u"\u041a\u043e\u043d\u0442\u0440\u043e\u043b\u044c \u043f\u043e\u0441\u043b\u0435 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f", None))
        ___qtablewidgetitem10 = self.tableWidgetTorqueOutput.horizontalHeaderItem(0)
        ___qtablewidgetitem10.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u043e\u0434\u0430\u0447\u0430", None));
        ___qtablewidgetitem11 = self.tableWidgetTorqueOutput.horizontalHeaderItem(1)
        ___qtablewidgetitem11.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0435\u0440\u0435\u043f\u0430\u0434 \u0434\u0430\u0432\u043b\u0435\u043d\u0438\u044f", None));
        ___qtablewidgetitem12 = self.tableWidgetTorqueOutput.horizontalHeaderItem(2)
        ___qtablewidgetitem12.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u0440\u0443\u0442\u044f\u0449\u0438\u0439 \u043c\u043e\u043c\u0435\u043d\u0442 (\u0444\u0430\u043a\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0439)", None));
        self.btnAddRowOutput.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c", None))
        self.btnRemoveRowOutput.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0434\u0430\u043b\u0438\u0442\u044c", None))
        self.checkBoxTorqueTest.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u043e\u0432\u0435\u0441\u0442\u0438 \u0437\u0430\u043c\u0435\u0440 \u043c\u043e\u043c\u0435\u043d\u0442\u0430 \u043a\u0440\u0443\u0447\u0435\u043d\u0438\u044f", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_equipment), QCoreApplication.translate("DetailWindow", u"\u041e\u0441\u043d\u0430\u0441\u0442\u043a\u0430 \u0438 \u0434\u0440.", None))
        self.groupBox_load_schemes.setTitle(QCoreApplication.translate("DetailWindow", u"\u0421\u0445\u0435\u043c\u044b \u043d\u0430\u0433\u0440\u0443\u0436\u0435\u043d\u0438\u044f", None))
        self.labelLoadScheme1.setText("")
        self.label_7.setText(QCoreApplication.translate("DetailWindow", u"\u041b\u0435\u0432\u044b\u0439 \u043f\u0440\u044f\u043c\u043e\u0439", None))
        self.label_8.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u043e\u0434\u0430\u0447\u0430 \u0432 \u043b\u0435\u0432\u044b\u0439 \u043f\u0430\u0442\u0440\u0443\u0431\u043e\u043a, \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c \u0438\u0437 \u043a\u043e\u0440\u043f\u0443\u0441\u0430", None))
        self.labelLoadScheme2.setText("")
        self.label_10.setText(QCoreApplication.translate("DetailWindow", u"\u041b\u0435\u0432\u044b\u0439 \u0440\u0435\u0432\u0435\u0440\u0441", None))
        self.label_9.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u043e\u0434\u0430\u0447\u0430 \u0432 \u043f\u0440\u0430\u0432\u044b\u0439 \u043f\u0430\u0442\u0440\u0443\u0431\u043e\u043a + \u043a\u043e\u0440\u043f\u0443\u0441, \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c - \u0441\u043b\u0435\u0432\u0430", None))
        self.labelLoadScheme3.setText("")
        self.label_12.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0430\u0432\u044b\u0439 \u043f\u0440\u044f\u043c\u043e\u0439", None))
        self.label_11.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u043e\u0434\u0430\u0447\u0430 \u0432 \u043f\u0440\u0430\u0432\u044b\u0439 \u043f\u0430\u0442\u0440\u0443\u0431\u043e\u043a, \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c \u0438\u0437 \u043a\u043e\u0440\u043f\u0443\u0441\u0430", None))
        self.labelLoadScheme4.setText("")
        self.label_14.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0430\u0432\u044b\u0439 \u0440\u0435\u0432\u0435\u0440\u0441", None))
        self.label_13.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u043e\u0434\u0430\u0447\u0430 \u0432 \u043b\u0435\u0432\u044b\u0439 + \u043a\u043e\u0440\u043f\u0443\u0441, \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c - \u0441\u043f\u0440\u0430\u0432\u0430", None))
        self.groupBox_input.setTitle(QCoreApplication.translate("DetailWindow", u"\u0412\u0445\u043e\u0434\u043d\u043e\u0439 \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c", None))
        self.labelInputStatus.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.label_rniz_input.setText(QCoreApplication.translate("DetailWindow", u"\u0421\u0440\u0435\u0434\u0430 \u0434\u043b\u044f \u0420\u043d\u0438\u0437:", None))
        self.comboBoxMediumLow_input.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0434\u0430", None))
        self.comboBoxMediumLow_input.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0437\u0434\u0443\u0445", None))
        self.comboBoxMediumLow_input.setItemText(2, QCoreApplication.translate("DetailWindow", u"\u0410\u0437\u043e\u0442", None))
        self.comboBoxMediumLow_input.setItemText(3, QCoreApplication.translate("DetailWindow", u"\u041c\u0430\u0441\u043b\u043e", None))
        self.comboBoxMediumLow_input.setItemText(4, QCoreApplication.translate("DetailWindow", u"\u041a\u0435\u0440\u043e\u0441\u0438\u043d", None))
        self.comboBoxMediumLow_input.setItemText(5, QCoreApplication.translate("DetailWindow", u"\u0414\u0440\u0443\u0433\u043e\u0435", None))

        self.label_rvys_input.setText(QCoreApplication.translate("DetailWindow", u"\u0421\u0440\u0435\u0434\u0430 \u0434\u043b\u044f \u0420\u0432\u044b\u0441:", None))
        self.comboBoxMediumHigh_input.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0434\u0430", None))
        self.comboBoxMediumHigh_input.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0437\u0434\u0443\u0445", None))
        self.comboBoxMediumHigh_input.setItemText(2, QCoreApplication.translate("DetailWindow", u"\u0410\u0437\u043e\u0442", None))
        self.comboBoxMediumHigh_input.setItemText(3, QCoreApplication.translate("DetailWindow", u"\u041c\u0430\u0441\u043b\u043e", None))
        self.comboBoxMediumHigh_input.setItemText(4, QCoreApplication.translate("DetailWindow", u"\u041a\u0435\u0440\u043e\u0441\u0438\u043d", None))
        self.comboBoxMediumHigh_input.setItemText(5, QCoreApplication.translate("DetailWindow", u"\u0414\u0440\u0443\u0433\u043e\u0435", None))

        ___qtablewidgetitem13 = self.tableWidget.verticalHeaderItem(0)
        ___qtablewidgetitem13.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u043e\u0434\u0430\u0447\u0430", None));
        ___qtablewidgetitem14 = self.tableWidget.verticalHeaderItem(1)
        ___qtablewidgetitem14.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0430\u0432\u044b\u0439 \u043f\u0430\u0442\u0440\u0443\u0431\u043e\u043a", None));
        ___qtablewidgetitem15 = self.tableWidget.verticalHeaderItem(2)
        ___qtablewidgetitem15.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0430\u0432\u044b\u0439 + \u043a\u043e\u0440\u043f\u0443\u0441", None));
        ___qtablewidgetitem16 = self.tableWidget.verticalHeaderItem(3)
        ___qtablewidgetitem16.setText(QCoreApplication.translate("DetailWindow", u"\u041b\u0435\u0432\u044b\u0439 \u043f\u0430\u0442\u0440\u0443\u0431\u043e\u043a", None));
        ___qtablewidgetitem17 = self.tableWidget.verticalHeaderItem(4)
        ___qtablewidgetitem17.setText(QCoreApplication.translate("DetailWindow", u"\u041b\u0435\u0432\u044b\u0439 + \u043a\u043e\u0440\u043f\u0443\u0441", None));

        __sortingEnabled = self.tableWidget.isSortingEnabled()
        self.tableWidget.setSortingEnabled(False)
        ___qtablewidgetitem18 = self.tableWidget.item(0, 0)
        ___qtablewidgetitem18.setText(QCoreApplication.translate("DetailWindow", u"\u0420\u0438\u0441\u043f =", None));
        ___qtablewidgetitem19 = self.tableWidget.item(0, 1)
        ___qtablewidgetitem19.setText(QCoreApplication.translate("DetailWindow", u"\u0420\u0438\u0441\u043f =", None));
        self.tableWidget.setSortingEnabled(__sortingEnabled)

        self.label_seal_test_title_input.setText(QCoreApplication.translate("DetailWindow", u"\u0418\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f \u043d\u0430 \u0433\u0435\u0440\u043c\u0435\u0442\u0438\u0447\u043d\u043e\u0441\u0442\u044c", None))
        self.label_seal_closure_input.setText(QCoreApplication.translate("DetailWindow", u"\u0417\u0430\u0442\u0432\u043e\u0440\u0430:", None))
        self.radioButtonClosurePassed_input.setText(QCoreApplication.translate("DetailWindow", u"\u2714 \u041f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonClosureFailed_input.setText(QCoreApplication.translate("DetailWindow", u"\u2716 \u041d\u0435 \u043f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonClosureNotTested_input.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.label_seal_external_input.setText(QCoreApplication.translate("DetailWindow", u"\u041a \u0432\u043d\u0435\u0448\u043d\u0435\u0439 \u0441\u0440\u0435\u0434\u0435:", None))
        self.radioButtonExternalPassed_input.setText(QCoreApplication.translate("DetailWindow", u"\u2714 \u041f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonExternalFailed_input.setText(QCoreApplication.translate("DetailWindow", u"\u2716 \u041d\u0435 \u043f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonExternalNotTested_input.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.groupBox_intermediate.setTitle(QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u043e\u043c\u0435\u0436\u0443\u0442\u043e\u0447\u043d\u044b\u0439 \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c", None))
        self.labelIntermediateStatus.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.label_rniz_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u0421\u0440\u0435\u0434\u0430 \u0434\u043b\u044f \u0420\u043d\u0438\u0437:", None))
        self.comboBoxMediumLow_intermediate.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0434\u0430", None))
        self.comboBoxMediumLow_intermediate.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0437\u0434\u0443\u0445", None))
        self.comboBoxMediumLow_intermediate.setItemText(2, QCoreApplication.translate("DetailWindow", u"\u0410\u0437\u043e\u0442", None))
        self.comboBoxMediumLow_intermediate.setItemText(3, QCoreApplication.translate("DetailWindow", u"\u041c\u0430\u0441\u043b\u043e", None))
        self.comboBoxMediumLow_intermediate.setItemText(4, QCoreApplication.translate("DetailWindow", u"\u041a\u0435\u0440\u043e\u0441\u0438\u043d", None))
        self.comboBoxMediumLow_intermediate.setItemText(5, QCoreApplication.translate("DetailWindow", u"\u0414\u0440\u0443\u0433\u043e\u0435", None))

        self.label_rvys_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u0421\u0440\u0435\u0434\u0430 \u0434\u043b\u044f \u0420\u0432\u044b\u0441:", None))
        self.comboBoxMediumHigh_intermediate.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0434\u0430", None))
        self.comboBoxMediumHigh_intermediate.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0437\u0434\u0443\u0445", None))
        self.comboBoxMediumHigh_intermediate.setItemText(2, QCoreApplication.translate("DetailWindow", u"\u0410\u0437\u043e\u0442", None))
        self.comboBoxMediumHigh_intermediate.setItemText(3, QCoreApplication.translate("DetailWindow", u"\u041c\u0430\u0441\u043b\u043e", None))
        self.comboBoxMediumHigh_intermediate.setItemText(4, QCoreApplication.translate("DetailWindow", u"\u041a\u0435\u0440\u043e\u0441\u0438\u043d", None))
        self.comboBoxMediumHigh_intermediate.setItemText(5, QCoreApplication.translate("DetailWindow", u"\u0414\u0440\u0443\u0433\u043e\u0435", None))

        ___qtablewidgetitem20 = self.tableWidget_2.horizontalHeaderItem(0)
        ___qtablewidgetitem20.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0430\u0440\u0430\u043c\u0435\u0442\u0440", None));
        ___qtablewidgetitem21 = self.tableWidget_2.horizontalHeaderItem(1)
        ___qtablewidgetitem21.setText(QCoreApplication.translate("DetailWindow", u"\u0417\u043d\u0430\u0447\u0435\u043d\u0438\u0435", None));
        ___qtablewidgetitem22 = self.tableWidget_2.verticalHeaderItem(0)
        ___qtablewidgetitem22.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u043e\u0434\u0430\u0447\u0430", None));

        __sortingEnabled1 = self.tableWidget_2.isSortingEnabled()
        self.tableWidget_2.setSortingEnabled(False)
        ___qtablewidgetitem23 = self.tableWidget_2.item(0, 0)
        ___qtablewidgetitem23.setText(QCoreApplication.translate("DetailWindow", u"\u0420\u0438\u0441\u043f = ", None));
        ___qtablewidgetitem24 = self.tableWidget_2.item(0, 1)
        ___qtablewidgetitem24.setText(QCoreApplication.translate("DetailWindow", u"\u0420\u0438\u0441\u043f = ", None));
        self.tableWidget_2.setSortingEnabled(__sortingEnabled1)

        self.label_seal_test_title_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u0418\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f \u043d\u0430 \u0433\u0435\u0440\u043c\u0435\u0442\u0438\u0447\u043d\u043e\u0441\u0442\u044c", None))
        self.label_seal_closure_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u0417\u0430\u0442\u0432\u043e\u0440\u0430:", None))
        self.radioButtonClosurePassed_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u2714 \u041f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonClosureFailed_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u2716 \u041d\u0435 \u043f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonClosureNotTested_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.label_seal_external_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u041a \u0432\u043d\u0435\u0448\u043d\u0435\u0439 \u0441\u0440\u0435\u0434\u0435:", None))
        self.radioButtonExternalPassed_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u2714 \u041f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonExternalFailed_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u2716 \u041d\u0435 \u043f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonExternalNotTested_intermediate.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.groupBox_output.setTitle(QCoreApplication.translate("DetailWindow", u"\u041a\u043e\u043d\u0442\u0440\u043e\u043b\u044c \u043f\u043e\u0441\u043b\u0435 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f", None))
        self.labelOutputStatus.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.label_rniz_output.setText(QCoreApplication.translate("DetailWindow", u"\u0421\u0440\u0435\u0434\u0430 \u0434\u043b\u044f \u0420\u043d\u0438\u0437:", None))
        self.comboBoxMediumLow_output.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0434\u0430", None))
        self.comboBoxMediumLow_output.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0437\u0434\u0443\u0445", None))
        self.comboBoxMediumLow_output.setItemText(2, QCoreApplication.translate("DetailWindow", u"\u0410\u0437\u043e\u0442", None))
        self.comboBoxMediumLow_output.setItemText(3, QCoreApplication.translate("DetailWindow", u"\u041c\u0430\u0441\u043b\u043e", None))
        self.comboBoxMediumLow_output.setItemText(4, QCoreApplication.translate("DetailWindow", u"\u041a\u0435\u0440\u043e\u0441\u0438\u043d", None))
        self.comboBoxMediumLow_output.setItemText(5, QCoreApplication.translate("DetailWindow", u"\u0414\u0440\u0443\u0433\u043e\u0435", None))

        self.label_rvys_output.setText(QCoreApplication.translate("DetailWindow", u"\u0421\u0440\u0435\u0434\u0430 \u0434\u043b\u044f \u0420\u0432\u044b\u0441:", None))
        self.comboBoxMediumHigh_output.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0434\u0430", None))
        self.comboBoxMediumHigh_output.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u0412\u043e\u0437\u0434\u0443\u0445", None))
        self.comboBoxMediumHigh_output.setItemText(2, QCoreApplication.translate("DetailWindow", u"\u0410\u0437\u043e\u0442", None))
        self.comboBoxMediumHigh_output.setItemText(3, QCoreApplication.translate("DetailWindow", u"\u041c\u0430\u0441\u043b\u043e", None))
        self.comboBoxMediumHigh_output.setItemText(4, QCoreApplication.translate("DetailWindow", u"\u041a\u0435\u0440\u043e\u0441\u0438\u043d", None))
        self.comboBoxMediumHigh_output.setItemText(5, QCoreApplication.translate("DetailWindow", u"\u0414\u0440\u0443\u0433\u043e\u0435", None))

        ___qtablewidgetitem25 = self.tableWidget_3.horizontalHeaderItem(0)
        ___qtablewidgetitem25.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0430\u0440\u0430\u043c\u0435\u0442\u0440", None));
        ___qtablewidgetitem26 = self.tableWidget_3.horizontalHeaderItem(1)
        ___qtablewidgetitem26.setText(QCoreApplication.translate("DetailWindow", u"\u0417\u043d\u0430\u0447\u0435\u043d\u0438\u0435", None));
        ___qtablewidgetitem27 = self.tableWidget_3.verticalHeaderItem(0)
        ___qtablewidgetitem27.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u043e\u0434\u0430\u0447\u0430", None));

        __sortingEnabled2 = self.tableWidget_3.isSortingEnabled()
        self.tableWidget_3.setSortingEnabled(False)
        ___qtablewidgetitem28 = self.tableWidget_3.item(0, 0)
        ___qtablewidgetitem28.setText(QCoreApplication.translate("DetailWindow", u"\u0420\u0438\u0441\u043f = ", None));
        ___qtablewidgetitem29 = self.tableWidget_3.item(0, 1)
        ___qtablewidgetitem29.setText(QCoreApplication.translate("DetailWindow", u"\u0420\u0438\u0441\u043f =", None));
        self.tableWidget_3.setSortingEnabled(__sortingEnabled2)

        self.label_seal_test_title_output.setText(QCoreApplication.translate("DetailWindow", u"\u0418\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f \u043d\u0430 \u0433\u0435\u0440\u043c\u0435\u0442\u0438\u0447\u043d\u043e\u0441\u0442\u044c", None))
        self.label_seal_closure_output.setText(QCoreApplication.translate("DetailWindow", u"\u0417\u0430\u0442\u0432\u043e\u0440\u0430:", None))
        self.radioButtonClosurePassed_output.setText(QCoreApplication.translate("DetailWindow", u"\u2714 \u041f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonClosureFailed_output.setText(QCoreApplication.translate("DetailWindow", u"\u2716 \u041d\u0435 \u043f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonClosureNotTested_output.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.label_seal_external_output.setText(QCoreApplication.translate("DetailWindow", u"\u041a \u0432\u043d\u0435\u0448\u043d\u0435\u0439 \u0441\u0440\u0435\u0434\u0435:", None))
        self.radioButtonExternalPassed_output.setText(QCoreApplication.translate("DetailWindow", u"\u2714 \u041f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonExternalFailed_output.setText(QCoreApplication.translate("DetailWindow", u"\u2716 \u041d\u0435 \u043f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonExternalNotTested_output.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.groupBox_cycles.setTitle(QCoreApplication.translate("DetailWindow", u"\u0426\u0438\u043a\u043b\u044b", None))
        ___qtablewidgetitem30 = self.tableWidget_4.horizontalHeaderItem(0)
        ___qtablewidgetitem30.setText(QCoreApplication.translate("DetailWindow", u"\u041b\u0435\u0432\u044b\u0439 \u043f\u0430\u0442\u0440\u0443\u0431\u043e\u043a", None));
        ___qtablewidgetitem31 = self.tableWidget_4.horizontalHeaderItem(1)
        ___qtablewidgetitem31.setText(QCoreApplication.translate("DetailWindow", u"\u041b\u0435\u0432\u044b\u0439 + \u043a\u043e\u0440\u043f\u0443\u0441", None));
        ___qtablewidgetitem32 = self.tableWidget_4.horizontalHeaderItem(2)
        ___qtablewidgetitem32.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0430\u0432\u044b\u0439 \u043f\u0430\u0442\u0440\u0443\u0431\u043e\u043a", None));
        ___qtablewidgetitem33 = self.tableWidget_4.horizontalHeaderItem(3)
        ___qtablewidgetitem33.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0430\u0432\u044b\u0439 + \u043a\u043e\u0440\u043f\u0443\u0441", None));
        ___qtablewidgetitem34 = self.tableWidget_4.verticalHeaderItem(0)
        ___qtablewidgetitem34.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0435\u0440\u0435\u043f\u0430\u0434 \u0434\u0430\u0432\u043b\u0435\u043d\u0438\u044f (\u043f\u0440\u0438 \u0440\u0435\u0441\u0443\u0440\u0441\u0435)", None));
        ___qtablewidgetitem35 = self.tableWidget_4.verticalHeaderItem(1)
        ___qtablewidgetitem35.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e \u0446\u0438\u043a\u043b\u043e\u0432", None));
        self.label_failure_node.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0437\u0435\u043b \u043e\u0442\u043a\u0430\u0437\u0430:", None))
        self.label_failure_cycle.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0430 \u043a\u0430\u043a\u043e\u043c \u0446\u0438\u043a\u043b\u0435:", None))
        self.lineEditFailureCycle.setPlaceholderText(QCoreApplication.translate("DetailWindow", u"\u043d\u043e\u043c\u0435\u0440 \u0446\u0438\u043a\u043b\u0430", None))
        self.label_resource_test_title.setText(QCoreApplication.translate("DetailWindow", u"\u0420\u0435\u0441\u0443\u0440\u0441\u043d\u043e\u0435 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u0435:", None))
        self.radioButtonResourcePassed.setText(QCoreApplication.translate("DetailWindow", u"\u2714 \u041f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonResourceFailed.setText(QCoreApplication.translate("DetailWindow", u"\u2716 \u041d\u0435 \u043f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.radioButtonResourceNotTested.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.labelResourceStatus.setText(QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b\u043e\u0441\u044c", None))
        self.groupBox.setTitle(QCoreApplication.translate("DetailWindow", u"\u0417\u0430\u043c\u0435\u0447\u0430\u043d\u0438\u044f \u043a \u043f\u0440\u043e\u0432\u0435\u0434\u0435\u043d\u0438\u044e \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f", None))
        self.label_4.setText(QCoreApplication.translate("DetailWindow", u"\u0418\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u0435 \u043f\u0440\u043e\u0432\u043e\u0434\u0438\u043b:", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_test), QCoreApplication.translate("DetailWindow", u"\u0418\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u0435", None))
        self.groupBox_analysis.setTitle(QCoreApplication.translate("DetailWindow", u"\u0410\u043d\u0430\u043b\u0438\u0437 (\u0440\u0430\u0437\u0431\u043e\u0440\u043a\u0430 \u0438 \u0434\u0435\u0444\u0435\u043a\u0442\u0430\u0446\u0438\u044f)", None))
        self.label_defects_title.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u0435\u0444\u0435\u043a\u0442\u044b", None))
        self.label_defect_node_1.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0437\u0435\u043b \u0434\u0435\u0444\u0435\u043a\u0442\u0430:", None))
        self.label_defect_category_1.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u044f \u0434\u0435\u0444\u0435\u043a\u0442\u0430:", None))
        self.label_defect_node_2.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0437\u0435\u043b \u0434\u0435\u0444\u0435\u043a\u0442\u0430:", None))
        self.label_defect_category_2.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u044f \u0434\u0435\u0444\u0435\u043a\u0442\u0430:", None))
        self.label_defect_node_3.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0437\u0435\u043b \u0434\u0435\u0444\u0435\u043a\u0442\u0430:", None))
        self.label_defect_category_3.setText(QCoreApplication.translate("DetailWindow", u"\u041a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u044f \u0434\u0435\u0444\u0435\u043a\u0442\u0430:", None))
        self.groupBox_conclusion.setTitle(QCoreApplication.translate("DetailWindow", u"\u0417\u0430\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u0435", None))
        self.label_test_result.setText(QCoreApplication.translate("DetailWindow", u"\u0420\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f:", None))
        self.comboBoxTestResult.setItemText(0, QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))
        self.comboBoxTestResult.setItemText(1, QCoreApplication.translate("DetailWindow", u"\u041d\u0435 \u043f\u0440\u043e\u0439\u0434\u0435\u043d\u043e", None))

        self.groupBox_photos_result.setTitle(QCoreApplication.translate("DetailWindow", u"\u0424\u043e\u0442\u043e \u0440\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442\u043e\u0432 \u0438\u0441\u043f\u044b\u0442\u0430\u043d\u0438\u044f", None))
        self.labelResultPreview.setText(QCoreApplication.translate("DetailWindow", u"\u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0444\u043e\u0442\u043e", None))
        self.btnAddResultPhoto.setText(QCoreApplication.translate("DetailWindow", u"\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c \u0444\u043e\u0442\u043e", None))
        self.btnDeleteResultPhoto.setText(QCoreApplication.translate("DetailWindow", u"\u0423\u0434\u0430\u043b\u0438\u0442\u044c \u0444\u043e\u0442\u043e", None))
        self.btnGenerateReport_word.setText(QCoreApplication.translate("DetailWindow", u"\u0421\u0433\u0435\u043d\u0435\u0440\u0438\u0440\u043e\u0432\u0430\u0442\u044c \u043e\u0442\u0447\u0451\u0442 \u0432 Word", None))
        self.btnGenerateReport.setText(QCoreApplication.translate("DetailWindow", u"\u0421\u0433\u0435\u043d\u0435\u0440\u0438\u0440\u043e\u0432\u0430\u0442\u044c \u043e\u0442\u0447\u0451\u0442 \u0432 PDF", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_result), QCoreApplication.translate("DetailWindow", u"\u0420\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442", None))
        self.btnCancel.setText(QCoreApplication.translate("DetailWindow", u"\u041e\u0442\u043c\u0435\u043d\u0430", None))
        self.btnOK.setText(QCoreApplication.translate("DetailWindow", u"\u041f\u0440\u0438\u043d\u044f\u0442\u044c", None))
    # retranslateUi

