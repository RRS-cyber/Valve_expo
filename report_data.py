# Данный файл собирает все данные из окна DetailWindow и возвращает объект с ними для генерации PDF-отчёта (используется в generate_pdf).

import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTableWidgetItem

class DataCollector:
    @staticmethod
    def collect_from_window(window):
        from detail_window import DetailWindow  # Переносим импорт внутрь метода
        basic_params = {
            "dn": window.lineEditDN.text() if window.lineEditDN else "",
            "pn": window.lineEditPN.text() if window.lineEditPN else "",
            "test_type": window.comboBoxTestType.currentText() if hasattr(window, 'comboBoxTestType') else "",
            "resource": "Да" if window.checkBoxResource.isChecked() else "Нет",
            "cycles": window.lineEditResource.text() if window.lineEditResource else "—",
            "heat": "Да" if window.checkBoxHeat.isChecked() else "Нет",
            "temp": str(window.spinBoxTemp.value()) + " °C" if window.checkBoxHeat.isChecked() else "—",
            "test_name": window.lineEditTestName.text() if window.lineEditTestName else "",
            "date_start": window.dateEditStart.date().toString("dd-MM-yyyy") if window.dateEditStart else "",
            "date_end": window.dateEditEnd.date().toString("dd-MM-yyyy") if window.dateEditEnd else "",
            "num": window.label_num_exp.text().replace("Испытание № ", "") if hasattr(window, 'label_num_exp') else getattr(window, 'formatted_num', ''),  # Для номера протокола
            "status": window.comboBoxStatus.currentText() if hasattr(window, 'comboBoxStatus') else "",
        }
        tech_task = {
            "goal": window.textEditGoal.toPlainText() if window.textEditGoal else "",
            "object_items": [
                [
                    (window.tableWidgetSpec.item(r, c) or QTableWidgetItem("")).text()
                    for c in range(min(3, window.tableWidgetSpec.columnCount()))
                ]
                for r in range(window.tableWidgetSpec.rowCount())
            ] if window.tableWidgetSpec else [],
            "construction_text": window.textEditConstruction.toPlainText() if window.textEditConstruction else "",
            "construction_photos": [
                window.listWidgetPhotos.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(window.listWidgetPhotos.count())
            ] if window.listWidgetPhotos else [],
            "tasks": window.textEditTasks.toPlainText() if window.textEditTasks else ""
        }
        control_data = {
            "Входной контроль": [
                [
                    (window.tableWidget.item(r, c) or QTableWidgetItem("")).text()
                    for c in range(window.tableWidget.columnCount())
                ]
                for r in range(window.tableWidget.rowCount())
            ] if window.tableWidget else [],
            "Промежуточный контроль": [
                [
                    (window.tableWidget_2.item(r, c) or QTableWidgetItem("")).text()
                    for c in range(window.tableWidget_2.columnCount())
                ]
                for r in range(window.tableWidget_2.rowCount())
            ] if window.tableWidget_2 else [],
            "Выходной контроль": [
                [
                    (window.tableWidget_3.item(r, c) or QTableWidgetItem("")).text()
                    for c in range(window.tableWidget_3.columnCount())
                ]
                for r in range(window.tableWidget_3.rowCount())
            ] if window.tableWidget_3 else []
        }
        cycles_data = {
            "left_pipe": (window.tableWidget_4.item(1, 0) or QTableWidgetItem("")).text() if window.tableWidget_4 else "0",
            "left_with_body": (window.tableWidget_4.item(1, 1) or QTableWidgetItem("")).text() if window.tableWidget_4 else "0",
            "right_pipe": (window.tableWidget_4.item(1, 2) or QTableWidgetItem("")).text() if window.tableWidget_4 else "0",
            "right_with_body": (window.tableWidget_4.item(1, 3) or QTableWidgetItem("")).text() if window.tableWidget_4 else "0"
        } if window.tableWidget_4 else {}
        analysis_data = {
            "analysis_text": window.textEditAnalysis.toPlainText() if window.textEditAnalysis else "",
            "analysis_photos": [
                window.listWidgetPhotos_2.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(window.listWidgetPhotos_2.count())
            ] if window.listWidgetPhotos_2 else []
        }
        conclusion = window.textEditConclusion.toPlainText() if window.textEditConclusion else ""
        result = ""  # comboBoxResult удалён

        report_data_class = type('ReportData', (), {
            'basic_params': basic_params,
            'tech_task': tech_task,
            'control_data': control_data,
            'cycles_data': cycles_data,
            'analysis_data': analysis_data,
            'conclusion': conclusion,
            'result': result,
            'get_report_data': lambda self: {
                'basic_params': self.basic_params,
                'tech_task': self.tech_task,
                'control_data': self.control_data,
                'cycles_data': self.cycles_data,
                'analysis_data': self.analysis_data,
                'conclusion': self.conclusion,
                'result': self.result
            }
        })
        return report_data_class()