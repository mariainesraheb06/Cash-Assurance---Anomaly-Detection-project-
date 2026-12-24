import sys
from pathlib import Path

import pandas as pd
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QThread, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableView,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# Reuse detection logic from src/ without rewriting it
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from detection import detect, load

TABLE_COLUMNS = [
    "produit",
    "police",
    "prime_nette",
    "duree_jours",
    "risk_score",
    "reasons",
    "status",
]

COLUMN_LABELS = {
    "produit": "Product",
    "police": "Policy #",
    "prime_nette": "Net Premium",
    "duree_jours": "Duration (d)",
    "risk_score": "Risk Score",
    "reasons": "Reasons",
    "status": "Status",
}

EXPORT_COLUMNS = [
    "produit",
    "police",
    "prime_nette",
    "duree_jours",
    "risk_score",
    "reasons",
    "compare",
    "status",
    "comment",
]

# Generate a crisp vector chevron arrow icon for dropdowns
ARROW_SVG = Path(__file__).resolve().parent / "chevron_down.svg"
if not ARROW_SVG.exists():
    ARROW_SVG.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" '
        'fill="none" stroke="#475569" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="6 9 12 15 18 9"/></svg>',
        encoding="utf-8",
    )
ARROW_PATH = ARROW_SVG.as_posix()

STYLESHEET = """
QMainWindow, QWidget#root {
    background-color: #F4F6F9;
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #1E293B;
}

/* Header */
QFrame#header {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
}
QLabel#appTitle {
    font-size: 18px;
    font-weight: 700;
    color: #0F172A;
}
QLabel#appSubtitle {
    font-size: 12px;
    color: #64748B;
}

/* Cards */
QFrame#card, QFrame#reviewCard, QFrame#tableCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}
QLabel#kpiTitle {
    font-size: 11px;
    font-weight: 600;
    color: #64748B;
    text-transform: uppercase;
}
QLabel#kpiValue {
    font-size: 22px;
    font-weight: 700;
    color: #0F172A;
}
QLabel#kpiValueRed {
    font-size: 22px;
    font-weight: 700;
    color: #DC2626;
}
QLabel#kpiValueAmber {
    font-size: 22px;
    font-weight: 700;
    color: #D97706;
}
QLabel#kpiValueGreen {
    font-size: 22px;
    font-weight: 700;
    color: #16A34A;
}

/* Buttons */
QPushButton {
    font-size: 13px;
    font-weight: 600;
    border-radius: 8px;
    padding: 8px 16px;
    border: 1px solid #CBD5E1;
    background-color: #FFFFFF;
    color: #1E293B;
}
QPushButton:hover {
    background-color: #F8FAFC;
    border-color: #94A3B8;
}
QPushButton:disabled {
    background-color: #F1F5F9;
    color: #94A3B8;
    border-color: #E2E8F0;
}
QPushButton#primaryBtn {
    background-color: #0F172A;
    color: #FFFFFF;
    border: none;
}
QPushButton#primaryBtn:hover {
    background-color: #1E293B;
}
QPushButton#primaryBtn:disabled {
    background-color: #CBD5E1;
    color: #FFFFFF;
}
QPushButton#accentBtn {
    background-color: #DC2626;
    color: #FFFFFF;
    border: none;
}
QPushButton#accentBtn:hover {
    background-color: #B91C1C;
}
QPushButton#accentBtn:disabled {
    background-color: #FCA5A5;
    color: #FFFFFF;
}

/* Inputs */
QLineEdit, QComboBox, QTextEdit {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 7px 10px;
    font-size: 13px;
    color: #0F172A;
}
QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
    border: 1px solid #0F172A;
    background-color: #FFFFFF;
}
QComboBox {
    padding-right: 28px;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border-left: 1px solid #E2E8F0;
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
}
QComboBox::down-arrow {
    image: url(__ARROW_PATH__);
    width: 12px;
    height: 12px;
}
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    selection-background-color: #DBEAFE;
    selection-color: #0F172A;
    outline: 0px;
}

/* Table */
QTableView {
    background-color: #FFFFFF;
    color: #1E293B;
    border: none;
    gridline-color: #F1F5F9;
    font-size: 13px;
    selection-background-color: #DBEAFE;
    selection-color: #0F172A;
    alternate-background-color: #F8FAFC;
}
QHeaderView::section {
    background-color: #F8FAFC;
    color: #475569;
    font-size: 12px;
    font-weight: 700;
    padding: 10px 8px;
    border: none;
    border-bottom: 1px solid #E2E8F0;
}
QTableView::item {
    color: #1E293B;
    padding: 6px 8px;
    border-bottom: 1px solid #F1F5F9;
}
QTableView::item:selected {
    background-color: #DBEAFE;
    color: #0F172A;
}

/* Review Panel */
QLabel#panelHeading {
    font-size: 15px;
    font-weight: 700;
    color: #0F172A;
}
QLabel#fieldLabel {
    font-size: 11px;
    font-weight: 700;
    color: #64748B;
}
QLabel#detailBox {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 12px;
    color: #334155;
}
""".replace("__ARROW_PATH__", ARROW_PATH)


class LoadWorker(QThread):
    """Runs file loading and anomaly detection off the main UI thread."""

    finished = Signal(int, object)  # (total_rows, flagged_df)
    failed = Signal(str)

    def __init__(self, path: str):
        super().__init__()
        self.path = path

    def run(self):
        try:
            data, _counts = detect(load(self.path))
            total_count = len(data)
            flagged = data[data["risk_score"] > 0].copy()
            flagged = flagged.sort_values(by="risk_score", ascending=False).reset_index(drop=True)

            if "status" not in flagged.columns:
                flagged["status"] = ""
            if "comment" not in flagged.columns:
                flagged["comment"] = ""

            for col in EXPORT_COLUMNS:
                if col not in flagged.columns:
                    flagged[col] = ""

            self.finished.emit(total_count, flagged)
        except Exception as exc:
            self.failed.emit(str(exc))


class PolicyTableModel(QAbstractTableModel):
    """Lightweight model for QTableView — only renders visible rows."""

    def __init__(self, df: pd.DataFrame, indices: list):
        super().__init__()
        self._df = df
        self._indices = indices
        self._bold_font = QFont()
        self._bold_font.setBold(True)

    def update_data(self, df: pd.DataFrame, indices: list):
        self.beginResetModel()
        self._df = df
        self._indices = indices
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return len(self._indices)

    def columnCount(self, parent=QModelIndex()):
        return len(TABLE_COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return COLUMN_LABELS[TABLE_COLUMNS[section]]
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or self._df.empty:
            return None

        df_idx = self._indices[index.row()]
        col_name = TABLE_COLUMNS[index.column()]
        val = self._df.at[df_idx, col_name] if col_name in self._df.columns else ""
        text = "" if pd.isna(val) else str(val)

        if role == Qt.DisplayRole:
            return text

        if role == Qt.TextAlignmentRole:
            if col_name in ("risk_score", "status"):
                return int(Qt.AlignCenter)
            if col_name in ("prime_nette", "duree_jours"):
                return int(Qt.AlignRight | Qt.AlignVCenter)
            return int(Qt.AlignLeft | Qt.AlignVCenter)

        if role == Qt.ForegroundRole:
            if col_name == "risk_score":
                try:
                    score = float(val)
                    if score >= 3:
                        return QColor("#B91C1C")
                    if score >= 2:
                        return QColor("#D97706")
                    return QColor("#475569")
                except (TypeError, ValueError):
                    return QColor("#1E293B")
            if col_name == "status":
                if text == "to investigate":
                    return QColor("#B45309")
                if text == "normal":
                    return QColor("#15803D")
            return QColor("#1E293B")

        if role == Qt.FontRole:
            if col_name == "risk_score":
                return self._bold_font
            if col_name == "status" and text in ("to investigate", "normal"):
                return self._bold_font

        return None


class AnomalyReviewApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CASH Assurance — Anomaly Review Studio")
        self.resize(1360, 780)

        self.all_count = 0
        self.flagged_df = pd.DataFrame()
        self.filtered_indices = []
        self.selected_df_idx = None
        self.worker = None

        self._build_ui()

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ── Header ──────────────────────────────────────────────
        header = QFrame()
        header.setObjectName("header")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(24, 14, 24, 14)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("CASH Assurance — Anomaly Review")
        title.setObjectName("appTitle")
        subtitle = QLabel("Flagged policy triage & human review workspace")
        subtitle.setObjectName("appSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        h_layout.addLayout(title_col)

        h_layout.addStretch()

        self.btn_import = QPushButton("  Import Excel  ")
        self.btn_import.setObjectName("primaryBtn")
        self.btn_import.setCursor(Qt.PointingHandCursor)
        self.btn_import.clicked.connect(self.import_file)

        self.btn_export = QPushButton("  Export Reviewed  ")
        self.btn_export.setCursor(Qt.PointingHandCursor)
        self.btn_export.setEnabled(False)
        self.btn_export.clicked.connect(self.export_file)

        h_layout.addWidget(self.btn_import)
        h_layout.addWidget(self.btn_export)
        root_layout.addWidget(header)

        # ── Body Container ──────────────────────────────────────
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(24, 18, 24, 20)
        body_layout.setSpacing(16)
        root_layout.addWidget(body, stretch=1)

        # ── KPI Cards Row ───────────────────────────────────────
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(14)

        self.kpi_total = self._make_kpi_card("Total Policies", "—", "kpiValue")
        self.kpi_flagged = self._make_kpi_card("Flagged", "—", "kpiValueRed")
        self.kpi_investigate = self._make_kpi_card("To Investigate", "—", "kpiValueAmber")
        self.kpi_normal = self._make_kpi_card("Normal", "—", "kpiValueGreen")
        self.kpi_unreviewed = self._make_kpi_card("Unreviewed", "—", "kpiValue")

        for card, _ in (
            self.kpi_total,
            self.kpi_flagged,
            self.kpi_investigate,
            self.kpi_normal,
            self.kpi_unreviewed,
        ):
            kpi_row.addWidget(card, stretch=1)

        body_layout.addLayout(kpi_row)

        # ── Main Splitter (Table + Review Panel) ────────────────
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(14)

        # Left: Table Card
        table_card = QFrame()
        table_card.setObjectName("tableCard")
        tc_layout = QVBoxLayout(table_card)
        tc_layout.setContentsMargins(16, 14, 16, 14)
        tc_layout.setSpacing(10)

        filter_bar = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Search by product, policy number, or reason...")
        self.txt_search.textChanged.connect(self.apply_filters)

        self.combo_filter = QComboBox()
        self.combo_filter.addItems(["All statuses", "flagged", "Unreviewed", "to investigate", "normal"])
        self.combo_filter.setFixedWidth(165)
        self.combo_filter.currentTextChanged.connect(self.apply_filters)

        filter_bar.addWidget(self.txt_search, stretch=1)
        filter_bar.addWidget(self.combo_filter)
        tc_layout.addLayout(filter_bar)

        self.table_model = PolicyTableModel(self.flagged_df, self.filtered_indices)
        self.table = QTableView()
        self.table.setModel(self.table_model)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setSelectionMode(QTableView.SingleSelection)
        self.table.setEditTriggers(QTableView.NoEditTriggers)
        self.table.verticalHeader().setDefaultSectionSize(38)

        header_view = self.table.horizontalHeader()
        header_view.setSectionResizeMode(QHeaderView.Interactive)
        header_view.setSectionResizeMode(TABLE_COLUMNS.index("reasons"), QHeaderView.Stretch)
        self.table.setColumnWidth(TABLE_COLUMNS.index("produit"), 140)
        self.table.setColumnWidth(TABLE_COLUMNS.index("police"), 120)
        self.table.setColumnWidth(TABLE_COLUMNS.index("prime_nette"), 110)
        self.table.setColumnWidth(TABLE_COLUMNS.index("duree_jours"), 95)
        self.table.setColumnWidth(TABLE_COLUMNS.index("risk_score"), 85)
        self.table.setColumnWidth(TABLE_COLUMNS.index("status"), 115)

        self.table.selectionModel().selectionChanged.connect(self.on_row_selected)
        tc_layout.addWidget(self.table, stretch=1)

        splitter.addWidget(table_card)

        # Right: Review Card
        review_card = QFrame()
        review_card.setObjectName("reviewCard")
        review_card.setMinimumWidth(340)
        review_card.setMaximumWidth(440)
        rc_layout = QVBoxLayout(review_card)
        rc_layout.setContentsMargins(18, 18, 18, 18)
        rc_layout.setSpacing(10)

        panel_title = QLabel("Policy Review")
        panel_title.setObjectName("panelHeading")
        rc_layout.addWidget(panel_title)

        self.lbl_sel_policy = QLabel("Select a row from the table to inspect and review it.")
        self.lbl_sel_policy.setWordWrap(True)
        self.lbl_sel_policy.setObjectName("detailBox")
        rc_layout.addWidget(self.lbl_sel_policy)

        lbl_r = QLabel("FLAG REASONS")
        lbl_r.setObjectName("fieldLabel")
        rc_layout.addWidget(lbl_r)
        self.lbl_reasons = QLabel("—")
        self.lbl_reasons.setWordWrap(True)
        self.lbl_reasons.setObjectName("detailBox")
        rc_layout.addWidget(self.lbl_reasons)

        lbl_c = QLabel("COMPARISON / CONTEXT")
        lbl_c.setObjectName("fieldLabel")
        rc_layout.addWidget(lbl_c)
        self.lbl_compare = QLabel("—")
        self.lbl_compare.setWordWrap(True)
        self.lbl_compare.setObjectName("detailBox")
        rc_layout.addWidget(self.lbl_compare)

        lbl_s = QLabel("REVIEW DECISION")
        lbl_s.setObjectName("fieldLabel")
        rc_layout.addWidget(lbl_s)
        self.combo_status = QComboBox()
        self.combo_status.addItems(["", "to investigate", "normal"])
        self.combo_status.setEnabled(False)
        rc_layout.addWidget(self.combo_status)

        lbl_cm = QLabel("ANALYST COMMENT")
        lbl_cm.setObjectName("fieldLabel")
        rc_layout.addWidget(lbl_cm)
        self.txt_comment = QTextEdit()
        self.txt_comment.setPlaceholderText("Write notes about why this policy is normal or needs investigation...")
        self.txt_comment.setMinimumHeight(90)
        self.txt_comment.setEnabled(False)
        rc_layout.addWidget(self.txt_comment, stretch=1)

        self.btn_save = QPushButton("Save Review")
        self.btn_save.setObjectName("accentBtn")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self.save_review)
        rc_layout.addWidget(self.btn_save)

        splitter.addWidget(review_card)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)

        body_layout.addWidget(splitter, stretch=1)

    def _make_kpi_card(self, title: str, value: str, val_object_name: str):
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(2)

        lbl_t = QLabel(title)
        lbl_t.setObjectName("kpiTitle")
        lbl_v = QLabel(value)
        lbl_v.setObjectName(val_object_name)

        layout.addWidget(lbl_t)
        layout.addWidget(lbl_v)
        return card, lbl_v

    def update_kpis(self):
        self.kpi_total[1].setText(f"{self.all_count:,}" if self.all_count else "—")
        total_flagged = len(self.flagged_df)
        self.kpi_flagged[1].setText(f"{total_flagged:,}" if total_flagged else "0")

        if total_flagged == 0:
            self.kpi_investigate[1].setText("0")
            self.kpi_normal[1].setText("0")
            self.kpi_unreviewed[1].setText("0")
            return

        statuses = self.flagged_df["status"].fillna("").astype(str)
        inv = (statuses == "to investigate").sum()
        norm = (statuses == "normal").sum()
        unrev = (statuses == "").sum()

        self.kpi_investigate[1].setText(f"{inv:,}")
        self.kpi_normal[1].setText(f"{norm:,}")
        self.kpi_unreviewed[1].setText(f"{unrev:,}")

    def import_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Cleaned Dataset",
            "",
            "Excel Files (*.xlsx *.xls)",
        )
        if not path:
            return

        self.btn_import.setEnabled(False)
        self.btn_import.setText("  Loading...  ")
        self.btn_export.setEnabled(False)

        self.worker = LoadWorker(path)
        self.worker.finished.connect(self._on_load_finished)
        self.worker.failed.connect(self._on_load_failed)
        self.worker.start()

    def _on_load_finished(self, total_count: int, flagged: pd.DataFrame):
        self.btn_import.setEnabled(True)
        self.btn_import.setText("  Import Excel  ")

        self.all_count = total_count
        self.flagged_df = flagged
        self.selected_df_idx = None
        self.btn_export.setEnabled(len(flagged) > 0)
        self.update_kpis()
        self.apply_filters()

    def _on_load_failed(self, err_msg: str):
        self.btn_import.setEnabled(True)
        self.btn_import.setText("  Import Excel  ")
        QMessageBox.critical(self, "Error Loading File", f"Could not process file:\n{err_msg}")

    def apply_filters(self):
        if self.flagged_df.empty:
            self.filtered_indices = []
            self.table_model.update_data(self.flagged_df, self.filtered_indices)
            return

        query = self.txt_search.text().strip().lower()
        status_filter = self.combo_filter.currentText()

        df = self.flagged_df
        mask = pd.Series(True, index=df.index)

        if status_filter == "Unreviewed":
            mask &= df["status"].fillna("").astype(str) == ""
        elif status_filter == "flagged":
            mask &= df["risk_score"].fillna(0) > 0
        elif status_filter in ("to investigate", "normal"):
            mask &= df["status"].fillna("").astype(str) == status_filter

        if query:
            text_match = (
                df["produit"].fillna("").astype(str).str.lower().str.contains(query, regex=False)
                | df["police"].fillna("").astype(str).str.lower().str.contains(query, regex=False)
                | df["reasons"].fillna("").astype(str).str.lower().str.contains(query, regex=False)
            )
            mask &= text_match

        self.filtered_indices = df[mask].index.tolist()
        self.table_model.update_data(self.flagged_df, self.filtered_indices)

    def on_row_selected(self, *_args):
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            self.selected_df_idx = None
            self.combo_status.setEnabled(False)
            self.txt_comment.setEnabled(False)
            self.btn_save.setEnabled(False)
            return

        visual_row = selected[0].row()
        df_idx = self.filtered_indices[visual_row]
        self.selected_df_idx = df_idx
        row = self.flagged_df.loc[df_idx]

        self.lbl_sel_policy.setText(
            f"<b>Policy:</b> {row['police']}<br>"
            f"<b>Product:</b> {row['produit']}<br>"
            f"<b>Net Premium:</b> {row['prime_nette']} &nbsp;|&nbsp; "
            f"<b>Duration:</b> {row['duree_jours']} days &nbsp;|&nbsp; "
            f"<b>Risk:</b> {row['risk_score']}"
        )
        self.lbl_reasons.setText("" if pd.isna(row["reasons"]) else str(row["reasons"]))
        self.lbl_compare.setText("" if pd.isna(row["compare"]) else str(row["compare"]))

        self.combo_status.setCurrentText(str(row["status"] or ""))
        self.txt_comment.setPlainText(str(row["comment"] or ""))

        self.combo_status.setEnabled(True)
        self.txt_comment.setEnabled(True)
        self.btn_save.setEnabled(True)

    def save_review(self):
        if self.selected_df_idx is None:
            return

        status = self.combo_status.currentText()
        comment = self.txt_comment.toPlainText().strip()

        self.flagged_df.at[self.selected_df_idx, "status"] = status
        self.flagged_df.at[self.selected_df_idx, "comment"] = comment

        self.update_kpis()
        self.apply_filters()

    def export_file(self):
        if self.flagged_df.empty:
            return

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Reviewed Policies",
            "flagged_policies_reviewed.xlsx",
            "Excel Files (*.xlsx)",
        )
        if not save_path:
            return

        try:
            self.flagged_df[EXPORT_COLUMNS].to_excel(save_path, index=False)
            QMessageBox.information(self, "Export Complete", f"Saved to:\n{save_path}")
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", f"Could not save file:\n{exc}")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    window = AnomalyReviewApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()