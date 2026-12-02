"""Exercise the actual explorer on the Pages runner, independently of Atlas."""
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = """
<script>
document.addEventListener('DOMContentLoaded',()=>{
  document.querySelector('#inspect-weights').click();
  for(const mode of ['flat','layered']){
    document.querySelector('[data-layout='+mode+']').click();
    for(const parent of ['#inspector','#record-pair']){
      const p = document.querySelector(parent+' .source-plate');
      for(const text of ['0.7','0.9','inter_layer_edges-10','inter_layer_edges-15','scale unknown']){
        if(!p || !p.textContent.includes(text))throw Error(mode+' '+text);
      }
      if(p.scrollWidth>p.clientWidth+1)throw Error('Overflow in '+parent);
    }
  }
  document.body.dataset.plateCheck='pass';
});
</script>
"""


class ConnectionPlate(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('GITHUB_ACTIONS'), 'Needs runner Chrome')
    def test_conflicting_rows_survive_layout_switch(self):
        subprocess.run([sys.executable, str(ROOT/'build_site.py')], cwd=ROOT, check=True)
        site = ROOT/'_site'
        page = (site/'essai-01/index.html').read_text()
        page = re.sub('<script [^>]*src="https:[^"]+"[^>]*></script>', '', page)
        page = page.replace('</body>', SCRIPT+'</body>')
        probe = site/'essai-01/plate-test.html'
        probe.write_text(page)
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(site)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for width in [600, 1366]:
                with tempfile.TemporaryDirectory() as profile:
                    result = subprocess.run([
                        'google-chrome','--headless','--no-sandbox','--disable-gpu',
                        '--user-data-dir='+profile,'--window-size='+str(width)+',800',
                        '--virtual-time-budget=1000','--dump-dom',
                        f'http://127.0.0.1:{server.server_port}/essai-01/plate-test.html'
                    ], capture_output=True, text=True, timeout=30, check=True)
                    self.assertTrue('data-plate-check="pass"' in result.stdout)
        finally:
            server.shutdown()
            server.server_close()
            probe.unlink(missing_ok=True)

