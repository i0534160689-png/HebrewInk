"""Smoke test for the prepared Windows runtime; not an accuracy benchmark."""
import os,sys,tempfile,re
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree
sys.stdout.reconfigure(encoding='utf-8',errors='backslashreplace')
sys.stderr.reconfigure(encoding='utf-8',errors='backslashreplace')
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
from PySide6.QtWidgets import QApplication
from app import Window
from engine import Engines,load_image
from export import write_docx
application=QApplication([])
window=Window()
window.show()
application.processEvents()
assert window.windowTitle()
im=load_image(Path(__file__).resolve().with_name('smoke_test.png'))
engines=Engines(root/'engine')
results={}
for mode in ('mishkefet','exp35'):
    text=engines.read(im,mode,False)
    print(mode,repr(text),flush=True)
    assert re.search(r'[א-ת]',text),f'{mode} returned no Hebrew text'
    results[mode]=text
with tempfile.TemporaryDirectory() as directory:
    path=Path(directory)/'test.docx'
    write_docx(path,list(results.items()))
    with ZipFile(path) as z:
        assert z.testzip() is None
        document=z.read('word/document.xml')
        ElementTree.fromstring(document)
        assert b'w:bidi' in document
window.close()
print('Windows offline OCR, GUI, and Word smoke tests passed.',flush=True)
