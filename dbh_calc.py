import sys
from functools import partial

from PyQt5.QtWidgets import *
from PyQt5.QtGui     import *
from PyQt5.QtCore    import *

HELP_TEXT = """
***********************************************************************
About DBH_CALC
***********************************************************************
DBH_CALC is a calculator with concurrent decimal, hexadecimal and binary
displays. This allows calculations using different bases to be done quicker.
Click on the target base display to activate the relevant mode.
Once the intended operation is chosen the operand can be entered using
a different mode.
***********************************************************************
Keyboard shortcut:
D          -> Activate Decimal base
B          -> Activate Binary base
H          -> Activate Hexadecimal base
.          -> Activate Decimal base fraction
0 - 9      -> Enter number for decimal and hexadecimal base
a - f      -> Enter number for hexadecimal base
Backspace  -> Undo previous number entry
Delete     -> Clears all
Enter      -> Calculate result
F          -> Show next functions
q          -> Quit DBH_CALC
***********************************************************************
Settings:
DBH_CALC works in both Signed and Unsigned mode. By default it is Unsigned.
To change toggle functions until Setting appears and tap on it.
Choose the desired mode as well as precision.
"""

WHITE_BGND       = 'background-color: white;'
GREY_BGND        = 'background-color: grey;'
RIGHT_ALIGNED    = 'text-align: right; padding: 3px;'
LEFT_ALIGNED     = 'text-align: left; padding: 3px;'
THICK_BORDER     = 'border: 3px solid black;'
FONT_SIZE        = 16
NUM_FUNC_OPTION  = 7
DEC_FRACT_RESOL  = 6
DEC_FRACT_ROUND  = 5 / 10**(DEC_FRACT_RESOL+1)
HEX_FRACT_RESOL  = 32
BIN_FRACT_RESOL  = 8
FUNC_DICT = {}
FUNC_DICT[0] = ['<- Func ->',       '', '(',      ')',       'MOD',   '+-']
FUNC_DICT[1] = ['<- Register ->',   '', 'R1w',    'R1r',     'R2w',   'R2r']
FUNC_DICT[2] = ['<- Logic 1 ->',    '', 'AND',    'OR',      'XOR',   'NOT']
FUNC_DICT[3] = ['<- Logic 2 ->',    '', '<<',     '>>',      '>>(n)', '<<(n)']
FUNC_DICT[4] = ['<- Unit Cvt 1 ->', '', 'F-C',    'C-F',     'lb-kg', 'kg-lb']
FUNC_DICT[5] = ['<- Unit Cvt 2 ->', '', 'in-cm',  'cm-in',   'yd-m',  'm-yd']
FUNC_DICT[6] = ['<- Others ->',     '', 'Help',   'Settings','',      '']
DIGIT_TEXT   = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']
BTN_OP_TEXT  = ['/', '*', '-', '+', 'AC', 'BS', '.', '=']


def cvt_2scomp(value, mode, precision):
    """ convert negative value into 2's complement """
    if mode == 'h':
        minus_val = int('f'*precision, 16) + int(value, 16) + 1
        minus_str = hex(minus_val)
    elif mode == 'b':
        padded_len = (((precision-1)//8) + 1) * 8
        minus_val = int('1'*padded_len, 2) + int(value, 2) + 1
        minus_str = bin(minus_val)
    return minus_str


def pretty_print(val, unit, separator, strip, pad):
    """ pretty print value """
    new_val = val.upper()
    is_minus = str(val).find('-') == 0
    if is_minus:
        new_val = new_val[1:]
    if strip:
        new_val = new_val[2:].upper()
    if len(new_val) % unit != 0:
        new_val = pad*(unit - len(new_val)%unit) + new_val
    pp_val = new_val
    if len(new_val)//unit > 0:
        pp_val = ''
        for loop in range (len(new_val)//unit):
            pp_val = pp_val + new_val[loop*unit:loop*unit+unit] + separator
        pp_val = pp_val[:-1]
    if is_minus:
        pp_val = '-' + pp_val
    return pp_val


def pp_fraction(val=0, mode='d', resol=DEC_FRACT_RESOL):
    """ pretty print fraction value """
    try:
        dec_fract = str(val).split('.')[1][0:DEC_FRACT_RESOL]
        #if len(dec_fract) > 6:
        #    dec_fract = dec_fract[0:6]
    except:
        dec_fract = ''
    try:
        hex_fract = hex(int(float(val) * 2**HEX_FRACT_RESOL))[2:]
        if len(hex_fract) > 4:
            hex_fract = hex_fract[0:4]
    except:
        hex_fract = ''
    bin_fract = ''
    if hex_fract != '':
        bin_fract = bin(int(hex_fract[0:2], 16))[2:10].zfill(8)
    str_fract = '.' + dec_fract
    if mode == 'h':
        str_fract = '.' + hex_fract.upper()
    elif mode == 'b':
        str_fract = '.' + bin_fract
    return str_fract


def create_button(text='', colour='', align=''):
    """ create a push button with background color if specified
    """
    if colour == None:
        bgndCol = 'background-color: white'
    else:
        bgndCol = 'background-color:' + colour
    if align == None:
        textAlign = 'text-align: center'
    else:
        textAlign = 'text-align:' + align
    btnCss = bgndCol + ';' + textAlign
    newButton = QPushButton(text)
    newButton.setStyleSheet(btnCss)
    newButton.setMinimumSize(40, 40)
    newButton.setFont(QFont('Arial', FONT_SIZE))
    return (newButton)

class HelpWindow(QWidget):
    """
    Display help window as a free-floating window.
    """
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()
        self.label = QLabel(HELP_TEXT)
        self.label.setStyleSheet("font-family: 'Courier'; font-size: 10pt; font-weight: bold;")
        layout.addWidget(self.label)
        self.setLayout(layout)
        self.setWindowTitle("DBH Help")
        self.setGeometry(200, 200, 200, 100) # Optional: set position and size


class SettingWindow(QWidget):
    """
    Display setting window as a free-floating window.
    """

    setting_done = pyqtSignal(str)
    setting_closed = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()
        self.label_mode = QLabel("Mode:")
        self.calc_mode_index = 0
        self.calc_precision = 8
        self.calc_mode_box = QComboBox()
        self.calc_mode_box.addItems(["Unsigned", "Signed"])
        self.calc_mode_box.currentIndexChanged.connect(self.mode_changed)
        self.label_precision = QLabel("Precision:")
        self.calc_precision_box = QComboBox()
        self.calc_precision_box.addItems(["8-bit", "16-bit", "24-bit", "32-bit", "64-bit", "Custom"])
        self.calc_precision_box.currentIndexChanged.connect(self.precision_changed)
        self.calc_precision_box.setEnabled(False)
        self.custom_precision = QLineEdit()
        self.custom_precision.setPlaceholderText("40")
        self.custom_precision.setEnabled(False)
        layout.addWidget(self.label_mode)
        layout.addWidget(self.calc_mode_box)
        layout.addWidget(self.label_precision)
        layout.addWidget(self.calc_precision_box)
        layout.addWidget(self.custom_precision)
        self.setLayout(layout)
        self.setWindowTitle("Settings")
        self.setGeometry(200, 200, 200, 100) # Optional: set position and size


    def closeEvent(self, event):
        self.setting_closed.emit(1)



    def mode_changed(self, index):
        self.calc_mode_index = index
        self.calc_precision_box.setEnabled(False)
        if index == 1:
            self.calc_precision_box.setEnabled(True)
        self.pass_setting_value()

    def precision_changed(self, index):
        if index == 4:
            self.calc_precision = 64
        elif index == 5:
            self.custom_precision.setEnabled(True)
            self.calc_precision = self.custom_precision.text()
        else:
            self.calc_precision = 8*(index+1)
        self.pass_setting_value()


    def pass_setting_value(self):
        settings = str(self.calc_mode_index) + ';' + str(self.calc_precision)
        self.setting_done.emit(settings)


class CalcWindowApp(QWidget):
    def __init__(self):
        super().__init__()
        self.cur_value = ''
        self.disp      = 'd'        # active display d, b, h, dh
        self.operands  = []         # operand value array
        self.operations = []         # operator while in the bracket
        self.bracket   = False      # currently in bracket  TODO
        self.operator  = ''         # +, - etc
        self.function  = 0          # other common functions
        self.reg       = ['', '']   # register value (2 initially)
        self.dec_disp      = None
        self.dec_frac_disp = None
        self.hex_disp      = None
        self.hex_frac_disp = None
        self.bin_disp      = None
        self.bin_frac_disp = None
        self.func_button   = []
        self.digit_button = []
        self.op_button = []
        self.key_layout    = QGridLayout()
        self.help_window = None
        self.setting_window = None
        self.calc_mode_index = 0 
        self.signed_precision = 8


    def set_setting(self, setting_value):
        value_array = setting_value.split(';')
        self.calc_mode_index = int(value_array[0])
        self.signed_precision = int(value_array[1])


    def show_help_window(self):
        if self.help_window is None:
            self.help_window = HelpWindow()
            self.help_window.show()
        else:
            # Optional: bring the existing window to the front if it's already open
            self.help_window.activateWindow()
            self.help_window.raise_()


    def show_setting_window(self):
        if self.setting_window is None:
            self.setting_window = SettingWindow()
            self.setting_window.show()
        else:
            # Optional: bring the existing window to the front if it's already open
            self.setting_window.activateWindow()
        self.setting_window.raise_()
        self.setting_window.setting_done.connect(self.set_setting) 
        self.setting_window.setting_closed.connect(self.init_setting) 


    def init_setting(self):
        self.setting_window = None

    def createDisplay(self):
        """ create calculator display
        """
        # now create result "buttons" for decimal, hexadecimal, binary number display
        self.dec_disp      = create_button('DEC', 'white', 'right')
        self.dec_frac_disp = create_button('', 'white', 'left')
        self.hex_disp      = create_button('HEX', 'grey', 'right')
        self.hex_frac_disp = create_button('', 'grey', 'left')
        self.bin_disp      = create_button('BIN', 'grey', 'right')
        self.bin_frac_disp = create_button('', 'grey', 'left')
        self.bin_frac_disp.setFont(QFont('Arial', 12))

        self.hex_frac_disp.setEnabled(False)
        self.bin_frac_disp.setEnabled(False)
        self.dec_disp.clicked.connect(partial(self.decDisplayClicked))
        self.hex_disp.clicked.connect(partial(self.hexDisplayClicked))
        self.bin_disp.clicked.connect(partial(self.binDisplayClicked))
        self.dec_frac_disp.clicked.connect(partial(self.decFracDisplayClicked))
        self.hex_frac_disp.clicked.connect(partial(self.hexFracDisplayClicked))
        self.bin_frac_disp.clicked.connect(partial(self.binFracDisplayClicked))
        # extend display to the full width
        self.key_layout.addWidget(self.dec_disp, 0, 0, 1, 5)
        self.key_layout.addWidget(self.hex_disp, 1, 0, 1, 5)
        self.key_layout.addWidget(self.bin_disp, 2, 0, 1, 5)
        self.key_layout.addWidget(self.dec_frac_disp, 0, 5)
        self.key_layout.addWidget(self.hex_frac_disp, 1, 5)
        self.key_layout.addWidget(self.bin_frac_disp, 2, 5)

        # now create function button keys
        
        for loop in range(len(FUNC_DICT[0])):
            fnButton = create_button(FUNC_DICT[0][loop], 'yellow')
            self.func_button.append(fnButton)
            if loop == 0:
                self.key_layout.addWidget(fnButton, 3, 0, 1, 2)
                fnButton.clicked.connect(partial(self.funcDisp))
            elif loop > 1:
                self.key_layout.addWidget(fnButton, 3, loop)
                fnButton.clicked.connect(partial(self.funcCalc, loop))

        # now create digit keys

        for loop in range(len(DIGIT_TEXT)):
            button = create_button(DIGIT_TEXT[loop])
            self.digit_button.append(button)
            self.key_layout.addWidget(button, (loop//4)+4, loop%4)
            button.clicked.connect(partial(self.numClicked, DIGIT_TEXT[loop]))
        for loop in range (10, 16):
            self.digit_button[loop].setEnabled(False)

        # now create operation keys

        for loop in range(len(BTN_OP_TEXT)):
            if loop < 4:
                button = create_button(BTN_OP_TEXT[loop], 'green')
            else:
                button = create_button(BTN_OP_TEXT[loop], 'orange')
            self.op_button.append(button)
            self.key_layout.addWidget(button, loop%4+4, (loop//4)+4)
            button.clicked.connect(partial(self.opClicked, loop))

        self.setLayout(self.key_layout)
        #self.show()


    def setOpCss(self, index):
        """ change style sheet of the operation +, -, / and * """
        for loop in range(4):
            btn_css = 'background-color: green'
            self.op_button[loop].setStyleSheet(btn_css)
        if index > -1:
            btn_css = 'background-color: green; ' + THICK_BORDER
            self.op_button[index].setStyleSheet(btn_css)


    def updateDisplay(self):
        """ update three base displays """
        is_minus = str(self.cur_value).find('-') == 0
        try:
            dec_frac = float(self.cur_value) - int(float(self.cur_value))
            dec_frac = f"{dec_frac:.8f}" 
        except:
            dec_frac = ''
        try:
            dec_str = int(float((self.cur_value)))
        except:
            dec_str = ''
        self.dec_disp.setText(pretty_print(str(dec_str), 3, ',', False, ' '))
        self.dec_frac_disp.setText(pp_fraction(dec_frac, 'd', DEC_FRACT_RESOL))
        if dec_str == '':
            self.hex_disp.setText('')
            self.hex_frac_disp.setText('')
            self.bin_disp.setText('')
            self.bin_frac_disp.setText('')
        else:
            hex_str = hex(dec_str)
            bin_str = bin(dec_str)
            if is_minus:
                if self.calc_mode_index == 1:
                    hex_str = cvt_2scomp(hex_str, 'h', self.signed_precision//4)
                    bin_str = cvt_2scomp(bin_str, 'b', self.signed_precision)
            self.hex_disp.setText(pretty_print(hex_str, 4, '_', True, '0'))
            self.hex_frac_disp.setText(pp_fraction(dec_frac, 'h', HEX_FRACT_RESOL))
            self.bin_disp.setText(pretty_print(bin_str, 8, '_', True, '0'))
            self.bin_frac_disp.setText(pp_fraction(dec_frac, 'b', BIN_FRACT_RESOL))


    def inactivateDisplay(self):
        """ make all displays inactive
        """
        inactive_css = GREY_BGND + RIGHT_ALIGNED
        self.dec_disp.setStyleSheet(inactive_css)
        self.hex_disp.setStyleSheet(inactive_css)
        self.bin_disp.setStyleSheet(inactive_css)
        inactive_css = GREY_BGND + LEFT_ALIGNED
        self.dec_frac_disp.setStyleSheet(inactive_css)
        self.hex_frac_disp.setStyleSheet(inactive_css)
        self.bin_frac_disp.setStyleSheet(inactive_css)


    def keyPressEvent(self, event):
        if isinstance(event, QKeyEvent):

            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.opClicked(BTN_OP_TEXT.index('='))
            elif event.key() == Qt.Key.Key_Backspace:
                self.opClicked(BTN_OP_TEXT.index('BS'))
            elif event.key() == Qt.Key.Key_Delete:
                self.opClicked(BTN_OP_TEXT.index('AC'))
            else:
                key_text = event.text()
                if key_text in ['q', 'Q']:
                    sys.exit(1)
                elif key_text == 'F':
                    self.funcDisp()
                elif key_text == 'D':
                    self.decDisplayClicked()
                elif key_text == '.':
                    self.decFracDisplayClicked()
                elif key_text == 'H':
                    self.hexDisplayClicked()
                elif key_text == 'B':
                    self.binDisplayClicked()
                elif key_text in BTN_OP_TEXT:
                    self.opClicked(BTN_OP_TEXT.index(key_text))
                elif self.disp in ['d', 'df']:
                    if key_text in DIGIT_TEXT[0:10]:
                        self.numClicked(key_text)
                elif self.disp == 'h':
                    if key_text.upper() in DIGIT_TEXT:
                        self.numClicked(key_text)


    def enableDigit(self, en_range):
        """ selectively enable digit """
        for loop in range (16):
            if loop < en_range:
                self.digit_button[loop].setEnabled(True)
            else:
                self.digit_button[loop].setEnabled(False)


    def decDisplayClicked(self):
        """ decimal display is clicked """
        self.inactivateDisplay()
        self.dec_disp.setStyleSheet(WHITE_BGND + ';' + RIGHT_ALIGNED + ';' + THICK_BORDER)
        self.dec_frac_disp.setStyleSheet(WHITE_BGND + ';' + LEFT_ALIGNED)
        self.enableDigit(10)
        self.disp = 'd'


    def decFracDisplayClicked(self):
        """ decimal fraction display is clicked """
        self.disp = 'df'
        self.inactivateDisplay()
        self.dec_disp.setStyleSheet(WHITE_BGND + ';' + RIGHT_ALIGNED)
        self.dec_frac_disp.setStyleSheet(WHITE_BGND + ';' + LEFT_ALIGNED + ';' + THICK_BORDER)
        self.enableDigit(10)


    def hexDisplayClicked(self):
        """ hex display is clicked """
        self.inactivateDisplay()
        self.hex_disp.setStyleSheet(WHITE_BGND + ';' + RIGHT_ALIGNED + ';' + THICK_BORDER)
        self.hex_frac_disp.setStyleSheet(WHITE_BGND + ';' + LEFT_ALIGNED)
        self.enableDigit(16)
        self.disp = 'h'


    def hexFracDisplayClicked(self):
        """ hex fraction display is clicked """
        self.inactivateDisplay()
        self.hex_disp.setStyleSheet(WHITE_BGND + RIGHT_ALIGNED)
        self.hex_frac_disp.setStyleSheet(WHITE_BGND + LEFT_ALIGNED + THICK_BORDER)
        self.enableDigit(16)
        self.disp = 'hf'


    def binDisplayClicked(self):
        """ binary display is clicked """
        self.inactivateDisplay()
        self.bin_disp.setStyleSheet(WHITE_BGND + RIGHT_ALIGNED + THICK_BORDER)
        self.bin_frac_disp.setStyleSheet(WHITE_BGND + LEFT_ALIGNED)
        self.enableDigit(2)
        self.disp = 'b'


    def binFracDisplayClicked(self):
        """ binary fraction display is clicked """
        self.inactivateDisplay()
        self.bin_disp.setStyleSheet(WHITE_BGND + RIGHT_ALIGNED)
        self.bin_frac_disp.setStyleSheet(WHITE_BGND + LEFT_ALIGNED + THICK_BORDER)
        self.enableDigit(2)
        self.disp = 'bf'


    def back2activeDisplay(self):
        """ activate the last active display """
        self.inactivateDisplay()
        if self.disp[0] == 'd':
            self.decDisplayClicked()
        elif self.disp[0] == 'h':
            self.hexDisplayClicked()
        elif self.disp[0] == 'b':
            self.binDisplayClicked()


    def numClicked(self, value):
        """ number key (0-F) is clicked """
        try:
            dec_value = str(self.cur_value).split('.')[0]
        except:
            dec_value = ''
        try:
            frac_value = str(self.cur_value).split('.')[1]
        except:
            frac_value = ''
        if self.disp == 'd':
            new_value = str(self.cur_value).split('.')[0] + value
        elif self.disp == 'df':
            frac_value = frac_value.rstrip()
            if len(frac_value) < 6:
                if frac_value == '0':
                    frac_value = ''
                frac_value += value
            try:
                new_value = str(self.cur_value).split('.')[0]
            except:
                new_value = '0'
        elif self.disp == 'b':
            try:
                newb_value = bin(int(dec_value))[2:] + value
            except:
                newb_value = value
            new_value = str(int(newb_value, 2))
        elif self.disp == 'h':
            try:
                newh_value = hex(int(dec_value))[2:] + value
            except:
                newh_value = value
            new_value = str(int(newh_value, 16))

        cur_val   = new_value + '.' +  frac_value
        self.cur_value = cur_val
        self.updateDisplay()


    def calcResult(self):
        """ calculate intermediate or final result """
        if self.operands:
            operand = float(self.operands.pop())
        cur_val = float(self.cur_value)
        if self.operator == '/':
            result = operand / cur_val
        elif self.operator == '*':
            result = operand * cur_val
        elif self.operator == '-':
            result = operand - cur_val
        elif self.operator == '+':
            result = operand + cur_val
        # todo needs to separate integer and fraction for the following operators
        elif self.operator == 'AND':
            result = int(operand) & int(cur_val)
        elif self.operator == 'OR':
            result = int(operand) | int(cur_val)
        elif self.operator == 'XOR':
            result = int(operand) ^ int(cur_val)
        elif self.operator == '>>(n)':
            result = int(operand) >> int(cur_val)
        elif self.operator == '<<(n)':
            result = int(operand) << int(cur_val)
        elif self.operator == '%':
            result = int(operand) % int(cur_val)
        self.operands.append(result)
        self.cur_value = result
        self.updateDisplay()


    def opClicked(self, value):
        """ op key is clicked ['/', '*', '-', '+', 'AC', 'BS', '.', '=']
        """
        if value < 4:
            if self.operands ==  []:
                self.operands.append(float(self.cur_value))
                self.operations.append(value)
            elif self.bracket:
                self.operands.append(float(self.cur_value))
            elif self.cur_value != '':
                self.calcResult()
            self.cur_value = ''
            self.operator = BTN_OP_TEXT[value]
            self.back2activeDisplay()
            self.setOpCss(value)
        elif value == 4:                                          # AC
            self.setOpCss(-1)
            self.cur_value = ''
            self.operands =  []
            self.updateDisplay()
            self.back2activeDisplay()
        elif value == 5:                                          # BS
            try:
                frac_value = str(self.cur_value).split('.')[1]
            except:
                frac_value = ''
            if len(frac_value) > 6:
                frac_value = frac_value[0:6]
            try:
                dec_value = str(self.cur_value).split('.')[0]
            except:
                dec_value = ''
            if self.disp == 'd':
                new_frac_value = frac_value
                if len(dec_value) > 1:
                    new_value = dec_value[:-1]
                    if new_value == '-':
                        new_value = ''
                else:
                    new_value = ''
            elif self.disp == 'df':
                new_value = dec_value
                frac_value = frac_value.rstrip()
                new_frac_value = frac_value
                if len(frac_value) > 1:
                    new_frac_value = frac_value[:-1]
                else:
                    new_frac_value = ''
            elif self.disp == 'h':
                new_frac_value = frac_value
                cur_value = hex(int(dec_value))[2:]
                if len(cur_value) > 1:
                    new_value = str(int(cur_value[:-1], 16))
                else:
                    new_value = ''
            elif self.disp == 'b':
                new_frac_value = frac_value
                cur_value = bin(int(dec_value))[2:]
                if len(cur_value) > 1:
                    new_value = str(int(cur_value[:-1], 2))
                else:
                    new_value = ''
            self.cur_value = new_value + '.' + new_frac_value
            self.updateDisplay()
        elif value == 6:                                          # . (decimal)
            self.decFracDisplayClicked()
        elif value == 7:                                          # =
            self.calcResult()
            self.operands.pop()
            self.setOpCss(-1)
            self.back2activeDisplay()
            self.bracket = False


    def funcDisp(self):
        """ change funciton button display name """
        fn_index = (self.function + 1) % NUM_FUNC_OPTION
        for loop in range(len(FUNC_DICT[0])):
            self.func_button[loop].setText(FUNC_DICT[fn_index][loop])
        self.function = fn_index


    def funcCalc(self, index):
        """ calculate function call """
        self.setOpCss(-1)
        fn_index = self.function
        dec_value = str(self.cur_value).split('.')[0]
        if fn_index == 0:
            if   index == 2:      # (
                self.bracket = True
            elif index == 3:      # )
                self.bracket = False
                self.opClicked(7)
                if self.operations:
                    self.operator = BTN_OP_TEXT[self.operations.pop()]
            elif index == 4:      # MOD
                self.operands.append(dec_value)
                self.operator = '%'
                self.cur_value = ''
            elif index == 5:      # +-
                self.cur_value = -self.cur_value
            self.updateDisplay()
        elif fn_index == 1:
            if index == 2:    #R1w
                self.reg[0] = self.cur_value
            elif index == 3:  #R1r
                self.cur_value = self.reg[0]
            elif index == 4:  #R2w
                self.reg[1] = self.cur_value
            elif index == 5:  #R2r
                self.cur_value = self.reg[1]
            self.updateDisplay()
        elif fn_index == 2:
            if self.operands == []:
                self.operands.append(self.cur_value)
            else:
                self.calcResult()
            self.cur_value = ''
            self.operator = FUNC_DICT[fn_index][index]
            self.updateDisplay()
        elif fn_index == 3:
            if index == 2:
                self.cur_value = int(dec_value) * 2
                self.updateDisplay()
            elif index == 3:
                self.cur_value = int(dec_value) // 2
                self.updateDisplay()
            else:
                if self.operands == []:
                    self.operands.append(dec_value)
                elif self.cur_value != '':
                    self.calcResult()
                self.cur_value = ''
                self.operator = FUNC_DICT[fn_index][index]
        elif fn_index == 4:   # unit conversion #1
            if index == 2:    # F-C
                self.cur_value = (float(self.cur_value) - 32) * 5/9
            elif index == 3:  # C-F
                self.cur_value = (float(self.cur_value) * 1.8) + 32
            elif index == 4:  # lb-kg
                self.cur_value = (float(self.cur_value) * 0.4536)
            elif index == 5:  # kg-lb
                self.cur_value = (float(self.cur_value) / 0.4536)
            self.updateDisplay()
        elif fn_index == 5:   # unit conversion #2
            if index == 2:    # in-cm
                self.cur_value = (float(self.cur_value) * 2.54)
            elif index == 3:  # cm-in
                self.cur_value = (float(self.cur_value) / 2.54)
            elif index == 4:  # yd-m
                self.cur_value = (float(self.cur_value) * 0.9144)
            elif index == 5:  # m-yd
                self.cur_value = (float(self.cur_value) / 0.9144)
            self.updateDisplay()
        elif fn_index == 6:   # Settings
            if index == 2:    # Help 
                # display help window
                self.show_help_window()
            elif index == 3:    # Help 
                # display setting window
                self.show_setting_window()


def main():
    app = QApplication(sys.argv)
    window = CalcWindowApp()
    window.setWindowTitle("DBH_CALC")
    window.createDisplay()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()