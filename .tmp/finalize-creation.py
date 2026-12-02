from pathlib import Path
p=Path('web/src/ui.js');s=p.read_text(encoding='utf-8').replace("this.refreshCreation();return;}if(action==='quit')", "this.refreshCreation();this.overlay.querySelector('[name=nickname]')?.focus({preventScroll:true});return;}if(action==='quit')");p.write_text(s,encoding='utf-8')
p=Path('web/src/main.js');s=p.read_text(encoding='utf-8').replace("import {defaults,nickname,appearance,transact}","import {nickname,appearance,transact}");p.write_text(s,encoding='utf-8')
p=Path('web/package.json');s=p.read_text(encoding='utf-8').replace('"test:browser":"node tests/browser.mjs"','"test:browser":"node tests/browser.mjs","test:creation":"node tests/creation-check.mjs"');p.write_text(s,encoding='utf-8')
