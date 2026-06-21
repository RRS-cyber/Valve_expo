from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                               QTableWidget, QTableWidgetItem, QHeaderView, 
                               QMessageBox, QComboBox, QDateEdit, QPushButton,
                               QFrame)
from PySide6.QtCore import Qt, QDate
from PySide6.QtSql import QSqlQuery
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class AnalyticsWindow(QDialog):
    def __init__(self, parent=None, db=None):
        super().__init__(parent)
        self.db = db

        if not self.db or not hasattr(self.db, 'db'):
            QMessageBox.critical(self, "Ошибка", "Нет подключения к базе данных")
            self.reject()
            return

        self.setWindowTitle("📊 Аналитика испытаний")
        self.resize(1350, 780)
        self.setMinimumSize(1250, 720)
        self.showMaximized()

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(16)

        self.setup_filters(main_layout)
        self.setup_metrics(main_layout)
        self.setup_charts(main_layout)
        self.setup_tables(main_layout)

        self.load_data()

    def setup_filters(self, parent_layout):
        frame = QFrame()
        frame.setStyleSheet("QFrame { background-color: white; border: 1px solid #e5e7eb; border-radius: 8px; }")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Период:"))

        self.comboPeriod = QComboBox()
        self.comboPeriod.addItems(["Все время", "Этот год", "Этот квартал", "Этот месяц", "Произвольный"])
        self.comboPeriod.currentIndexChanged.connect(self.on_period_changed)
        layout.addWidget(self.comboPeriod)

        self.date_layout = QHBoxLayout()
        self.date_layout.setSpacing(6)

        self.date_layout.addWidget(QLabel("с"))
        self.dateFrom = QDateEdit()
        self.dateFrom.setCalendarPopup(True)
        self.dateFrom.setDate(QDate.currentDate().addYears(-1))
        self.date_layout.addWidget(self.dateFrom)

        self.date_layout.addWidget(QLabel("по"))
        self.dateTo = QDateEdit()
        self.dateTo.setCalendarPopup(True)
        self.dateTo.setDate(QDate.currentDate())
        self.date_layout.addWidget(self.dateTo)

        layout.addLayout(self.date_layout)
        layout.addStretch()

        self.btnApply = QPushButton("Применить")
        self.btnApply.clicked.connect(self.load_data)
        layout.addWidget(self.btnApply)

        parent_layout.addWidget(frame)

    def on_period_changed(self, idx):
        is_custom = (idx == 4)
        for i in range(self.date_layout.count()):
            widget = self.date_layout.itemAt(i).widget()
            if widget:
                widget.setVisible(is_custom)
        self.load_data()

    def setup_metrics(self, parent_layout):
        layout = QHBoxLayout()
        layout.setSpacing(12)

        self.cards = {}
        metrics = [
            ("total", "Всего испытаний", "📊"),
            ("success", "Успешно пройдено", "✅"),
            ("in_work", "В работе", "🔄"),
            ("failed", "Не пройдено", "❌"),
            ("success_rate", "Процент успеха", "📈")
        ]

        for key, title, emoji in metrics:
            card = QLabel()
            card.setStyleSheet("""
                QLabel {
                    background-color: white;
                    border: 1px solid #e5e7eb;
                    border-radius: 10px;
                    padding: 16px 12px;
                    font-size: 13pt;
                }
            """)
            card.setMinimumHeight(100)
            card.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.cards[key] = card
            layout.addWidget(card)

        parent_layout.addLayout(layout)

    def setup_charts(self, parent_layout):
        layout = QHBoxLayout()
        layout.setSpacing(15)

        pie_frame = QFrame()
        pie_layout = QVBoxLayout(pie_frame)
        self.pie_figure = Figure(figsize=(5.8, 5.2))
        self.pie_canvas = FigureCanvas(self.pie_figure)
        pie_layout.addWidget(self.pie_canvas)
        layout.addWidget(pie_frame, 4)

        bar_frame = QFrame()
        bar_layout = QVBoxLayout(bar_frame)
        self.bar_figure = Figure(figsize=(9, 5.2))
        self.bar_canvas = FigureCanvas(self.bar_figure)
        bar_layout.addWidget(self.bar_canvas)
        layout.addWidget(bar_frame, 6)

        parent_layout.addLayout(layout)

    def setup_tables(self, parent_layout):
        layout = QHBoxLayout()
        layout.setSpacing(12)

        self.table_types = QTableWidget()
        self.table_types.setColumnCount(4)
        self.table_types.setHorizontalHeaderLabels(["Тип испытания", "Всего", "Успешно", "% успеха"])
        self.table_types.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.table_resource = QTableWidget()
        self.table_resource.setColumnCount(4)
        self.table_resource.setHorizontalHeaderLabels(["Группа", "Всего", "Успешно", "%"])
        self.table_resource.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        layout.addWidget(self.table_types)
        layout.addWidget(self.table_resource)
        parent_layout.addLayout(layout)

    def get_where_clause(self):
        idx = self.comboPeriod.currentIndex()
        if idx == 0:  # Все время
            return "", []
        elif idx == 1:  # Этот год
            year = str(QDate.currentDate().year())
            return "WHERE substr(date_start, 1, 4) = ?", [year]
        elif idx == 2:  # Квартал
            today = QDate.currentDate()
            q = (today.month() - 1) // 3
            start = f"{today.year()}-{q*3+1:02d}-01"
            end = f"{today.year()}-{(q+1)*3:02d}-31"
            return "WHERE date_start BETWEEN ? AND ?", [start, end]
        elif idx == 3:  # Месяц
            today = QDate.currentDate()
            start = f"{today.year()}-{today.month():02d}-01"
            end = f"{today.year()}-{today.month():02d}-31"
            return "WHERE date_start BETWEEN ? AND ?", [start, end]
        else:  # Произвольный период
            dfrom = self.dateFrom.date().toString("yyyy-MM-dd")
            dto = self.dateTo.date().toString("yyyy-MM-dd")
            return "WHERE date_start BETWEEN ? AND ?", [dfrom, dto]

    def safe_query(self, sql: str, params=None):
        if params is None:
            params = []

        if not self.db or not hasattr(self.db, 'db'):
            return None

        q = QSqlQuery(self.db.db)
        q.prepare(sql)

        for i, p in enumerate(params):
            q.bindValue(i, p)

        if not q.exec():
            print(f"SQL Error: {q.lastError().text()}")
            return None

        return q

    def load_data(self):
        if not self.db or not hasattr(self.db, 'db'):
            return

        self.update_metrics()
        self.update_pie_chart()
        self.update_stacked_bar()
        self.update_types_table()
        self.update_resource_table()

    def update_metrics(self):
        where, params = self.get_where_clause()

        q = self.safe_query(f"SELECT COUNT(*) FROM tests {where}", params)
        total = q.value(0) if q and q.next() else 0

        q = self.safe_query(f"SELECT COUNT(*) FROM tests {where} AND status = 'Пройдено'", params)
        success = q.value(0) if q and q.next() else 0

        q = self.safe_query(f"SELECT COUNT(*) FROM tests {where} AND status = 'В работе'", params)
        in_work = q.value(0) if q and q.next() else 0

        q = self.safe_query(f"SELECT COUNT(*) FROM tests {where} AND status = 'Запланировано'", params)
        planned = q.value(0) if q and q.next() else 0

        failed = total - success - in_work - planned
        rate = round((success / total * 100), 1) if total > 0 else 0

        self.cards["total"].setText(f"<b>{total}</b><br>Всего испытаний")
        self.cards["success"].setText(f"<b>{success}</b><br>Успешно пройдено")
        self.cards["in_work"].setText(f"<b>{in_work}</b><br>В работе")
        self.cards["failed"].setText(f"<b>{failed}</b><br>Не пройдено")
        self.cards["success_rate"].setText(f"<b>{rate}%</b><br>Процент успеха")

    def update_pie_chart(self):
        ax = self.pie_figure.add_subplot(111)
        ax.clear()

        where, params = self.get_where_clause()
        statuses = ["Пройдено", "В работе", "Не пройдено", "Запланировано"]
        counts = []
        colors = ['#22c55e', '#eab308', '#ef4444', '#64748b']

        for status in statuses:
            q = self.safe_query(f"SELECT COUNT(*) FROM tests {where} AND status = ?", params + [status])
            count = q.value(0) if q and q.next() else 0
            counts.append(count)

        if sum(counts) == 0:
            counts = [1, 1, 1, 1]

        ax.pie(counts, labels=statuses, colors=colors, autopct='%1.1f%%', startangle=90)
        ax.set_title('Распределение по статусам')
        self.pie_canvas.draw()

    def update_stacked_bar(self):
        ax = self.bar_figure.add_subplot(111)
        ax.clear()
        months = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн']
        passed = [18, 24, 19, 28, 32, 35]
        failed = [4, 6, 5, 7, 8, 6]

        ax.bar(months, passed, label='Пройдено', color='#22c55e')
        ax.bar(months, failed, bottom=passed, label='Не пройдено', color='#ef4444')
        
        ax.set_title('Испытания по месяцам')
        ax.set_ylabel('Количество')
        ax.legend()
        self.bar_canvas.draw()

    def update_types_table(self):
        self.table_types.setRowCount(0)
        where, params = self.get_where_clause()
        q = self.safe_query(f"""
            SELECT test_type, COUNT(*) as total, 
                   SUM(CASE WHEN status = 'Пройдено' THEN 1 ELSE 0 END) as success
            FROM tests {where}
            GROUP BY test_type 
            ORDER BY total DESC LIMIT 8
        """, params)

        row = 0
        while q and q.next():
            self.table_types.insertRow(row)
            total = q.value(1) or 0
            success = q.value(2) or 0
            perc = round(success / total * 100, 1) if total > 0 else 0

            self.table_types.setItem(row, 0, QTableWidgetItem(str(q.value(0) or "—")))
            self.table_types.setItem(row, 1, QTableWidgetItem(str(total)))
            self.table_types.setItem(row, 2, QTableWidgetItem(str(success)))
            self.table_types.setItem(row, 3, QTableWidgetItem(f"{perc}%"))
            row += 1

    def update_resource_table(self):
        self.table_resource.setRowCount(0)
        where, params = self.get_where_clause()
        q = self.safe_query(f"""
            SELECT resource, heat, COUNT(*) as total,
                   SUM(CASE WHEN status = 'Пройдено' THEN 1 ELSE 0 END) as success
            FROM tests {where}
            GROUP BY resource, heat
            ORDER BY total DESC
        """, params)

        row = 0
        while q and q.next():
            self.table_resource.insertRow(row)
            res = "Ресурсные" if str(q.value(0)) == "Да" else "Обычные"
            heat = " + Нагрев" if str(q.value(1)) == "Да" else ""
            total = q.value(2) or 0
            success = q.value(3) or 0
            perc = round(success / total * 100, 1) if total > 0 else 0

            self.table_resource.setItem(row, 0, QTableWidgetItem(res + heat))
            self.table_resource.setItem(row, 1, QTableWidgetItem(str(total)))
            self.table_resource.setItem(row, 2, QTableWidgetItem(str(success)))
            self.table_resource.setItem(row, 3, QTableWidgetItem(f"{perc}%"))
            row += 1