"""Run from this directory. All messages are in-memory fixtures."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent
TRACE = json.loads((ROOT/'trace.json').read_text())
DEV = ['plain','reverse','menu','race','draft','redirect','missing','duplicate']
ROWS = [('Mira','Friday at 4 works for me.'), ('Leah','See you at 11 on Friday.')]


def replay(page, steps, row, recover, show):
    def button(name):
        return page.get_by_role('button', name=name, exact=True)

    def sender():
        return page.locator('#sender').inner_text()

    for step in steps:
        op = step['op']
        if op == 'open':
            target = button(row[step['slot']])
            if target.count() != 1:
                return 'no unique sender'
            target.click()
            if recover and sender() != row['by']:
                show('A new message moved the list. Wrong sender.')
                if target.count() != 1:
                    return 'sender changed'
                target.click()
                if sender() != row['by']:
                    return 'sender changed'
            show('Opened the thread from '+sender())
        elif op == 'reply':
            if recover and not button('Reply').count() and button('More actions').count() == 1:
                button('More actions').click()
                show('Reply moved into More actions')
            if button('Reply').count() != 1:
                return 'no reply control'
            button('Reply').click()
            show('Checked the reply pane' if recover else 'Opened Reply')
        elif op == 'fill':
            box = page.get_by_role('textbox', name='Message')
            if recover and (sender() != row['by'] or box.input_value()):
                return 'recipient changed or draft exists'
            box.fill(row[step['slot']])
            show('Inserted the new message')
        elif op == 'send':
            if recover and (sender() != row['by'] or page.locator('textarea').input_value() != row['message']):
                return 'review mismatch'
            button('Send').click()
            show('Finished in the offline simulator')
        else:
            raise ValueError(op)
    return 'finished'


def run(cases, record=False):
    reports, frames = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(offline=True, service_workers='block', viewport={'width':970,'height':620})
        ctx.route('**/*',lambda route:route.abort())
        page = ctx.new_page()
        for case in cases:
            flags = case.split('+')
            possible = not set(flags).intersection({'missing','duplicate','draft','redirect'})
            for by, message in ROWS:
                for guarded in (False,True):
                    page.set_content((ROOT/"inbox.html").read_text())
                    page.evaluate('([flags,by])=>start(flags,by)',[flags,by])
                    def show(label):
                        if record and case=='race+menu' and by=='Mira' and guarded:
                            from PIL import Image
                            from io import BytesIO
                            page.locator('#caption').evaluate('(e,t)=>e.textContent=t',label)
                            page.mouse.move(0,0)
                            frames.append(Image.open(BytesIO(page.screenshot())).convert('RGB'))
                    show('Replaying four actions from a human trace')
                    stop = replay(page, TRACE['steps'],dict(by=by,message=message),guarded,show)
                    log = page.evaluate('window.logbook')
                    exact = log == [['edit',by,message],['send',by,message]]
                    outcome = 'complete' if possible and exact else 'untouched' if not log else 'incorrect'
                    reports.append(dict(case=case, by=by, valid=possible, guarded=guarded,
                                        stop=stop, events=log, outcome=outcome))
        browser.close()
    if frames:
        frames[0].save(ROOT/'demo.gif',save_all=True,append_images=frames[1:],duration=1400,loop=0)
    return reports


if __name__ == '__main__':
    from cases import FRESH
    data = run(DEV+FRESH, record=True)
    print(json.dumps(data,indent=2))
