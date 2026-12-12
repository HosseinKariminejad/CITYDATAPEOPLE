import base64
import logging
import time

from PySide6.QtCore import (Qt, QThread, Signal, QTimer, QSize, QByteArray, QBuffer,
                            QIODevice, QPropertyAnimation, QEasingCurve, QRectF, QPointF, QRect)
from PySide6.QtGui import (QPixmap, QIcon, QColor, QPainter, QPen, QFont,
                           QLinearGradient, QBrush)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QToolButton,
    QFileDialog, QProgressBar, QScrollArea, QGridLayout, QFrame,
    QGraphicsDropShadowEffect, QMessageBox, QComboBox, QSizePolicy
)

from face_engine import (get_engine, embed_b64, embed_record_vectors, cosine_similarity)
from fx import HudOverlay, GlitchFlash, stagger_reveal

L = {
    "fa": {
        "note": "یک تصویر هدف انتخاب کنید؛ برنامه چهره را استخراج و با عکس شاخص و تمام عکس‌های گالری هر پرونده مقایسه می‌کند. از هر پرونده فقط بهترین نتیجه نمایش داده می‌شود.",
        "pick": "برای انتخاب تصویر هدف کلیک کنید",
        "change": "برای تغییر تصویر هدف کلیک کنید",
        "search": "⌕  شروع تطبیق چهره",
        "searching": "در حال تطبیق...",
        "no_face": "در تصویر هدف هیچ چهره‌ای پیدا نشد. تصویر واضح‌تری انتخاب کنید.",
        "no_results": "هیچ چهره‌ای با آستانه مطابقت پیدا نشد.",
        "matches": "نتیجه‌های تطبیق",
        "elapsed": "زمان",
        "rate": "سرعت",
        "per_sec": "چهره/ثانیه",
        "threshold": "آستانه حساسیت",
        "open": "مشاهده پرونده",
        "matched_via": "تطبیق از",
        "featured": "عکس شاخص",
        "gallery": "گالری",
        "rank": "رتبه",
        "images_scanned": "عکس بررسی‌شده",
        "records": "پرونده",
    },
    "en": {
        "note": "Pick a target image; the app extracts the face and compares it with every featured photo AND every gallery image of each record. Only the best match per record is shown.",
        "pick": "Click to choose the target image",
        "change": "Click to replace the target image",
        "search": "⌕  Start face matching",
        "searching": "Matching...",
        "no_face": "No face found in the target image. Choose a clearer photo.",
        "no_results": "No face passed the matching threshold.",
        "matches": "Match results",
        "elapsed": "Elapsed",
        "rate": "Speed",
        "per_sec": "faces/s",
        "threshold": "Sensitivity threshold",
        "open": "Open record",
        "matched_via": "Matched via",
        "featured": "Featured photo",
        "gallery": "Gallery",
        "rank": "Rank",
        "images_scanned": "images scanned",
        "records": "records",
    },
}

STAGES = {
    "fa": [
        ("engine", "راه‌اندازی موتور تشخیص چهره"),
        ("target", "استخراج چهره از تصویر هدف"),
        ("load",   "بازیابی و رمزگشایی پرونده‌ها"),
        ("embed",  "محاسبه بردار چهره (شاخص + گالری)"),
        ("rank",   "مقایسه و رتبه‌بندی شباهت"),
        ("done",   "تطبیق کامل شد"),
    ],
    "en": [
        ("engine", "Starting face engine"),
        ("target", "Extracting target face"),
        ("load",   "Loading and decrypting records"),
        ("embed",  "Computing embeddings (featured + gallery)"),
        ("rank",   "Comparing and ranking"),
        ("done",   "Matching complete"),
    ],
}


# ----------------------------------------------------------- Scan Line Effect
class ScanLine(QWidget):
    """خط اسکن بیومتریک متحرک با هاله نور روی تصویر هدف."""
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._t = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._t = 0.0
        self.show()
        self._timer.start()

    def stop(self):
        self._timer.stop()
        self.hide()

    def _tick(self):
        self._t += 0.02
        if self._t > 1.0:
            self._t = 0.0
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        y = int(self._t * self.height())
        # هاله نور پشت خط
        for i, (alpha, width) in enumerate(((18, 26), (36, 14), (70, 6))):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(85, 230, 154, alpha))
            painter.drawRect(0, y - width // 2, self.width(), width)
        # خط اصلی
        pen = QPen(QColor(85, 230, 154, 220), 2)
        painter.setPen(pen)
        painter.drawLine(0, y, self.width(), y)
        # براکت‌های گوشه
        painter.setPen(QPen(QColor(85, 230, 154, 120), 2))
        bl, br = 26, 26
        painter.drawLine(0, y - bl // 2, 0, y + bl // 2)
        painter.drawLine(self.width() - 2, y - br // 2, self.width() - 2, y + br // 2)
        painter.end()


# ------------------------------------------------------------ Similarity Bar
class SimilarityBar(QWidget):
    """نوار افقی گرادیانی که درصد شباهت را به صورت بصری نشان می‌دهد."""
    def __init__(self, value, parent=None):
        super().__init__(parent)
        self.value = max(0.0, min(1.0, value))
        self.setFixedHeight(8)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # مسیر خالی
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#122019"))
        painter.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 4, 4)
        # نوار پر
        w = self.width() * self.value
        if w < 1:
            return
        grad = QLinearGradient(0, 0, self.width(), 0)
        if self.value >= 0.80:   grad.setColorAt(0, QColor("#2bb565")); grad.setColorAt(1, QColor("#55e69a"))
        elif self.value >= 0.65: grad.setColorAt(0, QColor("#1d8a52")); grad.setColorAt(1, QColor("#8fe6a5"))
        elif self.value >= 0.55: grad.setColorAt(0, QColor("#9a8420")); grad.setColorAt(1, QColor("#e8d16a"))
        else:                    grad.setColorAt(0, QColor("#9a5a20")); grad.setColorAt(1, QColor("#e8a06a"))
        painter.setBrush(QBrush(grad))
        painter.drawRoundedRect(QRectF(0, 0, w, self.height()), 4, 4)


# --------------------------------------------------------------- Result Card
class MatchCard(QFrame):
    """کارت نتیجه با رتبه، شباهت بصری، منبع تطبیق و اطلاعات پرونده."""
    open_requested = Signal(int)

    def __init__(self, record, similarity, rank, matched_image_b64, lang, parent=None):
        super().__init__(parent)
        self.record = record
        self.setObjectName("PersonCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(0); shadow.setOffset(0, 4); shadow.setColor(QColor(0, 0, 0, 120))
        self.setGraphicsEffect(shadow)
        self._shadow = shadow
        row = QHBoxLayout(self); row.setContentsMargins(14, 14, 14, 14); row.setSpacing(14)

        # رتبه
        rank_box = QVBoxLayout()
        rank_label = QLabel(f"#{rank}")
        rank_label.setStyleSheet(
            ("color:#55e69a;font-size:19pt;font-weight:900;" if rank <= 3
             else "color:#5c8a6e;font-size:16pt;font-weight:800;"))
        rank_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rank_box.addWidget(rank_label)
        if rank <= 3:
            crown = QLabel(("🥇" if rank == 1 else "🥈" if rank == 2 else "🥉"))
            crown.setAlignment(Qt.AlignmentFlag.AlignCenter)
            crown.setStyleSheet("font-size:13pt;")
            rank_box.addWidget(crown)
        rank_box.addStretch(1)
        rank_host = QWidget(); rank_host.setLayout(rank_box); rank_host.setFixedWidth(56)
        row.addWidget(rank_host, 0, Qt.AlignmentFlag.AlignVCenter)

        # تصویر (نمایش تصویری که تطبیق از آن انجام شده)
        photo = QLabel(); photo.setFixedSize(112, 132)
        photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        photo.setStyleSheet("background:#09140e;border:2px solid #3b7650;border-radius:14px;color:#67bd86;")
        pix = QPixmap()
        raw_ok = False
        if matched_image_b64:
            raw_ok = pix.loadFromData(base64.b64decode(matched_image_b64))
        if raw_ok:
            photo.setPixmap(pix.scaled(110, 130, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                       Qt.TransformationMode.SmoothTransformation))
        else:
            photo.setText("◈")
        row.addWidget(photo, 0, Qt.AlignmentFlag.AlignVCenter)

        # اطلاعات
        details = QVBoxLayout(); details.setSpacing(6)
        name = f"{record.get('first', '')} {record.get('last', '')}".strip() or "—"
        title = QLabel(name)
        title.setStyleSheet("font-size:14pt;font-weight:900;color:#f0fff5;")
        title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        details.addWidget(title)

        top_row = QHBoxLayout(); top_row.setSpacing(8)
        percent = similarity * 100
        if percent >= 80:   color, label = "#55e69a", ("مطابقت بسیار بالا" if lang == "fa" else "Very high match")
        elif percent >= 65: color, label = "#8fe6a5", ("مطابقت بالا" if lang == "fa" else "High match")
        elif percent >= 55: color, label = "#e8d16a", ("مطابقت متوسط" if lang == "fa" else "Possible match")
        else:               color, label = "#e8a06a", ("مطابقت ضعیف" if lang == "fa" else "Weak match")

        pct_label = QLabel(f"{percent:.1f}%")
        pct_label.setStyleSheet(f"color:{color};font-size:13pt;font-weight:900;font-family:Consolas;")
        badge = QLabel(label)
        badge.setStyleSheet(f"color:{color};background:#10251a;border:1px solid #2d6542;"
                            "border-radius:8px;padding:4px 9px;font-weight:800;font-size:8.5pt;")
        top_row.addWidget(pct_label); top_row.addWidget(badge); top_row.addStretch(1)
        details.addLayout(top_row)
        details.addWidget(SimilarityBar(similarity))

        # منبع تطبیق
        source_text = (L[lang]["featured"] if not matched_image_b64 or record.get("photo_b64") == matched_image_b64
                       else f"{L[lang]['gallery']}")
        via = QLabel(f"◎ {L[lang]['matched_via']}: {source_text}")
        via.setStyleSheet("color:#75dca0;font-size:8.5pt;font-weight:700;")
        details.addWidget(via)

        extra = []
        if record.get("record_code"):
            extra.append(f"⌑ {record['record_code']}")
        if record.get("national_id"): extra.append(("کد ملی: " if lang == "fa" else "ID: ") + record["national_id"])
        if record.get("plate"):       extra.append(("پلاک: " if lang == "fa" else "Plate: ") + record["plate"])
        if extra:
            desc = QLabel("  •  ".join(extra))
            desc.setStyleSheet("color:#a7b9ad;font-size:9pt;")
            details.addWidget(desc)

        actions = QHBoxLayout(); actions.setSpacing(8)
        btn = QPushButton("↗  " + L[lang]["open"])
        btn.setFixedHeight(32)
        btn.clicked.connect(lambda: self.open_requested.emit(record["id"]))
        actions.addWidget(btn); actions.addStretch(1)
        details.addLayout(actions)
        details.addStretch(1)
        row.addLayout(details, 1)
        self.setMinimumHeight(170)

    def enterEvent(self, event):
        self._shadow.setBlurRadius(28)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._shadow.setBlurRadius(0)
        super().leaveEvent(event)


# ------------------------------------------------------------------- Worker
class FaceSearchWorker(QThread):
    stage = Signal(str)
    progress = Signal(int, int)          # پردازش‌شده، کل تصاویر
    record_progress = Signal(int, int)   # پرونده‌های پردازش‌شده، کل
    finished_ok = Signal(list, float, int)  # نتایج، زمان، کل تصاویر
    failed = Signal(str)

    def __init__(self, db, target_b64, threshold):
        super().__init__()
        self.db, self.target_b64, self.threshold = db, target_b64, threshold
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            t0 = time.perf_counter()
            self.stage.emit("engine")
            engine = get_engine()

            self.stage.emit("target")
            target_emb = embed_b64(engine, self.target_b64)
            if target_emb is None:
                self.failed.emit("no_face")
                return

            self.stage.emit("load")
            records = self.db.search_records("", limit=1_000_000)
            total_images = sum(1 for r in records if r.get("photo_b64")) + \
                           sum(len(r.get("gallery_b64", []) or []) for r in records)
            total_records = max(len(records), 1)

            self.stage.emit("embed")
            matches = []
            images_done = 0
            records_done = 0
            for rec in records:
                if self._stop:
                    return
                best_sim = -1.0
                best_image = None
                vectors = embed_record_vectors(engine, rec)  # شاخص + گالری
                for emb, _key, image_b64 in vectors:
                    if self._stop:
                        return
                    sim = cosine_similarity(target_emb, emb)
                    if sim > best_sim:
                        best_sim = sim
                        best_image = image_b64
                    images_done += 1
                    self.progress.emit(images_done, max(total_images, 1))
                if best_image is not None and best_sim >= self.threshold:
                    matches.append((rec, best_sim, best_image))
                records_done += 1
                self.record_progress.emit(records_done, total_records)

            self.stage.emit("rank")
            matches.sort(key=lambda item: -item[1])

            self.stage.emit("done")
            self.finished_ok.emit(matches, time.perf_counter() - t0, max(total_images, 1))
        except Exception as exc:
            logging.exception("Face search failed")
            self.failed.emit(str(exc))


# --------------------------------------------------------------------- Page
class FaceRecognitionPage(QWidget):
    open_requested = Signal(int)

    def __init__(self, db, lang_provider, parent=None):
        super().__init__(parent)
        self.db = db
        self.get_lang = lang_provider
        self.target_b64 = ""
        self.worker = None
        self._active_key = None
        self._pulse_state = 0
        self.build_ui()
        self.retranslate()

    @property
    def lang(self):
        return self.get_lang()

    def build_ui(self):
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(10)
        self.note = QLabel(); self.note.setObjectName("Muted"); self.note.setWordWrap(True)
        root.addWidget(self.note)

        body = QHBoxLayout(); body.setSpacing(16)
        root.addLayout(body, 1)

        # ================= ستون چپ: تصویر هدف و کنترل‌ها =================
        left = QFrame(); left.setObjectName("Panel"); left.setFixedWidth(360)
        lv = QVBoxLayout(left); lv.setContentsMargins(18, 18, 18, 18); lv.setSpacing(14)

        # قاب اسکن دور تصویر
        scan_holder = QFrame()
        scan_holder.setStyleSheet("background:#060c08;border:1px solid #2b5039;border-radius:16px;")
        holder_layout = QVBoxLayout(scan_holder); holder_layout.setContentsMargins(6, 6, 6, 6)
        self.photo_btn = QToolButton()
        self.photo_btn.setObjectName("Photo")
        self.photo_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.photo_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.photo_btn.setIconSize(QSize(290, 290))
        self.photo_btn.setMinimumSize(300, 320)
        self.photo_btn.clicked.connect(self.choose_image)
        holder_layout.addWidget(self.photo_btn)
        self.scan_overlay = ScanLine(self.photo_btn)
        self.scan_overlay.hide()
        self.hud = HudOverlay(self.photo_btn); self.hud.hide()
        lv.addWidget(scan_holder)

        # آستانه حساسیت
        threshold_row = QHBoxLayout()
        self.threshold_label = QLabel()
        self.threshold_label.setStyleSheet("color:#8fa99a;font-weight:700;")
        self.threshold_combo = QComboBox()
        for value, label in [(0.35, "کم / Low"), (0.45, "متعادل / Balanced"), (0.55, "زیاد / Strict")]:
            self.threshold_combo.addItem(label, value)
        self.threshold_combo.setCurrentIndex(1)
        threshold_row.addWidget(self.threshold_label, 0)
        threshold_row.addWidget(self.threshold_combo, 1)
        lv.addLayout(threshold_row)

        # دکمه جست‌وجو
        self.search_btn = QPushButton(); self.search_btn.setObjectName("Primary")
        self.search_btn.setMinimumHeight(52)
        self.search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.search_btn.clicked.connect(self.start_search)
        lv.addWidget(self.search_btn)

        # پیشرفت تصاویر
        self.progress_label = QLabel()
        self.progress_label.setStyleSheet("color:#8fa99a;font-size:8.5pt;font-family:Consolas;")
        self.progress_label.hide()
        lv.addWidget(self.progress_label)
        self.progress = QProgressBar(); self.progress.setVisible(False); self.progress.setTextVisible(False)
        lv.addWidget(self.progress)

        # آمار
        stats_row = QHBoxLayout()
        self.elapsed_label = QLabel(); self.elapsed_label.setObjectName("Muted")
        self.rate_label = QLabel(); self.rate_label.setObjectName("Muted")
        stats_row.addWidget(self.elapsed_label); stats_row.addStretch(1); stats_row.addWidget(self.rate_label)
        lv.addLayout(stats_row)
        lv.addStretch(1)
        body.addWidget(left)

        # ================= ستون راست: مراحل + نتایج =================
        right = QVBoxLayout(); right.setSpacing(8)

        # پنل مراحل
        stages_panel = QFrame(); stages_panel.setObjectName("Panel")
        sp = QVBoxLayout(stages_panel); sp.setContentsMargins(16, 12, 16, 12); sp.setSpacing(6)
        self.stage_labels = []
        # دو ستونه: ۳ مرحله در هر ردیف
        stages_grid = QGridLayout(); stages_grid.setSpacing(6)
        for i, (key, _) in enumerate(STAGES["fa"]):
            lbl = QLabel(); lbl.setProperty("stageKey", key)
            self.stage_labels.append(lbl)
            stages_grid.addWidget(lbl, i // 3, i % 3)
        sp.addLayout(stages_grid)
        right.addWidget(stages_panel)

        self.matches_title = QLabel(); self.matches_title.setStyleSheet("font-size:13pt;font-weight:900;")
        right.addWidget(self.matches_title)

        self.results_scroll = QScrollArea(); self.results_scroll.setWidgetResizable(True)
        self.results_host = QWidget(); self.results_grid = QGridLayout(self.results_host)
        self.results_grid.setContentsMargins(0, 0, 0, 0); self.results_grid.setSpacing(12)
        self.results_scroll.setWidget(self.results_host)
        right.addWidget(self.results_scroll, 1)
        body.addLayout(right, 1)

        self._pulse_timer = QTimer(self); self._pulse_timer.setInterval(400)
        self._pulse_timer.timeout.connect(self._pulse_active_stage)
        self.reset_stages()

    # ---------- مراحل ----------
    def reset_stages(self):
        labels = dict(STAGES[self.lang])
        for lbl in self.stage_labels:
            k = lbl.property("stageKey")
            lbl.setStyleSheet("color:#6d8878;font-size:10.5pt;padding:3px;font-weight:700;")
            lbl.setText("○  " + labels.get(k, ""))
        self._active_key = None
        self._pulse_timer.stop()

    def set_stage(self, key):
        labels = dict(STAGES[self.lang])
        order = [k for k, _ in STAGES[self.lang]]
        for lbl in self.stage_labels:
            k = lbl.property("stageKey")
            if k == key:
                self._active_key = k
                self._pulse_state = 0
                lbl.setStyleSheet("color:#55e69a;font-size:10.5pt;font-weight:900;padding:3px;")
            elif key in order and k in order and order.index(k) < order.index(key):
                lbl.setStyleSheet("color:#39d982;font-size:10.5pt;font-weight:800;padding:3px;")
                lbl.setText("✔  " + labels.get(k, ""))
            else:
                lbl.setStyleSheet("color:#6d8878;font-size:10.5pt;padding:3px;font-weight:700;")
                lbl.setText("○  " + labels.get(k, ""))
        if key == "done":
            self._pulse_timer.stop()
        else:
            self._pulse_timer.start()

    def _pulse_active_stage(self):
        self._pulse_state = (self._pulse_state + 1) % 4
        dots = ["●○○", "○●○", "○○●"][self._pulse_state]
        for lbl in self.stage_labels:
            if lbl.property("stageKey") == self._active_key:
                text = dict(STAGES[self.lang]).get(self._active_key, "")
                lbl.setText(f"{dots}  {text}")

    # ---------- رفتار صفحه ----------
    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        pix = QPixmap(path)
        if pix.isNull():
            return
        image = pix.toImage().scaled(1200, 1200, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
        arr = QByteArray(); buf = QBuffer(arr); buf.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buf, "JPEG", 90); buf.close()
        self.target_b64 = bytes(arr.toBase64()).decode("ascii")
        self.photo_btn.setIcon(QIcon(pix))
        self.photo_btn.setText(L[self.lang]["change"])

    def start_search(self):
        if not self.target_b64:
            self.choose_image()
            if not self.target_b64:
                return
        if self.worker and self.worker.isRunning():
            return
        self.reset_stages()
        self.clear_results()
        self.search_btn.setEnabled(False)
        self.search_btn.setText(L[self.lang]["searching"])
        self.progress.setVisible(True); self.progress.setValue(0)
        self.progress_label.setVisible(True)
        self.elapsed_label.setText(""); self.rate_label.setText("")
        self.scan_overlay.setGeometry(QRect(self.photo_btn.rect()))
        self.scan_overlay.start()
        self.hud.setGeometry(QRect(self.photo_btn.rect())); self.hud.start()
        self.worker = FaceSearchWorker(self.db, self.target_b64, self.threshold_combo.currentData())
        self.worker.stage.connect(self.set_stage)
        self.worker.progress.connect(self.on_image_progress)
        self.worker.record_progress.connect(lambda d, t: self.progress.setValue(int(d * 100 / max(t, 1))))
        self.worker.finished_ok.connect(self.on_finished)
        self.worker.failed.connect(self.on_failed)
        self.worker.start()

    def on_image_progress(self, done, total):
        self.progress_label.setText(f"{done} / {total} {L[self.lang]['images_scanned']}")

    def clear_results(self):
        while self.results_grid.count():
            item = self.results_grid.takeAt(0); w = item.widget()
            if w: w.deleteLater()

    def on_finished(self, matches, elapsed, total_images):
        self.search_btn.setEnabled(True)
        self.search_btn.setText(L[self.lang]["search"])
        self.progress.setVisible(False)
        self.progress_label.setVisible(False)
        self.scan_overlay.stop()
        self.hud.stop()
        rate = total_images / elapsed if elapsed > 0 else 0
        self.elapsed_label.setText(f"{L[self.lang]['elapsed']}: {elapsed:.2f}s")
        self.rate_label.setText(f"{L[self.lang]['rate']}: {rate:.0f} {L[self.lang]['per_sec']}")
        self.matches_title.setText(f"{L[self.lang]['matches']}  •  {len(matches)} {L[self.lang]['records']}")
        if not matches:
            empty = QLabel(L[self.lang]["no_results"])
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color:#83a994;font-size:14pt;padding:25px;")
            self.results_grid.addWidget(empty, 0, 0, 1, 2)
            return
        columns = 2
        for i, (rec, sim, image_b64) in enumerate(matches[:60]):
            card = MatchCard(rec, sim, i + 1, image_b64, self.lang)
            card.open_requested.connect(self.open_requested.emit)
            self.results_grid.addWidget(card, i // columns, i % columns)
        cards = [self.results_grid.itemAt(k).widget() for k in range(self.results_grid.count())]
        self.glitch = GlitchFlash(self.results_scroll.viewport()); self.glitch.flash()
        stagger_reveal(cards)

    def on_failed(self, message):
        self.search_btn.setEnabled(True)
        self.search_btn.setText(L[self.lang]["search"])
        self.progress.setVisible(False)
        self.progress_label.setVisible(False)
        self.scan_overlay.stop()
        self.hud.stop()
        self._pulse_timer.stop()
        if message == "no_face":
            QMessageBox.warning(self, "", L[self.lang]["no_face"])
        else:
            QMessageBox.critical(self, "", message)

    def retranslate(self):
        lang = self.lang
        self.note.setText(L[lang]["note"])
        self.search_btn.setText(L[lang]["search"])
        self.matches_title.setText(L[lang]["matches"])
        self.threshold_label.setText(L[lang]["threshold"])
        if not self.target_b64:
            self.photo_btn.setIcon(QIcon())
            self.photo_btn.setText(L[lang]["pick"])
        else:
            self.photo_btn.setText(L[lang]["change"])
        self.reset_stages()