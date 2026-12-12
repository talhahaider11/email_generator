from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class MetricCard(QFrame):
    def __init__(self, title: str, value: str = "0", subtitle: str = "") -> None:
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        label = QLabel(title)
        label.setObjectName("Subtitle")
        self.value_label = QLabel(value)
        self.value_label.setObjectName("Metric")
        layout.addWidget(label)
        layout.addWidget(self.value_label)
        if subtitle:
            detail = QLabel(subtitle)
            detail.setObjectName("Subtitle")
            layout.addWidget(detail)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)
