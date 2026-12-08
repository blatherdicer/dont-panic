"""Inline the image assets into index.html so the app is one self-contained page.
Edit src.html, then run:  python3 tools/build.py"""
import base64, io, struct, wave, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
def uri(p, mime): return f"data:{mime};base64," + base64.b64encode((root / p).read_bytes()).decode()
buf = io.BytesIO()                                   # 0.5 s of 8 kHz silence
with wave.open(buf, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(1); w.setframerate(8000); w.writeframes(b'\x80' * 4000)
silent = "data:audio/wav;base64," + base64.b64encode(buf.getvalue()).decode()
html = (root / 'src.html').read_text()
for k, v in {'__DEVICE__': uri('assets/device.jpg', 'image/jpeg'), '__CAP__': uri('assets/cap.png', 'image/png'),
             '__CAPLIT__': uri('assets/cap_lit.png', 'image/png'), '__SILENT__': silent, '__FONT_STM__': uri('assets/share-tech-mono.woff2', 'font/woff2')}.items():
    assert k in html, k; html = html.replace(k, v)
(root / 'index.html').write_text(html)
print('index.html', len(html) // 1024, 'KB')
