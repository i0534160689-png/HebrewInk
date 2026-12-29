"""Local inference adapter. Original model implementations are obtained at setup."""
import os, sys, time, gc
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
ROOT=Path(__file__).resolve().parent
MODELS=ROOT/'engine'
from PIL import Image, ImageOps

def load_image(path):
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert('RGB')

class Engines:
    def __init__(self, root=MODELS):
        self.root=Path(root); self.m=None; self.e=None
        sys.path.insert(0,str(self.root/'mishkefet'))
        sys.path.insert(0,str(self.root/'exp35'))
        import torch
        torch.set_num_threads(max(1,min(4,os.cpu_count() or 1)))
    def crops(self,image,whole):
        if not whole: return [image]
        # For ordinary single-column pages, retain whole horizontal text rows.
        # Mishkefet's component segmenter is the fallback for dense/skewed pages.
        from hebocr.page.segment import segment_page, binarize, estimate_skew
        import numpy as np
        import cv2
        binary,scale=binarize(image)
        angle=estimate_skew(binary)
        work=image.rotate(angle, resample=Image.Resampling.BICUBIC, fillcolor=(255,255,255)) if abs(angle)>.5 else image
        if work is not image: binary,scale=binarize(work)
        h,w=binary.shape
        rules=cv2.morphologyEx(binary,cv2.MORPH_OPEN,np.ones((1,max(12,int(w*.65))),np.uint8))
        ink=cv2.subtract(binary,rules)
        n,labels,stats,_=cv2.connectedComponentsWithStats(ink)
        heights=[int(b[3]) for b in stats[1:] if b[4]>=10 and b[3]>=4 and b[2]<w*.4]
        glyph=float(np.median(heights)) if heights else max(6,h/45)
        row=(ink>0).sum(axis=1)
        occupied=np.flatnonzero(row>=max(2,w*.002,float(row.max())*.025))
        spans=[]
        for y in occupied:
            if spans and y-spans[-1][1]<=max(2,int(glyph*.33)): spans[-1][1]=int(y)+1
            else: spans.append([int(y),int(y)+1])
        spans=[(a,b) for a,b in spans if b-a>=max(3,glyph*.35)]
        crops=[]
        for a,b in spans:
            xs=np.flatnonzero((ink[a:b]>0).sum(axis=0)>0)
            if not len(xs): continue
            pad=max(3,int(glyph*.18))
            r=(max(0,int(xs[0])-pad),max(0,a-pad),min(w,int(xs[-1])+1+pad),min(h,b+pad))
            crops.append(work.crop(tuple(round(v/scale) for v in r)))
        if crops and len(crops)<=100 and all((b-a)<=max(8,glyph*4) for a,b in spans):
            return crops
        crops,_,_=segment_page(image)
        return crops
    def mish(self):
        if self.m is None:
            from hebocr.recognize import Recognizer
            from hebocr.lm import CharNGramLM
            from hebocr.wordlm import WordUnigramLM
            p=self.root/'mishkefet'
            self.m=Recognizer(p/'mishkefet-v1.pt',device='cpu',lm=CharNGramLM.load(p/'hebrew_char6.pkl'),
                lm_weight=.4,beam_width=12,tta=3,word_lm=WordUnigramLM.load(p/'hebrew_words.pkl'),word_weight=.2)
        return self.m
    def exp(self):
        if self.e is None:
            from hebrew_line_ocr import HebrewLineOCR
            p=self.root/'exp35'
            if not (p/'model.safetensors').is_file(): raise FileNotFoundError('exp35 model files missing')
            self.e=HebrewLineOCR.from_pretrained(str(p),device='cpu')
        return self.e
    def read(self,image,mode,whole=True,notify=lambda x:None,cancel=lambda:False):
        if cancel(): return ''
        crops=self.crops(image,whole)
        if not crops: raise ValueError('לא זוהו שורות בתמונה. נסו לחתוך שורה אחת ולבחור מצב שורה.')
        if mode=='exp35':
            self.m=None; gc.collect(); model=self.exp()
        else:
            self.e=None; gc.collect(); model=self.mish()
        output=[]
        for i,crop in enumerate(crops):
            if cancel(): return ''
            notify(f'שורה {i+1} מתוך {len(crops)}')
            if mode=='exp35': value=model.read([crop],batch_size=1)[0]
            elif whole: value=model.read([crop],batch_size=1)[0]
            else: value=model.read_tta([crop],batch_size=1)[0]
            output.append(value)
        return '\n'.join(output)
