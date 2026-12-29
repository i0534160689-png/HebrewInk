import sys, traceback
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap, QTextOption, QFont
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,
    QFileDialog,QPlainTextEdit,QSplitter,QListWidget,QTabWidget,QMessageBox,QProgressBar,QCheckBox)
from engine import Engines,load_image
from export import write_docx
NAME={'mishkefet':'משקפת V1','exp35':'EXP35 Large'}
class Worker(QThread):
    progress=Signal(str); result=Signal(str,str,str); failure=Signal(str); complete=Signal(bool)
    def __init__(self,paths,modes,whole):
        super().__init__(); self.paths=paths; self.modes=modes; self.whole=whole
    def run(self):
        ok=True
        try:
            e=Engines()
            for mode in self.modes:
                self.progress.emit('טוען מודל '+NAME[mode])
                for i,path in enumerate(self.paths):
                    if self.isInterruptionRequested(): return
                    im=load_image(path)
                    txt=e.read(im,mode,self.whole,lambda s:self.progress.emit(f'{NAME[mode]} | תמונה {i+1}/{len(self.paths)} | {s}'),self.isInterruptionRequested)
                    if self.isInterruptionRequested(): return
                    self.result.emit(path,mode,txt)
        except Exception as exc:
            ok=False
            log=Path(__file__).with_name('last-error.txt')
            try: log.write_text(traceback.format_exc(),encoding='utf-8')
            except OSError: pass
            self.failure.emit(str(exc))
        finally: self.complete.emit(ok and not self.isInterruptionRequested())

class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('כתב ברור | זיהוי כתב יד'); self.resize(1180,780)
        self.paths=[]; self.results={}; self.current=None; self.worker=None
        central=QWidget(); self.setCentralWidget(central); layout=QVBoxLayout(central); layout.setContentsMargins(22,18,22,18); layout.setSpacing(12)
        title=QLabel('כתב ברור'); title.setObjectName('title'); layout.addWidget(title)
        subt=QLabel('זיהוי כתב יד בעברית  •  פענוח מקומי ללא שליחת תמונות'); subt.setObjectName('sub'); layout.addWidget(subt)
        bar=QHBoxLayout(); layout.addLayout(bar)
        self.open=QPushButton('פתיחת תמונות'); self.open.clicked.connect(self.pick); bar.addWidget(self.open)
        self.mode=QComboBox(); self.mode.addItems(['משקפת V1 – מהיר יחסית','EXP35 Large – מדויק יחסית','השוואת שני המודלים']); bar.addWidget(self.mode)
        self.whole=QCheckBox('עמוד מלא'); self.whole.setChecked(True); bar.addWidget(self.whole)
        self.start=QPushButton('התחלת פענוח'); self.start.setObjectName('primary'); self.start.clicked.connect(self.recognize); bar.addWidget(self.start)
        self.stop=QPushButton('ביטול'); self.stop.setEnabled(False); self.stop.clicked.connect(self.cancel); bar.addWidget(self.stop); bar.addStretch()
        split=QSplitter(Qt.Orientation.Horizontal); layout.addWidget(split,1)
        right=QWidget(); rv=QVBoxLayout(right); rv.setContentsMargins(0,0,0,0)
        rv.addWidget(QLabel('תמונות מקור')); self.list=QListWidget(); self.list.setMaximumHeight(145); self.list.currentRowChanged.connect(self.select); rv.addWidget(self.list)
        self.preview=QLabel('פתחו תמונה כדי להתחיל'); self.preview.setObjectName('preview'); self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter); self.preview.setMinimumSize(280,240); rv.addWidget(self.preview,1); split.addWidget(right)
        left=QWidget(); lv=QVBoxLayout(left); lv.setContentsMargins(0,0,0,0); lv.addWidget(QLabel('תוצאות — ניתן לערוך ולתקן לפני הייצוא'))
        self.tabs=QTabWidget(); self.edits={}
        for key,label in NAME.items():
            field=QPlainTextEdit(); field.setPlaceholderText('הטקסט המזוהה יופיע כאן'); field.setFont(QFont('Arial',15)); opt=field.document().defaultTextOption(); opt.setTextDirection(Qt.LayoutDirection.RightToLeft); opt.setAlignment(Qt.AlignmentFlag.AlignRight); field.document().setDefaultTextOption(opt); field.textChanged.connect(lambda k=key:self.changed(k)); self.edits[key]=field; self.tabs.addTab(field,label)
        lv.addWidget(self.tabs,1); split.addWidget(left); split.setSizes([470,650])
        bottom=QHBoxLayout(); layout.addLayout(bottom); self.copy=QPushButton('העתקה'); self.copy.clicked.connect(lambda:QApplication.clipboard().setText(self.editor().toPlainText())); bottom.addWidget(self.copy)
        self.word=QPushButton('ייצוא ל־Word'); self.word.clicked.connect(self.export_word); bottom.addWidget(self.word)
        bottom.addStretch(); self.status=QLabel('מוכן'); bottom.addWidget(self.status)
        self.progress=QProgressBar(); self.progress.setRange(0,0); self.progress.hide(); layout.addWidget(self.progress)
        self.setStyleSheet('QMainWindow{background:#f4f7fb} QLabel{color:#22334b;font-size:14px} QLabel#title{font-size:34px;font-weight:700;color:#173d70} QLabel#sub{color:#60748d} QPushButton,QComboBox{padding:10px 15px;border:1px solid #c8d5e4;border-radius:8px;background:white;color:#203e60;font-size:14px} QPushButton#primary{background:#1d65bd;color:white;border:none;font-weight:600} QPushButton:disabled{color:#9aa6b5;background:#ecf0f5} QPlainTextEdit,QListWidget,QLabel#preview{background:white;border:1px solid #d7e1ed;border-radius:9px;padding:8px} QTabWidget::pane{border:1px solid #d7e1ed;background:white} QTabBar::tab{padding:10px 18px} QTabBar::tab:selected{background:#dcecff;color:#21579d}')
    def editor(self): return self.edits[list(NAME)[self.tabs.currentIndex()]]
    def changed(self,key):
        if self.current: self.results[(self.current,key)]=self.edits[key].toPlainText()
    def pick(self):
        files,_=QFileDialog.getOpenFileNames(self,'בחירת תמונות','','תמונות (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp);;כל הקבצים (*)')
        if not files:return
        self.current=None; self.paths=files; self.results={}; self.list.clear(); self.list.addItems([Path(p).name for p in files]); self.list.setCurrentRow(0); self.status.setText(f'נטענו {len(files)} תמונות')
    def select(self,i):
        if i<0 or i>=len(self.paths): return
        self.current=self.paths[i]
        self.refresh_preview()
        for key,field in self.edits.items():
            field.blockSignals(True); field.setPlainText(self.results.get((self.current,key),'')); field.blockSignals(False)
    def refresh_preview(self):
        if self.current:
            pix=QPixmap(self.current)
            if pix.isNull(): self.preview.setText('לא ניתן להציג את התמונה')
            else:self.preview.setPixmap(pix.scaled(max(1,self.preview.width()-20),max(1,self.preview.height()-20),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def resizeEvent(self,event): super().resizeEvent(event); self.refresh_preview() if hasattr(self,'preview') else None
    def recognize(self):
        if not self.paths: QMessageBox.information(self,'בחירת תמונה','יש לפתוח לפחות תמונה אחת.'); return
        modes=[['mishkefet'],['exp35'],['mishkefet','exp35']][self.mode.currentIndex()]
        if any(self.results.get((p,m)) for p in self.paths for m in modes):
            if QMessageBox.question(self,'פענוח מחדש','הפענוח יחליף טקסט קיים במודלים שנבחרו. להמשיך?')!=QMessageBox.StandardButton.Yes:return
        self.tabs.setCurrentIndex(list(NAME).index(modes[0]))
        self.worker=Worker(self.paths[:],modes,self.whole.isChecked()); self.worker.progress.connect(self.status.setText); self.worker.result.connect(self.receive); self.worker.failure.connect(lambda s:QMessageBox.critical(self,'שגיאת פענוח',s)); self.worker.complete.connect(self.done); self.worker.finished.connect(self.thread_finished)
        for item in (self.open,self.start,self.mode,self.whole):item.setEnabled(False)
        self.stop.setEnabled(True); self.progress.show(); self.worker.start()
    def receive(self,path,key,txt):
        self.results[(path,key)]=txt
        if path==self.current:
            f=self.edits[key]; f.blockSignals(True); f.setPlainText(txt); f.blockSignals(False)
    def cancel(self):
        if self.worker:self.worker.requestInterruption(); self.status.setText('מבטל לאחר השורה הנוכחית…')
    def done(self,ok):
        self.status.setText('הפענוח הושלם' if ok else 'הפענוח הופסק או נכשל')
    def thread_finished(self):
        for item in (self.open,self.start,self.mode,self.whole):item.setEnabled(True)
        self.stop.setEnabled(False); self.progress.hide(); self.worker=None
    def export_word(self):
        key=list(NAME)[self.tabs.currentIndex()]
        sections=[(Path(p).name if len(self.paths)>1 else '',self.results.get((p,key),'')) for p in self.paths if self.results.get((p,key),'').strip()]
        if not sections: QMessageBox.information(self,'אין טקסט','יש לפענח או להזין טקסט לפני הייצוא.'); return
        path,_=QFileDialog.getSaveFileName(self,'שמירה למסמך Word','תמלול.docx','Word (*.docx)')
        if not path:return
        if not path.lower().endswith('.docx'):path+='.docx'
        try:write_docx(path,sections); self.status.setText('מסמך Word נשמר בהצלחה')
        except Exception as e:QMessageBox.critical(self,'שגיאת שמירה',str(e))
    def closeEvent(self,event):
        if self.worker and self.worker.isRunning(): self.cancel(); QMessageBox.information(self,'ממתין לביטול','יש להמתין לסיום השורה הנוכחית לפני סגירה.'); event.ignore()
        else:event.accept()
if __name__=='__main__':
    app=QApplication(sys.argv); app.setLayoutDirection(Qt.LayoutDirection.RightToLeft); w=Window(); w.show(); sys.exit(app.exec())
