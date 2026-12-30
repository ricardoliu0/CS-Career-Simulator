"""Offline hosted UI checks. Node runs the translation code without a browser."""
import json, os, secrets, subprocess
from pathlib import Path
def main():
    os.environ['SAVE_SECRET']=secrets.token_hex(32)
    import cloud215
    from custom223 import fields
    root=Path(__file__).resolve().parent
    logs=json.loads((root/'changelog.json').read_text(encoding='utf8'))
    for entry in logs:
        assert all(len(entry[k])==len(entry['zh'])>0 for k in ('tw','en','ja'))
    html=cloud215.HTML.decode()
    assert '/*CHANGES228*/' not in html and '日本語' in html
    js=html.split('<script>')[-1].split('</script>')[0]
    subprocess.run(['node','--check'],input=js,text=True,check=True)
    test=js[js.index('const traditional='):js.index('const notice=$')]+js[js.index('function tr(v)'):js.index('const originals=')]
    test+='\nconst countries='+json.dumps(fields['国籍'])+';\n'
    test+="""
const assert=require('node:assert/strict');
let language='ja';
assert.equal(Object.keys(locales225).length,4);
for(const key of [...Object.keys(english),...countries])assert.ok(ja241[key],key);
assert.equal(tr('主狙'),'メインAWP');
assert.equal(tr('2026 年退役，30 岁'),'2026年に引退（30歳）');
assert.equal(tr('从 S2 开始'),'S2から出場');
assert.equal(tr('第 3 图'),'マップ3');
assert.equal(feedback241.length,16);
assert.equal(tr('Rookie'),'Rookie');
language='zh';assert.equal(tr('主狙'),'主狙');
language='tw';assert.equal(tr('战术'),'戰術');
language='en';assert.ok(tr('主狙').includes('AWP'));
"""
    subprocess.run(['node'],input=test,text=True,check=True)
    print('V24.1 hosted UI, four locales, region names and changelog OK')
if __name__=='__main__':main()
