"""Every assumption about the real parts, in one place.

Each entry carries a status:
    DOAN   = "ĐOÁN"   : taken from a datasheet, a drawing or a guess, NOT measured
    DA_DO  = "ĐÃ ĐO"  : measured on the part that will be soldered
Only change a status to DA_DO after measuring. The other scripts read this
file: make_footprints.py (dimensions), check_netlist.py and silk_labels.py
(pin orders), make_measure_sheet.py (the measurement sheet).

The pin orders are also drawn in the schematic. check_netlist.py fails when
the schematic and this file disagree, so after editing a pin order here the
schematic has to be edited to match (or the other way round).
"""

DOAN = "ĐOÁN"
DA_DO = "ĐÃ ĐO"

BOARD_STAGE = "V2 DRAFT"      # printed on the board and on the measurement sheet

# --- dimensions (mm) ---------------------------------------------------------
# name: (value, status, what to measure)
DIMENSIONS = {
    "ESP_ROW_SPACING": (22.86, DOAN, "Khoảng cách hai hàng chân ESP32 (bản chính hãng)"),
    "ESP_ROW_SPACING_ALT": (25.40, DOAN, "Hàng chân phải thứ hai cho bản sao rộng; None = bỏ"),
    "ESP_BOARD_ABOVE_PIN1": (1.1, DOAN, "Phần board ESP32 vượt quá chân 1 (đầu ăng-ten)"),
    "ESP_BOARD_BELOW_PIN22": (9.46, DOAN, "Phần board ESP32 vượt quá chân 22 (đầu USB)"),
    "ESP_ANTENNA_OVERHANG": (5.9, DOAN, "Phần ăng-ten nhô ra khỏi board ESP32"),
    "BUCK_PAD_DX": (17.0, DOAN, "Mạch hạ áp: khoảng cách điểm hàn + và -"),
    "BUCK_PAD_DY": (40.0, DOAN, "Mạch hạ áp: khoảng cách cặp IN và cặp OUT"),
    "BUCK_PAD_DRILL": (1.5, DOAN, "Mạch hạ áp: đường kính lỗ điểm hàn"),
    # mechanical envelope of what plugs in; used by check_mechanical.py only
    "LCD_BOARD_DIAMETER": (38.0, DOAN, "Màn hình GC9A01: đường kính bo màn hình"),
    "LCD_CENTER_FROM_HEADER": (20.0, DOAN, "Màn hình: khoảng cách từ hàng chân tới tâm màn hình"),
    "LCD_SEAT_HEIGHT": (11.0, DOAN, "Màn hình: độ cao mặt dưới bo màn hình so với bo đế khi cắm"),
    "LCD_SIDE_OF_HEADER": ("left", DOAN, "Màn hình nằm bên trái (left) hay phải (right) khi nhìn từ trên, "
                                         "đi từ chân 1 tới chân 8"),
    "USB_PLUG_LENGTH": (35.0, DOAN, "Đầu cáp USB: chiều dài đầu cắm cộng đoạn cáp cứng, tính từ mép board ESP32"),
    "USB_PLUG_UNDERSIDE": (9.0, DOAN, "Đầu cáp USB: độ cao mặt dưới đầu cắm so với bo đế"),
    "TALL_PART_HEIGHT": (9.0, DOAN, "Linh kiện coi là cao (mọi thứ trừ điện trở, đi-ốt, điểm đo) cao ít nhất chừng này"),}


def dim(name):
    return DIMENSIONS[name][0]


# --- ESP32-S3-DevKitC-1 silkscreen names, pin 1 at the antenna end -------------
ESP_STATUS = DOAN
ESP_LEFT = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46",
            "9", "10", "11", "12", "13", "14", "5V", "GND"]              # pins 1..22
ESP_RIGHT = ["GND", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0",
             "45", "48", "47", "21", "20", "19", "GND", "GND"]           # pins 44 down to 23

# --- pin order of every plug-in part -----------------------------------------
# ref: (name on the board, status, [(pin label, net), ...] from pin 1)
MODULES = {
    "J2": ("STCC4", DOAN, [("3V3", "+3V3"), ("GND", "GND"), ("SCL", "I2C_SCL"), ("SDA", "I2C_SDA")]),
    "J3": ("SHT30", DOAN, [("3V3", "+3V3"), ("GND", "GND"), ("SCL", "I2C_SCL"), ("SDA", "I2C_SDA")]),
    "J4": ("APM2000", DOAN, [("5V", "+5V"), ("GND", "GND"), ("SET", "GND"),
                             ("SDA", "I2C_SDA"), ("SCL", "I2C_SCL")]),
    "J5": ("AGS10", DOAN, [("VCC", "VOC_VCC"), ("GND", "GND"), ("SDA", "I2C2_SDA"), ("SCL", "I2C2_SCL")]),
    "J6": ("LCD", DOAN, [("VCC", "+3V3"), ("GND", "GND"), ("SCL", "LCD_SCK"), ("SDA", "LCD_MOSI"),
                         ("DC", "LCD_DC"), ("CS", "LCD_CS"), ("RST", "LCD_RST"), ("BL", "LCD_BL")]),
    "J7": ("FAN", DOAN, [("GND", "GND"), ("12V", "+12V"), ("TAC", "FAN_TACH"), ("PWM", "FAN_PWM")]),
    "J8": ("RELAY", DOAN, [("5V", "+5V"), ("GND", "GND"), ("IN1", "RELAY1"), ("IN2", "RELAY2")]),
    "J9": ("BUZZER", DOAN, [("5V", "+5V"), ("GND", "GND"), ("SIG", "BUZZER")]),
    "J10": ("PIR", DOAN, [("3V3", "+3V3"), ("GND", "GND"), ("OUT", "PIR")]),
    "J11": ("UART", DOAN, [("3V3", "+3V3"), ("GND", "GND"), ("TX", "UART_TX"), ("RX", "UART_RX")]),
    "JP1": ("VOC", DOAN, [("5V", "+5V"), ("VCC", "VOC_VCC"), ("3V3", "+3V3")]),
    "U1": ("TPS54560", DOAN, [("IN+", "+12V"), ("IN-", "GND"), ("OUT+", "+5V"), ("OUT-", "GND")]),
    "Q1": ("2N2222/S8050 TO-92", DOAN, [("E", "GND"), ("B", "FAN_PWM_B"), ("C", "FAN_PWM")]),
}


def pin_text(ref):
    """'1:3V3 2:GND ...' for the silkscreen."""
    return " ".join(f"{n}:{label}" for n, (label, _) in enumerate(MODULES[ref][2], 1))


def all_statuses():
    return [s for _, s, _ in DIMENSIONS.values()] + [ESP_STATUS] + [m[1] for m in MODULES.values()]
