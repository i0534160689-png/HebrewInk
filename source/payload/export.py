"""Write native Word OOXML with Hebrew RTL paragraphs, without Word or dependencies."""
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
from pathlib import Path
import re, os, tempfile
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def safe(s):
    return escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]','',str(s)))
def para(s,bold=False):
    return '<w:p><w:pPr><w:bidi/><w:jc w:val="right"/></w:pPr><w:r><w:rPr><w:rtl/>'+('<w:b/><w:bCs/>' if bold else '')+'</w:rPr><w:t xml:space="preserve">'+safe(s)+'</w:t></w:r></w:p>'
def write_docx(path,sections):
    body=[]
    for i,(heading,text) in enumerate(sections):
        if i: body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        if heading: body.append(para(heading,True))
        body.extend(para(line) for line in text.split('\n'))
    doc='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="'+W+'"><w:body>'+''.join(body)+'<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/><w:bidi/></w:sectPr></w:body></w:document>'
    path=Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent,suffix='.tmp',delete=False) as stream: tmp=Path(stream.name)
    try:
        with ZipFile(tmp,'w',ZIP_DEFLATED) as z:
            z.writestr('[Content_Types].xml','<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            z.writestr('_rels/.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
            z.writestr('word/document.xml',doc)
        os.replace(tmp,path)
    finally: tmp.unlink(missing_ok=True)
