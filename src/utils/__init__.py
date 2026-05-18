from PyQt6.QtWidgets import QDoubleSpinBox, QLineEdit
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFocusEvent, QIntValidator

def format_cop(value):
    """Formatea un valor numérico a peso colombiano (COP).
    Ejemplo: 1500 -> $1.500
    """
    try:
        if value is None: return "$0"
        return "${:,.0f}".format(float(value)).replace(",", ".")
    except ValueError:
        return "$0"

class FormattedCurrencyInput(QLineEdit):
    valueChanged = pyqtSignal(float)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        # Internal value to store the unformatted float/int
        self._value = 0.0
        
        self.textEdited.connect(self._on_text_edited)
        
        # Initial format format
        self.setText("$ 0")

    def _on_text_edited(self, text):
        # 1. Clean the text to extract just the numbers
        clean_text = ''.join(c for c in text if c.isdigit())
        
        # 2. Convert to float
        if not clean_text:
            self._value = 0.0
            self.setText("")
        else:
            self._value = float(clean_text)
            
            # 3. Format back to currency string
            formatted = f"{self._value:,.0f}".replace(',', '.')
            
            # 4. Set text without triggering textEdited again
            self.blockSignals(True)
            self.setText(formatted) # Don't add $ here so they don't have to keep deleting it
            self.blockSignals(False)
        
        self.valueChanged.emit(self._value)
        
    def focusInEvent(self, event):
        # Remove $ when editing starts if you want, or just leave it since we strip all non-digits
        super().focusInEvent(event)
        
    def focusOutEvent(self, event):
        # Add $ prefix when they leave the field
        if self._value == 0:
            self.setText("$ 0")
        else:
            formatted = f"{self._value:,.0f}".replace(',', '.')
            self.setText(f"$ {formatted}")
        super().focusOutEvent(event)

    def setPrefix(self, prefix):
        pass # Compatibility method to avoid breaking existing code using setPrefix
        
    def setButtonSymbols(self, symbols):
        pass # Compatibility method
        
    def setDecimals(self, decimals):
        pass # Compatibility method

    def setRange(self, min_val, max_val):
        pass # Could implement actual range checking if needed

    def value(self):
        return self._value
        
    def setValue(self, val):
        self._value = float(val)
        formatted = f"{self._value:,.0f}".replace(',', '.')
        self.setText(f"$ {formatted}")
