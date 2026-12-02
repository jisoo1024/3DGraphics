from pathlib import Path
p=Path('web/tests/browser.mjs');s=p.read_text(encoding='utf-8').replace("await p.locator('[name=hair]').selectOption('silver');await p.locator('[name=top]').selectOption('rose');await p.getByRole('button',{name:'모험가 만들기'}).click();await p.getByRole('button',{name:'싱글플레이 시작'}).click();", "await p.getByRole('button',{name:'헤어스타일 다음',exact:true}).click();await p.getByRole('button',{name:'상의 다음',exact:true}).click();await p.getByRole('button',{name:'상의 다음',exact:true}).click();await p.getByRole('button',{name:'캐릭터 생성',exact:true}).click();")
p.write_text(s,encoding='utf-8')
p=Path('web/src/assets.js');s=p.read_text(encoding='utf-8').replace("if(m.name==='Forest_brown_dark'&&o.name.startsWith('Player_Leg'))m.color.set(look.shoes==='blue'?'#405e88':'#62432c');", "if(m.name==='Forest_brown_dark'&&o.name.startsWith('Player_Leg')&&['brown','blue'].includes(look.shoes))m.color.set(look.shoes==='blue'?'#405e88':'#62432c');")
p.write_text(s,encoding='utf-8')
