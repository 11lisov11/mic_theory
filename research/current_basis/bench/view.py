from pathlib import Path
import sys,webbrowser
p=Path(__file__).resolve().parent
dst=p/'MIC_lab.html'
dst.write_text((p/'view.tpl').read_text(encoding='utf8').replace('__DATA__',(p/'results/sweep.json').read_text()),encoding='utf8')
if '--open' in sys.argv:webbrowser.open(dst.as_uri())
