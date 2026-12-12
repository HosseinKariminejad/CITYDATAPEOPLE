import base64
import logging
import sys
import time
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QTimer, QThread, Signal, QByteArray, QBuffer, QIODevice, QSettings, qInstallMessageHandler, QtMsgType
from PySide6.QtGui import QPixmap, QIcon, QFont, QFontDatabase, QColor, QGuiApplication, QPainter, QPen, QLinearGradient
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QMessageBox, QDialog, QFormLayout, QTextEdit,
    QComboBox, QFileDialog, QInputDialog, QScrollArea, QGridLayout, QFrame,
    QToolButton, QSizePolicy, QStackedWidget, QSplitter, QDialogButtonBox, QBoxLayout,
    QGraphicsDropShadowEffect
)

from config import APP_NAME, LOG_DIR, AUTH_PATH, BACKUP_DIR
from security import setup_password, authenticate
from database import PeopleDatabase
from face_page import FaceRecognitionPage
from fx import EXTRA_CSS

logging.basicConfig(filename=LOG_DIR / "application.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")

GREEN = "#55e69a"
STYLESHEET = f"""
/* CITYDATAPEOPLE — premium dark workspace */
QMainWindow, QWidget#Root {{ background:#080d0a; color:#e8f5ed; }}
QWidget {{ color:#e8f5ed; }}
QFrame#Sidebar {{ background:#0b1410; border-right:1px solid #1d3829; }}
QLabel#Brand {{ color:{GREEN}; font-size:25pt; font-weight:950; letter-spacing:2px; padding:2px 3px; }}
QLabel#Eyebrow {{ color:#73a889; font-size:8pt; font-weight:800; letter-spacing:1.3px; }}
QLabel#PageTitle {{ color:#f4fff8; font-size:25pt; font-weight:900; padding-bottom:2px; }}
QLabel#Muted {{ color:#91aa9b; }}
QLabel {{ background:transparent; }}
QFrame#Panel, QFrame#Metric {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #14231a,stop:1 #0e1712); border:1px solid #294735; border-radius:17px; }}
QFrame#Metric {{ padding:5px; }}
QFrame#Metric:hover {{ border:1px solid #55e69a; background:#172a20; }}
QFrame#Panel {{ padding:5px; }}
QLabel#Muted {{ line-height:1.35; }}
QLineEdit {{ min-height:24px; padding:12px 15px; border-radius:13px; }}
QComboBox {{ min-height:24px; padding:11px 14px; border-radius:12px; }}
QPushButton#Nav {{ min-height:23px; }}
QLabel#PageTitle {{ letter-spacing:0.3px; }}
QFrame#PersonCard {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #17291f,stop:0.52 #101a14,stop:1 #0c1510); border:1px solid #294735; border-radius:19px; }}
QFrame#PersonCard:hover {{ border:1px solid #68f0a5; background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1c3527,stop:1 #102018); }}
QFrame#GalleryPanel {{ background:#14251b; border:1px solid #315941; border-radius:18px; }}
QFrame#GalleryThumb {{ background:#0b1710; border:1px solid #2b563a; border-radius:13px; }}
QFrame#GalleryThumb:hover {{ border:1px solid #55e69a; }}
QLabel#CardCode {{ color:#69e8a2; background:#10251a; border:1px solid #2d6542; border-radius:8px; padding:5px 9px; }}
QLabel#CardTag {{ color:#c3e9d0; background:#172a20; border:1px solid #315941; border-radius:8px; padding:4px 8px; }}
QLineEdit, QTextEdit, QComboBox {{ background:#0b130e; border:1px solid #294b36; border-radius:11px; padding:10px 12px; color:#eafff1; selection-background-color:#1d7547; min-height:20px; }}
QLineEdit:hover, QTextEdit:hover, QComboBox:hover {{ border-color:#477858; }}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{ border:1px solid {GREEN}; background:#0e1912; }}
QComboBox::drop-down {{ border:0; width:28px; }}
QComboBox QAbstractItemView {{ background:#101c14; color:#eafff1; border:1px solid #315941; selection-background-color:#1d7547; padding:5px; }}
QPushButton {{ background:#14251b; border:1px solid #2c5239; border-radius:11px; padding:10px 16px; color:#e0f5e8; font-weight:750; }}
QPushButton:hover {{ background:#1b3827; border-color:{GREEN}; color:#ffffff; }}
QPushButton:pressed {{ background:#102018; padding-top:11px; padding-bottom:9px; }}
QPushButton:disabled {{ color:#617568; background:#111914; border-color:#202e25; }}
QPushButton#Primary {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #39d982,stop:1 #208b53); color:#06140b; border:1px solid #65efa4; font-weight:900; }}
QPushButton#Primary:hover {{ background:#55e69a; border-color:#9affc2; color:#06140b; }}
QPushButton#Danger {{ background:#321817; color:#ffb6ad; border:1px solid #85443b; }}
QPushButton#Danger:hover {{ background:#51221d; border-color:#ff7868; }}
QPushButton#Nav {{ text-align:left; padding:13px 14px; background:transparent; border:1px solid transparent; border-radius:11px; color:#9cb7a6; }}
QPushButton#Nav:hover {{ background:#13251a; border:1px solid #244832; color:#d9f9e4; }}
QPushButton#Nav:checked {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1b3d29,stop:1 #14271b); border:1px solid #3b8054; color:{GREEN}; font-weight:900; }}
QToolButton#Photo {{ background:#0a120d; border:1px dashed #3c8b5a; border-radius:15px; color:#70c991; min-height:175px; }}
QToolButton#Photo:hover {{ background:#10251a; border:1px solid {GREEN}; }}
QScrollArea {{ border:0; background:transparent; }}
QScrollBar:vertical {{ background:#0b130e; width:9px; margin:3px; border-radius:4px; }}
QScrollBar::handle:vertical {{ background:#28563a; min-height:28px; border-radius:4px; }}
QScrollBar::handle:vertical:hover {{ background:#39a968; }}
QScrollBar:horizontal {{ background:#0b130e; height:9px; margin:3px; border-radius:4px; }}
QScrollBar::handle:horizontal {{ background:#28563a; min-width:28px; border-radius:4px; }}
QProgressBar {{ background:#0b130e; border:1px solid #2b5039; border-radius:7px; color:#dfffea; text-align:center; min-height:12px; }}
QProgressBar::chunk {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #208b53,stop:1 #55e69a); border-radius:6px; }}
QMessageBox, QDialog {{ background:#0d1711; }}
QDialogButtonBox QPushButton {{ min-width:88px; }}
"""
STYLESHEET += EXTRA_CSS

THEME_PALETTES = {
    "cyber": {
        "#55e69a": "#55e69a", "#48e992": "#48e992", "#39d982": "#39d982",
        "#208b53": "#208b53", "#1d7547": "#1d7547", "#101a14": "#101a14",
        "#0b1410": "#0b1410", "#14271b": "#14271b", "#1b3d29": "#1b3d29",
        "#203c2c": "#203c2c", "#244832": "#244832", "#2a6944": "#2a6944",
        "#28553a": "#28553a", "#28563a": "#28563a", "#2b5039": "#2b5039",
    },
    "emerald": {
        "#55e69a": "#72f0bd", "#48e992": "#65eeb3", "#39d982": "#42cfa0",
        "#208b53": "#16795f", "#1d7547": "#176b55", "#101a14": "#101b19",
        "#0b1410": "#0c1715", "#14271b": "#15302a", "#1b3d29": "#1b4439",
        "#203c2c": "#23483e", "#244832": "#285344", "#2a6944": "#28765c",
        "#28553a": "#28644f", "#28563a": "#28644f", "#2b5039": "#2b5b4b",
    },
    "graphite": {
        "#55e69a": "#b6c8bd", "#48e992": "#c4d2c9", "#39d982": "#9eafa5",
        "#208b53": "#52685c", "#1d7547": "#455b50", "#101a14": "#171d1a",
        "#0b1410": "#111714", "#14271b": "#252e29", "#1b3d29": "#303b34",
        "#203c2c": "#3b4940", "#244832": "#46564b", "#2a6944": "#617568",
        "#28553a": "#4c5d52", "#28563a": "#4c5d52", "#2b5039": "#4b5c51",
    },
}

def load_project_fonts():
    fonts_dir = Path(__file__).resolve().parent / "fonts"
    if not fonts_dir.exists():
        return
    for font_file in fonts_dir.iterdir():
        if font_file.suffix.lower() in (".ttf", ".otf"):
            try:
                font_id = QFontDatabase.addApplicationFont(str(font_file))
                if font_id < 0:
                    logging.warning("Could not load font file: %s", font_file)
            except Exception:
                logging.exception("Font loading failed: %s", font_file)

def installed_font_families():
    try:
        return set(QFontDatabase().families())
    except Exception:
        return set()

TEXT = {
 "fa": {
  "dashboard":"داشبورد", "profiles":"پرونده‌ها", "vehicles":"جست‌وجوی خودرو", "national":"جست‌وجوی کد ملی", "phones":"جست‌وجوی شماره تلفن", "face":"شناسایی چهره", "settings":"تنظیمات", "backups":"پشتیبان‌گیری",
  "subtitle":"مدیریت محلی پرونده‌ها و اطلاعات ثبت‌شده", "new":"＋ پرونده جدید", "search":"جست‌وجو در پرونده‌ها با نام، کد یا پلاک ثبت‌شده...",
  "plate_hint":"شماره پلاک ثبت‌شده را وارد کنید...", "national_hint":"کد ملی ثبت‌شده را وارد کنید...", "phone_hint":"شماره تلفن ثبت‌شده را وارد کنید...", "national_note":"جست‌وجوی کد ملی در پرونده‌های ذخیره‌شده در همین برنامه", "phone_note":"جست‌وجوی شماره تلفن در پرونده‌های ذخیره‌شده در همین برنامه", "total":"کل پرونده‌ها", "shown":"نتایج نمایش‌داده‌شده", "secure":"ذخیره‌سازی محلی رمزنگاری‌شده",
  "recent":"آخرین پرونده‌ها", "no_records":"هنوز پرونده‌ای ثبت نشده است", "no_results":"نتیجه‌ای پیدا نشد.", "open":"ویرایش", "delete":"حذف",
  "code":"کد پرونده", "create":"ایجاد پرونده", "edit":"ویرایش پرونده", "first":"نام", "last":"نام خانوادگی", "year":"سال تولد (اختیاری)",
  "category":"دسته‌بندی", "notes":"توضیحات", "save":"ذخیره پرونده", "cancel":"انصراف", "choose":"انتخاب تصویر", "photo_empty":"برای افزودن تصویر کلیک کنید\n\n＋\n\nتصویر در پایگاه داده ذخیره می‌شود",
  "photo_change":"برای جایگزینی تصویر کلیک کنید", "no_image":"بدون تصویر", "required":"حداقل نام یا نام خانوادگی را وارد کنید.", "confirm_delete":"این پرونده حذف شود؟ این کار قابل بازگشت نیست.",
  "deleted":"پرونده حذف شد.", "saved":"پرونده ذخیره شد.", "backup":"ساخت پشتیبان رمزنگاری‌شده", "backup_done":"نسخه پشتیبان ساخته شد:",
  "font":"فونت رابط", "language":"زبان", "theme":"قالب ظاهری", "font_size":"اندازه فونت", "save_settings":"اعمال تنظیمات", "settings_saved":"تنظیمات اعمال شد.", "searching":"در حال جست‌وجو...",
  "activity_profiles":"جست‌وجوی هوشمند پرونده‌ها", "activity_profiles_sub":"در حال بررسی نام، شناسه و اطلاعات ثبت‌شده",
  "activity_vehicles":"جست‌وجوی پلاک خودرو", "activity_vehicles_sub":"در حال اسکن پلاک‌های ذخیره‌شده در پایگاه داده محلی",
  "activity_national":"جست‌وجوی کد ملی", "activity_national_sub":"در حال بررسی شناسه‌های ثبت‌شده در پرونده‌ها",
  "activity_phones":"جست‌وجوی شماره تلفن", "activity_phones_sub":"در حال بررسی شماره‌های تماس ثبت‌شده",
  "activity_scanning":"در حال جست‌وجو و پردازش...",
  "vehicle_title":"جست‌وجوی پلاک در داده‌های محلی", "vehicle_note":"این بخش فقط پلاک‌هایی را جست‌وجو می‌کند که در همین برنامه ثبت شده‌اند؛ اتصال به سامانه‌های بیرونی یا استعلام مالک واقعی انجام نمی‌شود.",
  "backup_note":"پشتیبان‌ها رمزنگاری می‌شوند. فایل پشتیبان را در محل امن نگهداری کنید.", "footer":"نسخه محلی • داده‌های رمزنگاری‌شده • بدون اتصال بیرونی",
  "password":"رمز عبور اصلی", "repeat":"تکرار رمز عبور", "setup":"ساخت رمز اصلی", "badpass":"رمز عبور نادرست است.", "password_rule":"رمز باید دقیقاً ۸ نویسه انگلیسی کوچک یا عدد باشد.", "mismatch":"رمزها یکسان نیستند.",
  "category_options":["عمومی","آموزشی","پروژه‌ای","سایر"], "category_values":["general","education","project","other"]
 },
 "en": {
  "dashboard":"Dashboard", "profiles":"Profiles", "vehicles":"Vehicle search", "national":"National ID search", "phones":"Phone search", "face":"Face ID", "settings":"Settings", "backups":"Backups",
  "subtitle":"Local profile and record management", "new":"＋ New profile", "search":"Search profiles by name, code or saved plate...",
  "plate_hint":"Enter a plate saved in this local database...", "national_hint":"Enter a saved national ID...", "phone_hint":"Enter a saved phone number...", "national_note":"Search national IDs saved in this app only.", "phone_note":"Search phone numbers saved in this app only.", "total":"Total profiles", "shown":"Visible results", "secure":"Encrypted local storage",
  "recent":"Recent profiles", "no_records":"No profiles yet", "no_results":"No results found.", "open":"Edit", "delete":"Delete",
  "code":"Profile code", "create":"Create profile", "edit":"Edit profile", "first":"First name", "last":"Last name", "year":"Birth year (optional)",
  "category":"Category", "notes":"Notes", "save":"Save profile", "cancel":"Cancel", "choose":"Choose image", "photo_empty":"Click to add an image\n\n＋\n\nImage is stored in the database",
  "photo_change":"Click to replace image", "no_image":"NO IMAGE", "required":"Enter at least a first or last name.", "confirm_delete":"Delete this record? This cannot be undone.",
  "deleted":"Record deleted.", "saved":"Profile saved.", "backup":"Create encrypted backup", "backup_done":"Encrypted backup created:",
  "font":"Interface font", "language":"Language", "theme":"Appearance", "font_size":"Font size", "save_settings":"Apply settings", "settings_saved":"Settings applied.", "searching":"Searching...",
  "activity_profiles":"Smart profile search", "activity_profiles_sub":"Checking names, identifiers and saved profile data",
  "activity_vehicles":"Vehicle plate search", "activity_vehicles_sub":"Scanning locally stored vehicle plate entries",
  "activity_national":"National ID search", "activity_national_sub":"Checking identifiers stored in local profiles",
  "activity_phones":"Phone number search", "activity_phones_sub":"Checking saved contact numbers",
  "activity_scanning":"Searching and processing...",
  "vehicle_title":"Search saved vehicle plates", "vehicle_note":"This searches only plate entries stored in this app. It does not connect to external registries or identify a real-world owner.",
  "backup_note":"Backups are encrypted. Keep backup files in a secure location.", "footer":"Local build • Encrypted data • No external connection",
  "password":"Master password", "repeat":"Repeat password", "setup":"Create master password", "badpass":"Incorrect password.", "password_rule":"Use exactly 8 lowercase English letters or digits.", "mismatch":"Passwords do not match.",
  "category_options":["General","Education","Project","Other"], "category_values":["general","education","project","other"]
 }
}

FIELD_LABELS = {
 "parent": ("نام پدر", "Guardian name"), "education": ("تحصیلات", "Education"),
 "employment": ("وضعیت اشتغال", "Employment status"), "workplace": ("محل کار", "Workplace"), "job": ("عنوان شغل", "Job title"),
 "plate": ("پلاک ثبت‌شده", "Saved plate"), "vehicles": ("اطلاعات خودرو", "Vehicle details"),
 "national_id": ("کد ملی", "National ID"),
 "contact_numbers": ("شماره تماس (با کاما جدا کنید)", "Contact numbers (comma-separated)")
}


def pixmap_from_data(data, target=QSize(180, 190)):
    if not data: return QPixmap()
    try:
        raw = base64.b64decode(data)
        pix = QPixmap()
        if pix.loadFromData(raw):
            return pix.scaled(target, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
    except Exception: logging.exception("Image decode failed")
    return QPixmap()


class SearchWorker(QThread):
    completed = Signal(str, object)
    failed = Signal(str)
    def __init__(self, db, query, offset=0):
        super().__init__(); self.db, self.query, self.offset = db, query, offset; self.started_at = time.monotonic()
    def run(self):
        try: self.completed.emit(self.query, self.db.search_records(self.query, limit=24, offset=self.offset))
        except Exception as exc: logging.exception("Search failed"); self.failed.emit(str(exc))


class FieldSearchWorker(QThread):
    """Runs a field-specific local search without blocking the animated UI."""
    def __init__(self, db, kind, query):
        super().__init__()
        self.db, self.kind, self.query = db, kind, query
        self.started_at = time.monotonic()
        self.result = []
        self.error = None

    @staticmethod
    def only_digits(value):
        translated = str(value or "").translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
        return "".join(ch for ch in translated if ch.isdigit())

    def run(self):
        try:
            rows = self.db.search_records(self.query, limit=500, offset=0)
            if self.kind == "vehicles":
                needle = self.query.casefold().replace(" ", "").replace("-", "")
                rows = [r for r in rows if needle in str(r.get("plate", "")).casefold().replace(" ", "").replace("-", "")]
            elif self.kind == "national":
                needle = self.only_digits(self.query)
                rows = [r for r in rows if needle and needle in self.only_digits(r.get("national_id", ""))]
            else:
                needle = self.only_digits(self.query)
                rows = [r for r in rows if needle and any(
                    needle in self.only_digits(part)
                    for part in str(r.get("contact_numbers", "")).replace("،", ",").replace(";", ",").split(",")
                )]
            self.result = rows
        except Exception as exc:
            self.error = str(exc)
            logging.exception("%s search failed", self.kind)


class SearchActivityWidget(QWidget):
    """A compact, type-specific animated search visual for local database queries."""
    CONFIG = {
        "profiles": ("activity_profiles", "activity_profiles_sub", "profile"),
        "vehicles": ("activity_vehicles", "activity_vehicles_sub", "vehicle"),
        "national": ("activity_national", "activity_national_sub", "national"),
        "phones": ("activity_phones", "activity_phones_sub", "phone"),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(100)
        self.setMaximumHeight(100)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.kind = "profiles"
        self.lang = "fa"
        self.phase = 0
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._tick)
        self.hide()

    def start(self, kind, lang):
        self.kind = kind if kind in self.CONFIG else "profiles"
        self.lang = lang
        self.phase = 0
        self.show()
        self._timer.start()
        self.update()

    def stop(self):
        self._timer.stop()
        self.hide()

    def _tick(self):
        self.phase = (self.phase + 3) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(1, 1, -1, -1)
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0, QColor("#142a20"))
        grad.setColorAt(1, QColor("#0b1711"))
        painter.setPen(QPen(QColor("#34724b"), 1))
        painter.setBrush(grad)
        painter.drawRoundedRect(rect, 16, 16)

        # Icon panel and its moving scan motif.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(28, 91, 56, 90))
        painter.drawRoundedRect(16, 13, 82, 74, 13, 13)
        accent = QColor("#65efaa")
        painter.setPen(QPen(accent, 2.2))
        cx, cy = 57, 50
        if self.kind == "national":
            painter.drawRoundedRect(29, 30, 56, 39, 5, 5)
            painter.drawEllipse(36, 39, 11, 11)
            painter.drawLine(53, 41, 77, 41)
            painter.drawLine(53, 49, 77, 49)
            painter.drawLine(35, 61, 77, 61)
            sx = 30 + (self.phase % 110) * 0.5
            painter.setPen(QPen(QColor(105, 255, 180, 190), 2))
            painter.drawLine(int(sx), 28, int(sx), 71)
        elif self.kind == "vehicle":
            painter.drawRoundedRect(25, 34, 64, 31, 6, 6)
            painter.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            painter.drawText(31, 54, "IR  ••••")
            sx = 26 + (self.phase % 120) * 0.52
            painter.setPen(QPen(QColor(105, 255, 180, 190), 2))
            painter.drawLine(int(sx), 31, int(sx), 68)
        elif self.kind == "phone":
            painter.drawRoundedRect(39, 22, 34, 57, 7, 7)
            painter.drawLine(49, 28, 63, 28)
            painter.drawEllipse(53, 70, 6, 4)
            for radius in (23, 31):
                alpha = 90 if (self.phase // 25) % 2 else 190
                painter.setPen(QPen(QColor(105, 255, 180, alpha), 2))
                painter.drawArc(43-radius//3, 35-radius//3, radius, radius, 35*16, 110*16)
        else:
            painter.drawEllipse(30, 27, 38, 38)
            painter.drawLine(63, 61, 82, 78)
            painter.setPen(QPen(QColor(105, 255, 180, 190), 2))
            angle = self.phase
            import math
            x = 49 + int(math.cos(math.radians(angle)) * 17)
            y = 46 + int(math.sin(math.radians(angle)) * 17)
            painter.drawPoint(x, y)

        title_key, sub_key, _ = self.CONFIG[self.kind]
        title = TEXT[self.lang].get(title_key, "Searching")
        subtitle = TEXT[self.lang].get(sub_key, "Searching local records")
        painter.setPen(QColor("#e9fff1"))
        painter.setFont(QFont("Tahoma", 11, QFont.Weight.Bold))
        painter.drawText(116, 37, title)
        painter.setPen(QColor("#9ab9a6"))
        painter.setFont(QFont("Tahoma", 9))
        painter.drawText(116, 57, subtitle)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#203e2c"))
        painter.drawRoundedRect(116, 70, max(80, self.width()-140), 5, 2, 2)
        span = max(80, self.width()-140)
        moving = int((self.phase % 180) / 180 * (span + 90)) - 90
        painter.setBrush(QColor("#59e99a"))
        painter.drawRoundedRect(116 + moving, 70, 90, 5, 2, 2)
        painter.end()


class ClickablePhoto(QToolButton):
    def __init__(self, parent=None):
        super().__init__(parent); self.setObjectName("Photo"); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(190, 185)); self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.setMinimumSize(210, 220); self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    def set_photo(self, encoded, empty_text, change_text):
        pix = pixmap_from_data(encoded, QSize(190, 185))
        if pix.isNull(): self.setIcon(QIcon()); self.setText(empty_text)
        else: self.setText(change_text); self.setIcon(QIcon(pix))


class ProfileDialog(QDialog):
    def __init__(self, labels, lang, parent=None, record=None):
        super().__init__(parent)
        self.t=labels; self.lang=lang; self.record=record or {}
        self.photo_b64=self.record.get("photo_b64", "")
        self.gallery_b64=list(self.record.get("gallery_b64", []) or [])
        self.setWindowTitle(self.t["edit"] if record else self.t["create"])
        self.setMinimumSize(560, 420)
        screen = QGuiApplication.primaryScreen()
        available = screen.availableGeometry() if screen else None
        if available:
            self.resize(min(1060, int(available.width()*0.94)), min(820, int(available.height()*0.90)))
        else:
            self.resize(980, 680)
        root=QVBoxLayout(self); root.setContentsMargins(22,20,22,18); root.setSpacing(14)
        header=QLabel("PROFILE DETAILS  /  ENCRYPTED LOCAL RECORD")
        header.setStyleSheet("color:#63df99;font-weight:900;letter-spacing:1.2px;font-size:10pt;")
        root.addWidget(header)

        body=QHBoxLayout(); body.setSpacing(18); self.body_layout=body
        left=QVBoxLayout(); left.setSpacing(12)
        self.photo=ClickablePhoto(); self.photo.setMinimumWidth(180); self.photo.setMinimumHeight(180)
        self.photo.set_photo(self.photo_b64,self.t["photo_empty"],self.t["photo_change"])
        self.photo.clicked.connect(self.choose_photo); left.addWidget(self.photo, 0)

        self.gallery_panel=QFrame(); self.gallery_panel.setObjectName("GalleryPanel")
        gp=QVBoxLayout(self.gallery_panel); gp.setContentsMargins(13,12,13,12); gp.setSpacing(9)
        gh=QHBoxLayout(); gallery_title=QLabel("گالری تصاویر" if lang=="fa" else "IMAGE GALLERY")
        gallery_title.setStyleSheet("font-weight:900;font-size:12pt;color:#eafff1;")
        self.gallery_count=QLabel(); self.gallery_count.setStyleSheet("color:#75dca0;font-weight:700;")
        gh.addWidget(gallery_title); gh.addStretch(1); gh.addWidget(self.gallery_count); gp.addLayout(gh)
        self.gallery_hint=QLabel("تصاویر اضافی پرونده؛ مستقل از تصویر شاخص" if lang=="fa" else "Additional record images, separate from the featured photo")
        self.gallery_hint.setWordWrap(True); self.gallery_hint.setObjectName("Muted"); gp.addWidget(self.gallery_hint)
        self.gallery_add=QPushButton("＋ افزودن تصاویر" if lang=="fa" else "＋ Add images")
        self.gallery_add.setObjectName("Primary"); self.gallery_add.clicked.connect(self.choose_gallery_images); gp.addWidget(self.gallery_add)
        self.gallery_scroll=QScrollArea(); self.gallery_scroll.setWidgetResizable(True); self.gallery_scroll.setMinimumHeight(130); self.gallery_scroll.setMaximumHeight(220)
        self.gallery_host=QWidget(); self.gallery_grid=QGridLayout(self.gallery_host); self.gallery_grid.setContentsMargins(3,3,3,3); self.gallery_grid.setSpacing(9)
        self.gallery_scroll.setWidget(self.gallery_host); gp.addWidget(self.gallery_scroll)
        left.addWidget(self.gallery_panel, 1); body.addLayout(left, 1)

        scroll=QScrollArea(); scroll.setWidgetResizable(True); form_host=QWidget(); form=QFormLayout(form_host)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight); form.setHorizontalSpacing(14); form.setVerticalSpacing(12)
        self.fields={}
        base=[("first",self.t["first"]),("last",self.t["last"]),("birth_year",self.t["year"])]
        for key,label in base:
            w=QLineEdit(str(self.record.get(key,""))); self.fields[key]=w; form.addRow(label,w)
        self.group=QComboBox()
        for label,value in zip(self.t["category_options"],self.t["category_values"]): self.group.addItem(label,value)
        idx=self.group.findData(self.record.get("category","general"))
        if idx>=0: self.group.setCurrentIndex(idx)
        form.addRow(self.t["category"],self.group)
        for key,(fa,en) in FIELD_LABELS.items():
            label=fa if lang=="fa" else en; w=QLineEdit(str(self.record.get(key,""))); self.fields[key]=w; form.addRow(label,w)
        self.notes=QTextEdit(); self.notes.setPlainText(str(self.record.get("notes",""))); self.notes.setMinimumHeight(110); form.addRow(self.t["notes"],self.notes)
        code=QLabel(self.record.get("record_code","پس از ذخیره ساخته می‌شود" if lang=="fa" else "Generated on save"))
        code.setStyleSheet("color:#55df98;font-family:Consolas;font-weight:800;"); form.addRow(self.t["code"],code)
        scroll.setWidget(form_host); body.addWidget(scroll, 1)
        body_host=QWidget(); body_host.setMinimumWidth(0); body_host.setLayout(body)
        body_scroll=QScrollArea(); body_scroll.setWidgetResizable(True); body_scroll.setFrameShape(QFrame.Shape.NoFrame); body_scroll.setWidget(body_host)
        root.addWidget(body_scroll,1)
        buttons=QHBoxLayout(); buttons.addStretch(1)
        save=QPushButton(self.t["save"]); save.setObjectName("Primary"); save.clicked.connect(self.accept)
        cancel=QPushButton(self.t["cancel"]); cancel.clicked.connect(self.reject)
        buttons.addWidget(save); buttons.addWidget(cancel); root.addLayout(buttons)
        self.render_gallery()
        self._adapt_dialog_layout()

    def _adapt_dialog_layout(self):
        if not hasattr(self, "body_layout"):
            return
        narrow = self.width() < 900
        self.body_layout.setDirection(QBoxLayout.Direction.TopToBottom if narrow else QBoxLayout.Direction.LeftToRight)
        self.photo.setMinimumWidth(160 if narrow else 220)
        self.photo.setMinimumHeight(160 if narrow else 220)
        self.gallery_scroll.setMinimumHeight(110 if narrow else 150)
        self.gallery_scroll.setMaximumHeight(180 if narrow else 240)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._adapt_dialog_layout()

    @staticmethod
    def encode_image(path, max_edge=1500, quality=82):
        pix=QPixmap(path)
        if pix.isNull(): return ""
        image=pix.toImage()
        if image.width()>max_edge or image.height()>max_edge:
            image=image.scaled(max_edge,max_edge,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
        arr=QByteArray(); buf=QBuffer(arr); buf.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buf,"JPEG",quality); buf.close()
        return base64.b64encode(bytes(arr)).decode("ascii")

    def choose_photo(self):
        path,_=QFileDialog.getOpenFileName(self,self.t["choose"],"","Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:return
        encoded=self.encode_image(path,1500,86)
        if not encoded: QMessageBox.warning(self,self.t["choose"],"Could not open this image."); return
        self.photo_b64=encoded
        self.photo.set_photo(self.photo_b64,self.t["photo_empty"],self.t["photo_change"])

    def choose_gallery_images(self):
        paths,_=QFileDialog.getOpenFileNames(self,self.t["choose"],"","Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not paths:return
        added=0
        for path in paths:
            encoded=self.encode_image(path,1500,82)
            if encoded:
                self.gallery_b64.append(encoded); added+=1
        self.render_gallery()
        if added==0: QMessageBox.warning(self,self.t["choose"],"No valid images could be opened.")

    def clear_gallery(self):
        while self.gallery_grid.count():
            item=self.gallery_grid.takeAt(0); widget=item.widget()
            if widget: widget.deleteLater()

    def render_gallery(self):
        self.clear_gallery()
        self.gallery_count.setText(f"{len(self.gallery_b64)} تصویر" if self.lang=="fa" else f"{len(self.gallery_b64)} images")
        if not self.gallery_b64:
            empty=QLabel("هنوز تصویری به گالری اضافه نشده" if self.lang=="fa" else "No gallery images yet")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter); empty.setObjectName("Muted")
            self.gallery_grid.addWidget(empty,0,0,1,3); return
        for index,encoded in enumerate(self.gallery_b64):
            tile=QFrame(); tile.setObjectName("GalleryThumb"); lay=QVBoxLayout(tile); lay.setContentsMargins(6,6,6,6); lay.setSpacing(5)
            thumb=QToolButton(); thumb.setCursor(Qt.CursorShape.PointingHandCursor); thumb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            thumb.setIcon(QIcon(pixmap_from_data(encoded,QSize(105,92)))); thumb.setIconSize(QSize(105,92)); thumb.setMinimumSize(112,100)
            thumb.clicked.connect(lambda checked=False,i=index:self.preview_gallery_image(i)); lay.addWidget(thumb)
            remove=QPushButton("حذف" if self.lang=="fa" else "Remove"); remove.setObjectName("Danger")
            remove.clicked.connect(lambda checked=False,i=index:self.remove_gallery_image(i)); lay.addWidget(remove)
            self.gallery_grid.addWidget(tile,index//3,index%3)

    def remove_gallery_image(self,index):
        if index<0 or index>=len(self.gallery_b64): return
        self.gallery_b64.pop(index); self.render_gallery()

    def preview_gallery_image(self,index):
        if index<0 or index>=len(self.gallery_b64): return
        pix=pixmap_from_data(self.gallery_b64[index],QSize(900,680))
        dlg=QDialog(self); dlg.setWindowTitle("Gallery image" if self.lang=="en" else "نمایش تصویر")
        dlg.resize(940,740); layout=QVBoxLayout(dlg); view=QLabel(); view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        view.setPixmap(pix); layout.addWidget(view); close=QPushButton(self.t["cancel"]); close.clicked.connect(dlg.accept); layout.addWidget(close); dlg.exec()

    def get_data(self):
        data={k:v for k,v in self.record.items() if k not in ("id","created_at","updated_at")}
        data.update({key:w.text().strip() for key,w in self.fields.items()})
        data.update({"category":self.group.currentData(),"notes":self.notes.toPlainText().strip(),"photo_b64":self.photo_b64,"gallery_b64":list(self.gallery_b64)})
        return data


class ProfileCard(QFrame):
    open_requested=Signal(int); delete_requested=Signal(int)
    def __init__(self,record,labels,parent=None):
        super().__init__(parent)
        self.record=record; self.setObjectName("PersonCard")
        self.setMinimumHeight(226); self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        shadow=QGraphicsDropShadowEffect(self); shadow.setBlurRadius(24); shadow.setOffset(0,5); shadow.setColor(QColor(0,0,0,125))
        self.setGraphicsEffect(shadow)
        row=QHBoxLayout(self); row.setContentsMargins(17,15,17,15); row.setSpacing(18)

        photo=QLabel(); photo.setFixedSize(148,178); photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        photo.setStyleSheet("background:#09140e;border:1px solid #3b7650;border-radius:17px;color:#67bd86;")
        pix=pixmap_from_data(record.get("photo_b64",""),QSize(148,178))
        if pix.isNull(): photo.setText("◈\n\n"+labels["no_image"])
        else: photo.setPixmap(pix)
        row.addWidget(photo,0,Qt.AlignmentFlag.AlignVCenter)

        details=QVBoxLayout(); details.setSpacing(9)
        name=f"{record.get('first','')} {record.get('last','')}".strip() or "—"
        title=QLabel(name); title.setStyleSheet("font-size:16pt;font-weight:900;color:#f0fff5;padding-bottom:2px;")
        title.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter); details.addWidget(title)

        chips=QHBoxLayout(); chips.setSpacing(7)
        code=QLabel(f"⌑  {record.get('record_code','—')}")
        code.setStyleSheet("color:#69e8a2;background:#10251a;border:1px solid #2d6542;border-radius:9px;padding:6px 10px;font-family:Consolas;font-size:9pt;")
        category_value=record.get("category","general")
        cat_text=labels["category_options"][labels["category_values"].index(category_value)] if category_value in labels["category_values"] else category_value
        cat=QLabel("◈  "+str(cat_text)); cat.setStyleSheet("color:#c1e9d0;background:#172a20;border:1px solid #315941;border-radius:9px;padding:6px 10px;")
        gallery_count=len(record.get("gallery_b64",[]) or [])
        gallery=QLabel((f"▧  {gallery_count} تصویر" if labels is TEXT["fa"] else f"▧  {gallery_count} images"))
        gallery.setStyleSheet("color:#a8d7bb;background:#13251c;border:1px solid #2a5038;border-radius:9px;padding:6px 10px;")
        chips.addWidget(code); chips.addWidget(cat); chips.addWidget(gallery); chips.addStretch(1); details.addLayout(chips)

        extra=[]
        if record.get("national_id"): extra.append(("کد ملی" if labels is TEXT["fa"] else "National ID")+": "+record["national_id"])
        if record.get("contact_numbers"): extra.append(("تماس" if labels is TEXT["fa"] else "Contact")+": "+record["contact_numbers"])
        if record.get("plate"): extra.append(("پلاک" if labels is TEXT["fa"] else "Plate")+": "+record["plate"])
        if record.get("job"): extra.append(("شغل" if labels is TEXT["fa"] else "Job")+": "+record["job"])
        if record.get("notes"): extra.append(record["notes"])
        if extra:
            desc=QLabel("  •  ".join(extra)); desc.setWordWrap(True); desc.setMaximumHeight(48)
            desc.setStyleSheet("color:#a7b9ad;font-size:9pt;padding:2px 3px;"); details.addWidget(desc)
        else:
            hint=QLabel("پرونده محلی رمزنگاری‌شده" if labels is TEXT["fa"] else "Encrypted local profile")
            hint.setStyleSheet("color:#829e8c;font-size:9pt;"); details.addWidget(hint)

        details.addStretch(1)
        actions=QHBoxLayout(); actions.setSpacing(8)
        edit=QPushButton("✎  "+labels["open"]); edit.setObjectName("Primary")
        edit.clicked.connect(lambda:self.open_requested.emit(record["id"]))
        delete=QPushButton("⌫  "+labels["delete"]); delete.setObjectName("Danger")
        delete.clicked.connect(lambda:self.delete_requested.emit(record["id"]))
        actions.addWidget(edit); actions.addWidget(delete); actions.addStretch(1); details.addLayout(actions)
        row.addLayout(details,1)


RESTORE_TEXT = {
    "fa": {
        "btn": "بازگردانی از پشتیبان",
        "pick": "انتخاب فایل پشتیبان",
        "ask": "اطلاعات پشتیبان چگونه بازگردانی شود؟",
        "ask_info": "جایگزین کردن: همه‌ی پرونده‌های فعلی حذف و پرونده‌های پشتیبان جای آن‌ها می‌نشینند.\nافزودن کنار اطلاعات: پرونده‌های پشتیبان به پرونده‌های فعلی اضافه می‌شوند و چیزی حذف نمی‌شود.\nپیش از هر بازگردانی، از وضعیت فعلی یک پشتیبان ایمنی ساخته می‌شود.",
        "replace": "جایگزین کردن اطلاعات فعلی",
        "merge": "افزودن کنار اطلاعات فعلی",
        "cancel": "انصراف",
        "confirm_replace": "همه‌ی پرونده‌های فعلی حذف و با پشتیبان جایگزین می‌شوند. ادامه می‌دهید؟",
        "done": "بازگردانی کامل شد. تعداد پرونده‌های بازگردانی‌شده: {count}\nپشتیبان ایمنی از وضعیت قبلی: {safety}",
        "failed": "بازگردانی انجام نشد. هیچ تغییری در اطلاعات اعمال نشد.",
    },
    "en": {
        "btn": "Restore from backup",
        "pick": "Choose backup file",
        "ask": "How should the backup be restored?",
        "ask_info": "Replace: all current records are deleted and the backup records take their place.\nAdd alongside: backup records are added to the current records and nothing is deleted.\nBefore any restore, a safety backup of the current state is created.",
        "replace": "Replace current data",
        "merge": "Add alongside current data",
        "cancel": "Cancel",
        "confirm_replace": "All current records will be deleted and replaced with the backup. Continue?",
        "done": "Restore completed. Records restored: {count}\nSafety backup of the previous state: {safety}",
        "failed": "Restore failed. No data was changed.",
    },
}


class MainWindow(QMainWindow):
    def __init__(self,db):
        super().__init__()
        self.db=db
        self.settings=QSettings("CITYDATAPEOPLE","Desktop")
        self.lang=self.settings.value("language","fa")
        self.current_query=""; self.offset=0; self.page_size=24
        self.worker=None; self.pending_query=None; self.records=[]
        self.profile_search_started_at = 0.0
        self.search_animation_ms = int(self.settings.value("search_animation_ms", 1000))
        if self.search_animation_ms not in (1000, 2000): self.search_animation_ms = 1000
        self.field_results={"vehicles":[],"national":[],"phones":[]}
        self.field_workers={"vehicles":None,"national":None,"phones":None}
        self.field_pending={"vehicles":None,"national":None,"phones":None}
        self.resize(1120,740); self.setMinimumSize(640,480)
        self.build_ui()
        self.apply_font(self.settings.value("font","Vazirmatn"),int(self.settings.value("font_size",10)))
        self.apply_theme(self.settings.value("theme","cyber"))
        self.retranslate(); self.switch_page(0); self.start_search("",0)

    @property
    def t(self): return TEXT[self.lang]

    def build_ui(self):
        root=QWidget(); root.setObjectName("Root")
        root.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        shell=QHBoxLayout(root); shell.setContentsMargins(0,0,0,0); shell.setSpacing(0)
        shell.setDirection(QBoxLayout.Direction.LeftToRight)
        self.sidebar=QFrame(); self.sidebar.setObjectName("Sidebar")
        self.sidebar.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.sidebar.setFixedWidth(230)
        side=QVBoxLayout(self.sidebar); side.setContentsMargins(17,24,17,18); side.setSpacing(9)
        self.brand=QLabel("CDP"); self.brand.setObjectName("Brand")
        self.brand_sub=QLabel("CITYDATAPEOPLE"); self.brand_sub.setObjectName("Eyebrow")
        side.addWidget(self.brand); side.addWidget(self.brand_sub); side.addSpacing(12)
        self.nav=[]; self.nav_icons=["◈","▦","⌕","▤","☎","◍","⚙","▣"]
        self.nav_keys=["dashboard","profiles","vehicles","national","phones","face","settings","backups"]
        for icon,key in zip(self.nav_icons,self.nav_keys):
            b=QPushButton(icon+"   "+key); b.setObjectName("Nav"); b.setCheckable(True)
            b.clicked.connect(lambda checked=False,i=len(self.nav):self.switch_page(i))
            self.nav.append(b); side.addWidget(b)
        side.addStretch(1)
        self.local_badge=QLabel("●  LOCAL / ENCRYPTED")
        self.local_badge.setStyleSheet("color:#49dc8b;border:1px solid #28563a;border-radius:8px;padding:8px;font-family:Consolas;font-size:8pt;")
        side.addWidget(self.local_badge)
        self.sidebar_version=QLabel("SECURE WORKSPACE  •  v5.1"); side.addWidget(self.sidebar_version)
        shell.addWidget(self.sidebar)

        self.main_area=QWidget(); outer=QVBoxLayout(self.main_area)
        outer.setContentsMargins(28,22,28,18); outer.setSpacing(14)
        top=QHBoxLayout(); titles=QVBoxLayout()
        self.eyebrow=QLabel("SECURE LOCAL WORKSPACE"); self.eyebrow.setObjectName("Eyebrow")
        self.page_title=QLabel(); self.page_title.setObjectName("PageTitle")
        self.subtitle=QLabel(); self.subtitle.setObjectName("Muted"); self.subtitle.setWordWrap(True)
        titles.addWidget(self.eyebrow); titles.addWidget(self.page_title); titles.addWidget(self.subtitle)
        top.addLayout(titles); top.addStretch(1)
        self.lang_btn=QPushButton("EN"); self.lang_btn.clicked.connect(self.toggle_language); top.addWidget(self.lang_btn)
        outer.addLayout(top)
        self.stack=QStackedWidget(); outer.addWidget(self.stack,1)
        self.footer=QLabel(); self.footer.setObjectName("Muted"); self.footer.setAlignment(Qt.AlignmentFlag.AlignCenter); outer.addWidget(self.footer)
        shell.addWidget(self.main_area,1); self.setCentralWidget(root)

        self.dashboard_page=QWidget(); dash_page_layout=QVBoxLayout(self.dashboard_page); dash_page_layout.setContentsMargins(0,0,0,0)
        dash_scroll=QScrollArea(); dash_scroll.setWidgetResizable(True); dash_scroll.setFrameShape(QFrame.Shape.NoFrame)
        dash_content=QWidget(); d=QVBoxLayout(dash_content); d.setContentsMargins(2,4,2,8); d.setSpacing(16)
        metrics=QHBoxLayout(); metrics.setSpacing(14); self.metric_total=self.make_metric(); self.metric_shown=self.make_metric(); self.metric_secure=self.make_metric()
        metrics.addWidget(self.metric_total); metrics.addWidget(self.metric_shown); metrics.addWidget(self.metric_secure); d.addLayout(metrics)
        dash_actions=QHBoxLayout(); self.dash_new=QPushButton(); self.dash_new.setObjectName("Primary"); self.dash_new.clicked.connect(self.new_record)
        self.dash_profiles=QPushButton(); self.dash_profiles.clicked.connect(lambda:self.switch_page(1))
        self.dash_face=QPushButton(); self.dash_face.clicked.connect(lambda:self.switch_page(5))
        dash_actions.addWidget(self.dash_new); dash_actions.addWidget(self.dash_profiles); dash_actions.addWidget(self.dash_face); dash_actions.addStretch(1); d.addLayout(dash_actions)
        self.dash_recent_title=QLabel(); self.dash_recent_title.setStyleSheet("font-size:14pt;font-weight:800;"); d.addWidget(self.dash_recent_title)
        self.dash_grid_host=QWidget(); self.dash_grid=QGridLayout(self.dash_grid_host); self.dash_grid.setSpacing(12); d.addWidget(self.dash_grid_host)
        dash_scroll.setWidget(dash_content); dash_page_layout.addWidget(dash_scroll); self.stack.addWidget(self.dashboard_page)

        self.profiles_page=QWidget(); p=QVBoxLayout(self.profiles_page); p.setContentsMargins(0,0,0,0)
        sr=QHBoxLayout(); self.search=QLineEdit(); self.search.setMinimumHeight(46)
        self.search.textChanged.connect(lambda:self.debounce.start()); self.debounce=QTimer(self); self.debounce.setSingleShot(True); self.debounce.setInterval(320); self.debounce.timeout.connect(lambda:self.start_search(self.search.text(),0))
        self.new_btn=QPushButton(); self.new_btn.setObjectName("Primary"); self.new_btn.clicked.connect(self.new_record)
        sr.addWidget(self.search,1); sr.addWidget(self.new_btn); p.addLayout(sr)
        self.profile_activity=SearchActivityWidget(self.profiles_page); p.addWidget(self.profile_activity)
        self.result_label=QLabel(); self.result_label.setObjectName("Muted"); p.addWidget(self.result_label)
        self.profile_scroll=QScrollArea(); self.profile_scroll.setWidgetResizable(True); self.profile_host=QWidget(); self.profile_grid=QGridLayout(self.profile_host); self.profile_grid.setSpacing(15); self.profile_scroll.setWidget(self.profile_host); p.addWidget(self.profile_scroll,1)
        self.more_btn=QPushButton("نمایش موارد بیشتر"); self.more_btn.clicked.connect(self.load_more); p.addWidget(self.more_btn)
        self.stack.addWidget(self.profiles_page)

        self.search_pages={}
        for kind in ("vehicles","national","phones"):
            page, controls=self.build_field_search_page(kind)
            self.search_pages[kind]=controls
            self.stack.addWidget(page)
        self.vehicle_page=self.search_pages["vehicles"]["page"]
        self.plate_search=self.search_pages["vehicles"]["input"]
        self.vehicle_note=self.search_pages["vehicles"]["note"]
        self.vehicle_results=self.search_pages["vehicles"]["results"]
        self.vehicle_grid=self.search_pages["vehicles"]["grid"]

        # صفحه شناسایی چهره — در ستون ناوبری قبل از تنظیمات
        self.face_page=FaceRecognitionPage(self.db, lambda:self.lang, self)
        self.face_page.open_requested.connect(self.edit_record_by_id)
        self.stack.addWidget(self.face_page)

        self.settings_page=QWidget(); st=QVBoxLayout(self.settings_page); st.setContentsMargins(0,0,0,0)
        settings_scroll=QScrollArea(); settings_scroll.setWidgetResizable(True); settings_scroll.setFrameShape(QFrame.Shape.NoFrame)
        settings_host=QWidget(); settings_layout=QVBoxLayout(settings_host); settings_layout.setContentsMargins(8,8,8,8); settings_layout.setSpacing(16)
        panel=QFrame(); panel.setObjectName("Panel"); panel.setMinimumWidth(420); panel_shadow=QGraphicsDropShadowEffect(panel); panel_shadow.setBlurRadius(30); panel_shadow.setOffset(0,7); panel_shadow.setColor(QColor(0,0,0,110)); panel.setGraphicsEffect(panel_shadow); pf=QFormLayout(panel); pf.setContentsMargins(24,24,24,24); pf.setHorizontalSpacing(22); pf.setVerticalSpacing(18)
        self.font_combo=QComboBox(); self.populate_font_combo()
        self.font_size_combo=QComboBox()
        for size in (9,10,11,12,13,14,15,16): self.font_size_combo.addItem(f"{size} pt",size)
        self.font_size_combo.setCurrentIndex(max(0,self.font_size_combo.findData(int(self.settings.value("font_size",10)))))
        self.theme_combo=QComboBox(); self.theme_combo.addItem("Cyber Green / سبز سایبری","cyber"); self.theme_combo.addItem("Emerald Glass / زمردی","emerald"); self.theme_combo.addItem("Graphite / گرافیتی","graphite")
        theme_index=self.theme_combo.findData(self.settings.value("theme","cyber"))
        if theme_index>=0:self.theme_combo.setCurrentIndex(theme_index)
        self.settings_language=QComboBox(); self.settings_language.addItem("فارسی","fa"); self.settings_language.addItem("English","en"); self.settings_language.setCurrentIndex(0 if self.lang=="fa" else 1)
        self.search_duration_combo=QComboBox(); self.search_duration_combo.addItem("۱ ثانیه / 1 second",1000); self.search_duration_combo.addItem("۲ ثانیه / 2 seconds",2000)
        duration_index=self.search_duration_combo.findData(int(self.settings.value("search_animation_ms",1000)))
        self.search_duration_combo.setCurrentIndex(max(0,duration_index))
        self.settings_hint=QLabel("تغییرات پس از فشردن دکمه اعمال تنظیمات ذخیره می‌شوند. / Changes are saved when you apply settings.")
        self.settings_hint.setWordWrap(True); self.settings_hint.setObjectName("Muted")
        self.apply_settings_btn=QPushButton(); self.apply_settings_btn.setObjectName("Primary"); self.apply_settings_btn.clicked.connect(self.save_settings)
        pf.addRow("فونت رابط / Interface font",self.font_combo); pf.addRow("اندازه فونت / Font size",self.font_size_combo); pf.addRow("قالب ظاهری / Appearance",self.theme_combo); pf.addRow("زبان / Language",self.settings_language); pf.addRow("مدت نمایش انیمیشن جست‌وجو / Search animation",self.search_duration_combo); pf.addRow(self.settings_hint); pf.addRow(self.apply_settings_btn)
        settings_layout.addWidget(panel); settings_layout.addStretch(1); settings_scroll.setWidget(settings_host); st.addWidget(settings_scroll); self.stack.addWidget(self.settings_page)

        self.backup_page=QWidget(); bp=QVBoxLayout(self.backup_page); bp.setContentsMargins(0,0,0,0)
        self.backup_note=QLabel(); self.backup_note.setWordWrap(True); self.backup_note.setObjectName("Muted"); bp.addWidget(self.backup_note)
        self.backup_btn=QPushButton(); self.backup_btn.setObjectName("Primary"); self.backup_btn.clicked.connect(self.make_backup); bp.addWidget(self.backup_btn,0,Qt.AlignmentFlag.AlignLeft)
        self.restore_btn=QPushButton(); self.restore_btn.clicked.connect(self.restore_backup); bp.addWidget(self.restore_btn,0,Qt.AlignmentFlag.AlignLeft); bp.addStretch(1); self.stack.addWidget(self.backup_page)

    def build_field_search_page(self,kind):
        page=QWidget(); layout=QVBoxLayout(page); layout.setContentsMargins(0,0,0,0); layout.setSpacing(10)
        note=QLabel(); note.setWordWrap(True); note.setObjectName("Muted"); layout.addWidget(note)
        field=QLineEdit(); field.setMinimumHeight(48); layout.addWidget(field)
        activity=SearchActivityWidget(page); layout.addWidget(activity)
        results=QLabel(); results.setObjectName("Muted"); layout.addWidget(results)
        host=QWidget(); grid=QGridLayout(host); grid.setSpacing(12)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(host); layout.addWidget(scroll,1)
        debounce=QTimer(self); debounce.setSingleShot(True); debounce.setInterval(320); debounce.timeout.connect(lambda k=kind,w=field:self.start_field_search(k,w.text()))
        field.textChanged.connect(lambda t=debounce:t.start())
        return page,{"page":page,"note":note,"input":field,"activity":activity,"results":results,"host":host,"grid":grid,"scroll":scroll,"debounce":debounce}

    def make_metric(self):
        f=QFrame(); f.setObjectName("Metric")
        shadow=QGraphicsDropShadowEffect(f); shadow.setBlurRadius(20); shadow.setOffset(0,4); shadow.setColor(QColor(0,0,0,95)); f.setGraphicsEffect(shadow)
        l=QVBoxLayout(f); l.setContentsMargins(13,10,13,10)
        label=QLabel("—"); label.setObjectName("Muted"); value=QLabel("0"); value.setStyleSheet("font-size:20pt;font-weight:900;color:#4ce995;")
        l.addWidget(label); l.addWidget(value); f.label=label; f.value=value; return f

    def populate_font_combo(self):
        available=installed_font_families(); preferred=["Vazirmatn","Tahoma","Segoe UI","Arial","B Nazanin","B Nazanin Outline"]; ordered=[]
        for family in preferred:
            if family in available and family not in ordered:ordered.append(family)
        ordered.extend(sorted(f for f in available if f not in ordered)); saved=self.settings.value("font","Vazirmatn")
        if saved not in ordered:ordered.insert(0,saved)
        if "B Nazanin" not in ordered:ordered.append("B Nazanin")
        for family in ordered:
            is_available=family in available; self.font_combo.addItem(family if is_available else f"{family}  —  نصب نیست",family)
            self.font_combo.setItemData(self.font_combo.count()-1,is_available,Qt.ItemDataRole.UserRole+1)
        idx=self.font_combo.findData(saved)
        if idx>=0:self.font_combo.setCurrentIndex(idx)

    def apply_font(self,name,size=None):
        available=installed_font_families()
        if name not in available:
            fallback="Tahoma" if "Tahoma" in available else (next(iter(available)) if available else "Sans Serif")
            logging.warning("Requested font unavailable: %s; using %s",name,fallback); name=fallback
        point_size=int(size or self.settings.value("font_size",10)); font=QFont(name,point_size); font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        app=QApplication.instance()
        if app:
            app.setFont(font)
        self.setFont(font)
        self.settings.setValue("font",name); self.settings.setValue("font_size",point_size)

    def apply_theme(self,name):
        palette=THEME_PALETTES.get(name,THEME_PALETTES["cyber"]); stylesheet=STYLESHEET
        for old_color,new_color in sorted(palette.items(),key=lambda item:len(item[0]),reverse=True):stylesheet=stylesheet.replace(old_color,new_color)
        app=QApplication.instance()
        if app:app.setStyleSheet(stylesheet)
        self.setStyleSheet(stylesheet)
        self.settings.setValue("theme",name)

    def retranslate(self):
        t=self.t; self.setWindowTitle("CITYDATAPEOPLE")
        # The navigation rail stays on the LEFT in both languages; only content direction changes.
        self.main_area.setLayoutDirection(Qt.LayoutDirection.RightToLeft if self.lang == "fa" else Qt.LayoutDirection.LeftToRight)
        self.sidebar.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        for i,(button,key,icon) in enumerate(zip(self.nav,self.nav_keys,self.nav_icons)):
            button.setText(icon+"   "+t[key])
        self.lang_btn.setText("EN" if self.lang=="fa" else "فارسی"); self.subtitle.setText(t["subtitle"]); self.footer.setText(t["footer"])
        self.metric_total.label.setText(t["total"]); self.metric_shown.label.setText(t["shown"]); self.metric_secure.label.setText(t["secure"]); self.metric_secure.value.setText("AES / FERNET")
        self.dash_new.setText(t["new"]); self.dash_profiles.setText(t["profiles"]); self.dash_face.setText(t["face"])
        self.dash_recent_title.setText(t["recent"])
        self.search.setPlaceholderText(t["search"]); self.new_btn.setText(t["new"]); self.more_btn.setText("نمایش موارد بیشتر" if self.lang=="fa" else "Load more")
        for kind,controls in self.search_pages.items():
            if kind=="vehicles":
                controls["note"].setText(t["vehicle_note"]); controls["input"].setPlaceholderText(t["plate_hint"])
            elif kind=="national":
                controls["note"].setText(t["national_note"]); controls["input"].setPlaceholderText(t["national_hint"])
            else:
                controls["note"].setText(t["phone_note"]); controls["input"].setPlaceholderText(t["phone_hint"])
        self.face_page.retranslate()
        if hasattr(self, "profile_activity") and self.profile_activity.isVisible():
            self.profile_activity.start("profiles", self.lang)
        for kind, controls in getattr(self, "search_pages", {}).items():
            activity = controls.get("activity")
            if activity and activity.isVisible(): activity.start(kind, self.lang)
        self.backup_note.setText(t["backup_note"]); self.backup_btn.setText(t["backup"]); self.restore_btn.setText(RESTORE_TEXT[self.lang]["btn"]); self.apply_settings_btn.setText(t["save_settings"])

    def switch_page(self,index):
        self.stack.setCurrentIndex(index)
        for i,b in enumerate(self.nav):b.setChecked(i==index)
        self.page_title.setText(self.t[self.nav_keys[index]])
        if index in (0,1):self.subtitle.setText(self.t["subtitle"])
        elif index in (2,3,4):self.subtitle.setText(self.t["vehicle_title"] if index==2 else self.t["national_note"] if index==3 else self.t["phone_note"])
        elif index==5:self.subtitle.setText(self.t["face"])
        elif index==6:self.subtitle.setText("CITYDATAPEOPLE  /  LOCAL CONFIGURATION")
        else:self.subtitle.setText(self.t["backup_note"])
        if index==1:self.start_search(self.search.text(),0)
        elif index in (2,3,4):self.start_field_search(self.nav_keys[index],self.search_pages[self.nav_keys[index]]["input"].text())

    def toggle_language(self):
        self.lang="en" if self.lang=="fa" else "fa"; self.settings.setValue("language",self.lang); self.settings.sync(); self.settings_language.setCurrentIndex(0 if self.lang=="fa" else 1); self.retranslate(); self.switch_page(self.stack.currentIndex()); self.start_search(self.search.text(),0)

    def save_settings(self):
        font_index=self.font_combo.currentIndex()
        if not self.font_combo.itemData(font_index,Qt.ItemDataRole.UserRole+1):
            QMessageBox.warning(self,"CITYDATAPEOPLE","این فونت روی ویندوز نصب نیست. فایل فونت را نصب کنید یا داخل پوشه fonts پروژه قرار دهید.\nThis font is not installed. Install it or place its .ttf/.otf file in the project fonts folder."); return
        try:
            chosen_language=self.settings_language.currentData()
            chosen_font=self.font_combo.currentData()
            chosen_size=int(self.font_size_combo.currentData())
            chosen_theme=self.theme_combo.currentData()
            chosen_duration=int(self.search_duration_combo.currentData())
            # Persist every setting together, then force QSettings to flush to disk.
            self.settings.setValue("language",chosen_language)
            self.settings.setValue("font",chosen_font)
            self.settings.setValue("font_size",chosen_size)
            self.settings.setValue("theme",chosen_theme)
            self.settings.setValue("search_animation_ms",chosen_duration)
            self.settings.sync()
            if self.settings.status() != QSettings.Status.NoError:
                raise RuntimeError("Could not write application settings to the Windows settings store.")
            self.search_animation_ms=chosen_duration
            self.lang=chosen_language
            self.apply_font(chosen_font,chosen_size)
            self.apply_theme(chosen_theme)
            self.settings.sync()
            self.retranslate()
            self.switch_page(self.stack.currentIndex())
            self.start_search(self.search.text(),0)
            QMessageBox.information(self,"CITYDATAPEOPLE",self.t["settings_saved"])
        except Exception as exc:
            logging.exception("Applying settings failed")
            QMessageBox.critical(self,"Settings",("اعمال تنظیمات انجام نشد: " if self.lang=="fa" else "Could not apply settings: ")+str(exc))

    def start_search(self,query,offset=0):
        query=query.strip()
        if self.worker and self.worker.isRunning():
            self.pending_query=(query,offset)
            if hasattr(self, "profile_activity"):
                if query: self.profile_activity.start("profiles", self.lang)
                else: self.profile_activity.stop()
            return
        self.current_query=query; self.offset=offset
        if hasattr(self, "profile_activity"):
            if query: self.profile_activity.start("profiles", self.lang)
            else: self.profile_activity.stop()
        self.profile_search_started_at=time.monotonic()
        self.worker=SearchWorker(self.db,query,offset); self.worker.completed.connect(self.on_search_complete); self.worker.failed.connect(self.on_search_failed); self.worker.start()

    def on_search_complete(self,query,results):
        if query!=self.current_query:return
        elapsed=int((time.monotonic()-self.profile_search_started_at)*1000)
        remaining=max(0,self.search_animation_ms-elapsed) if query else 0
        if remaining:
            QTimer.singleShot(remaining,lambda q=query,r=results:self._finish_profile_search(q,r))
            return
        self._finish_profile_search(query,results)

    def _finish_profile_search(self,query,results):
        if query!=self.current_query:return
        if hasattr(self, "profile_activity"): self.profile_activity.stop()
        if self.offset==0:self.records=results; self.clear_layout(self.profile_grid); self.clear_layout(self.dash_grid)
        else:self.records.extend(results)
        self.render_cards(results,self.offset)
        self.metric_total.value.setText(f"{self.db.count_records():,}"); self.metric_shown.value.setText(f"{len(self.records):,}")
        self.result_label.setText(f"{len(self.records):,}"); self.more_btn.setVisible(len(results)==24)
        if not self.records:
            empty=QLabel(self.t["no_results"] if query else self.t["no_records"]); empty.setAlignment(Qt.AlignmentFlag.AlignCenter); empty.setStyleSheet("color:#83a994;font-size:14pt;padding:25px;")
            self.profile_grid.addWidget(empty,0,0,1,2); self.dash_grid.addWidget(QLabel(self.t["no_records"]),0,0)
        if self.pending_query is not None:
            nxt=self.pending_query; self.pending_query=None
            if nxt!=(self.current_query,self.offset):self.start_search(*nxt)

    def on_search_failed(self,error):
        elapsed=int((time.monotonic()-self.profile_search_started_at)*1000)
        remaining=max(0,self.search_animation_ms-elapsed)
        if remaining:
            QTimer.singleShot(remaining,lambda e=error:self._finish_profile_search_error(e))
            return
        self._finish_profile_search_error(error)

    def _finish_profile_search_error(self,error):
        if hasattr(self, "profile_activity"): self.profile_activity.stop()
        QMessageBox.critical(self,"Search",error)
        if self.pending_query is not None:nxt=self.pending_query; self.pending_query=None; self.start_search(*nxt)

    def clear_layout(self,layout):
        while layout.count():
            item=layout.takeAt(0); widget=item.widget()
            if widget:widget.deleteLater()

    def card_columns(self):return 1 if self.width()<1120 else 2

    def render_cards(self,records,start_index=0):
        columns=self.card_columns()
        for i,rec in enumerate(records):
            card=ProfileCard(rec,self.t); card.open_requested.connect(self.edit_record_by_id); card.delete_requested.connect(self.delete_record_by_id)
            pos=start_index+i; self.profile_grid.addWidget(card,pos//columns,pos%columns)
            if pos<6:
                dash=ProfileCard(rec,self.t); dash.open_requested.connect(self.edit_record_by_id); dash.delete_requested.connect(self.delete_record_by_id); self.dash_grid.addWidget(dash,pos//columns,pos%columns)

    def render_field_cards(self,kind,records):
        controls=self.search_pages[kind]; grid=controls["grid"]; self.clear_layout(grid); columns=self.card_columns()
        if not records:
            empty=QLabel(self.t["no_results"]); empty.setAlignment(Qt.AlignmentFlag.AlignCenter); grid.addWidget(empty,0,0,1,columns); return
        for i,rec in enumerate(records):
            card=ProfileCard(rec,self.t); card.open_requested.connect(self.edit_record_by_id); card.delete_requested.connect(self.delete_record_by_id); grid.addWidget(card,i//columns,i%columns)

    def load_more(self):self.start_search(self.current_query,len(self.records))

    def _refresh_all_search_views(self):
        self.start_search(self.current_query,0)
        for kind,controls in self.search_pages.items():
            self.start_field_search(kind,controls["input"].text())

    def new_record(self):
        dlg=ProfileDialog(self.t,self.lang,self)
        if dlg.exec()==QDialog.DialogCode.Accepted:
            data=dlg.get_data()
            if not(data["first"] or data["last"]):QMessageBox.warning(self,"CITYDATAPEOPLE",self.t["required"]);return
            try:self.db.save_record(data); self.search.clear(); self._refresh_all_search_views(); self.switch_page(1)
            except Exception:logging.exception("Create profile failed");QMessageBox.critical(self,"Database","Could not save this profile.")

    def edit_record_by_id(self,record_id):
        rec=self.db.get_record_by_id(record_id)
        if not rec:QMessageBox.warning(self,"CITYDATAPEOPLE",self.t["no_results"]);return
        dlg=ProfileDialog(self.t,self.lang,self,rec)
        if dlg.exec()==QDialog.DialogCode.Accepted:
            data=dlg.get_data()
            if not(data["first"] or data["last"]):QMessageBox.warning(self,"CITYDATAPEOPLE",self.t["required"]);return
            try:self.db.save_record(data,record_id);self._refresh_all_search_views()
            except Exception:logging.exception("Update failed");QMessageBox.critical(self,"Database","Could not update this profile.")

    def delete_record_by_id(self,record_id):
        if QMessageBox.question(self,"CITYDATAPEOPLE",self.t["confirm_delete"],QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:self.db.delete_record(record_id);self._refresh_all_search_views();QMessageBox.information(self,"CITYDATAPEOPLE",self.t["deleted"])
        except Exception:logging.exception("Delete failed");QMessageBox.critical(self,"Database","Could not delete this record.")

    def start_field_search(self,kind,query):
        controls=self.search_pages[kind]
        q=str(query or "").strip()
        if len(q)<2:
            self.field_pending[kind]=None
            if controls.get("activity"): controls["activity"].stop()
            self.clear_layout(controls["grid"])
            controls["results"].setText(controls["note"].text())
            self.field_results[kind]=[]
            return

        controls["activity"].start(kind, self.lang)
        controls["results"].setText(self.t.get("activity_scanning", self.t["searching"]))
        current=self.field_workers.get(kind)
        if current is not None and current.isRunning():
            self.field_pending[kind]=q
            return

        worker=FieldSearchWorker(self.db,kind,q)
        self.field_workers[kind]=worker
        worker.finished.connect(lambda k=kind,w=worker:self.on_field_search_finished(k,w))
        worker.start()

    def on_field_search_finished(self,kind,worker):
        # Keep the type-specific animation visible for the selected minimum duration.
        if not getattr(worker,"_animation_delay_checked",False):
            worker._animation_delay_checked=True
            elapsed=int((time.monotonic()-worker.started_at)*1000)
            remaining=max(0,self.search_animation_ms-elapsed)
            if remaining:
                QTimer.singleShot(remaining,lambda k=kind,w=worker:self.on_field_search_finished(k,w))
                return
        controls=self.search_pages[kind]
        if self.field_workers.get(kind) is worker:
            self.field_workers[kind]=None

        pending=self.field_pending.get(kind)
        current_text=controls["input"].text().strip()
        if pending is not None and pending != worker.query:
            self.field_pending[kind]=None
            if len(pending)<2:
                controls["activity"].stop()
                self.clear_layout(controls["grid"])
                controls["results"].setText(controls["note"].text())
                self.field_results[kind]=[]
            else:
                self.start_field_search(kind,pending)
            return
        self.field_pending[kind]=None
        if current_text != worker.query:
            self.start_field_search(kind,current_text)
            return

        controls["activity"].stop()
        if worker.error:
            controls["results"].setText("Search error" if self.lang=="en" else "خطا در جست‌وجو")
            QMessageBox.critical(self,"Search",worker.error)
            return
        rows=worker.result
        self.field_results[kind]=rows
        controls["results"].setText(f"{len(rows):,}  /  {self.t['shown']}")
        self.render_field_cards(kind,rows)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if not hasattr(self,"sidebar") or not hasattr(self,"stack") or not hasattr(self,"metric_secure"):
            return
        width=self.width()
        if width<860:
            self.sidebar.setFixedWidth(72)
            self.brand_sub.hide(); self.brand.setText("C")
            self.local_badge.setText("●"); self.sidebar_version.hide()
            for button,icon in zip(self.nav,self.nav_icons):button.setText(icon); button.setToolTip(self.t[self.nav_keys[self.nav.index(button)]])
            self.main_area.layout().setContentsMargins(12,10,12,8)
            self.metric_secure.hide(); self.page_title.setStyleSheet("font-size:17pt;font-weight:800;")
        elif width<1120:
            self.sidebar.setFixedWidth(190); self.brand_sub.show(); self.brand.setText("CDP"); self.local_badge.setText("●  LOCAL")
            self.sidebar_version.show()
            for button,key,icon in zip(self.nav,self.nav_keys,self.nav_icons):button.setText(icon+"   "+self.t[key]); button.setToolTip("")
            self.main_area.layout().setContentsMargins(16,12,16,10)
            self.metric_secure.show(); self.page_title.setStyleSheet("font-size:20pt;font-weight:800;")
        else:
            self.sidebar.setFixedWidth(230); self.brand_sub.show(); self.brand.setText("CDP"); self.local_badge.setText("●  LOCAL / ENCRYPTED"); self.sidebar_version.show()
            for button,key,icon in zip(self.nav,self.nav_keys,self.nav_icons):button.setText(icon+"   "+self.t[key]); button.setToolTip("")
            self.main_area.layout().setContentsMargins(24,18,24,14)
            self.metric_secure.show(); self.page_title.setStyleSheet("font-size:23pt;font-weight:800;")
        index=self.stack.currentIndex()
        if index==1:
            self.clear_layout(self.profile_grid); self.clear_layout(self.dash_grid); self.render_cards(self.records,0)
        elif index==0:
            self.clear_layout(self.dash_grid)
            columns=self.card_columns()
            for i,rec in enumerate(self.records[:6]):
                card=ProfileCard(rec,self.t); card.open_requested.connect(self.edit_record_by_id); card.delete_requested.connect(self.delete_record_by_id)
                self.dash_grid.addWidget(card,i//columns,i%columns)
        elif index in (2,3,4):
            self.render_field_cards(self.nav_keys[index],self.field_results[self.nav_keys[index]])

    def restore_backup(self):
        T = RESTORE_TEXT[self.lang]
        path, _ = QFileDialog.getOpenFileName(self, T["pick"], str(BACKUP_DIR),
                                              "CITYDATAPEOPLE backup (*.enc);;All files (*)")
        if not path:
            return
        box = QMessageBox(self)
        box.setWindowTitle("CITYDATAPEOPLE")
        box.setText(T["ask"])
        box.setInformativeText(T["ask_info"])
        replace_btn = box.addButton(T["replace"], QMessageBox.ButtonRole.DestructiveRole)
        merge_btn = box.addButton(T["merge"], QMessageBox.ButtonRole.AcceptRole)
        box.addButton(T["cancel"], QMessageBox.ButtonRole.RejectRole)
        box.exec()
        clicked = box.clickedButton()
        if clicked is replace_btn:
            mode = "replace"
        elif clicked is merge_btn:
            mode = "merge"
        else:
            return
        if mode == "replace":
            answer = QMessageBox.question(self, "CITYDATAPEOPLE", T["confirm_replace"],
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                          QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            result = self.db.restore_backup(path, mode)
        except ValueError as exc:
            QMessageBox.critical(self, "CITYDATAPEOPLE", str(exc))
            return
        except Exception:
            logging.exception("Restore failed")
            QMessageBox.critical(self, "CITYDATAPEOPLE", T["failed"])
            return
        self._refresh_all_search_views()
        QMessageBox.information(self, "CITYDATAPEOPLE",
                                T["done"].format(count=result["count"], safety=result["safety"]))

    def make_backup(self):
        try:path=self.db.backup();QMessageBox.information(self,"CITYDATAPEOPLE",self.t["backup_done"]+"\n"+str(path))
        except Exception:logging.exception("Backup failed");QMessageBox.critical(self,"Backup","Backup could not be created.")

def valid_password(password):return len(password)==8 and password.isascii() and password.isalnum() and not any(ch.isupper() for ch in password)
def get_crypto_context():
    if not AUTH_PATH.exists():
        while True:
            password,ok=QInputDialog.getText(None,"CITYDATAPEOPLE / SETUP",TEXT["fa"]["setup"],QLineEdit.EchoMode.Password)
            if not ok:return None
            if not valid_password(password):QMessageBox.warning(None,"SECURITY",TEXT["fa"]["password_rule"]);continue
            repeat,ok=QInputDialog.getText(None,"CITYDATAPEOPLE / SETUP",TEXT["fa"]["repeat"],QLineEdit.EchoMode.Password)
            if not ok:return None
            if password!=repeat:QMessageBox.warning(None,"SECURITY",TEXT["fa"]["mismatch"]);continue
            setup_password(password);return authenticate(password)
    password,ok=QInputDialog.getText(None,"CITYDATAPEOPLE / SIGN IN",TEXT["fa"]["password"],QLineEdit.EchoMode.Password)
    if not ok:return None
    context=authenticate(password)
    if context is None:QMessageBox.critical(None,"SECURITY",TEXT["fa"]["badpass"])
    return context


def _qt_message_handler(mode, context, message):
    # Keep normal Qt chatter out of the console. Only real errors are shown there.
    if mode in (QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
        sys.stderr.write(f"[Qt ERROR] {message}\n")
        sys.stderr.flush()
    if mode == QtMsgType.QtFatalMsg:
        logging.critical("Qt fatal: %s", message)


def _python_exception_hook(exc_type, exc_value, exc_traceback):
    logging.critical("Unhandled application error", exc_info=(exc_type, exc_value, exc_traceback))
    sys.stderr.write(f"[ERROR] {exc_type.__name__}: {exc_value}\n")
    sys.stderr.flush()


def main():
    qInstallMessageHandler(_qt_message_handler)
    sys.excepthook = _python_exception_hook
    app=QApplication(sys.argv);app.setApplicationName(APP_NAME);app.setStyle("Fusion");app.setStyleSheet(STYLESHEET);load_project_fonts();app.setFont(QFont("Tahoma",10))
    crypto=get_crypto_context()
    if crypto is None:return 0
    window=MainWindow(PeopleDatabase(crypto));window.showMaximized();return app.exec()

if __name__=="__main__":sys.exit(main())