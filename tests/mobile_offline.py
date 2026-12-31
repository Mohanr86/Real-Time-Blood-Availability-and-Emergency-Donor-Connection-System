"""Exercise the APK's bundled offline UI, served on localhost:3190."""
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path('/workspace/shared/downloads/LifeLink-v2-screenshots')
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)
    errors=[]
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto('http://127.0.0.1:3190/demo.html')
    def role(r):
        page.get_by_role('button', name='Switch role', exact=True).click()
        page.locator(f'[data-role="{r}"]').click()
    def activity():
        page.locator('#nav [data-go="activity"]').click()
    for r in ['patient','donor','hospital','bank','admin']:
        role(r)
        assert page.locator('h1').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{r}.png'),full_page=True)
        page.locator('#nav [data-go="profile"]').click()
        assert page.get_by_role('heading',name='My profile',exact=True).is_visible()
    role('patient')
    page.get_by_role('button',name='Request blood',exact=True).click()
    page.get_by_role('button',name='Submit emergency request',exact=True).click()
    assert page.locator('.badge').inner_text()=='Submitted'
    role('hospital'); activity()
    page.get_by_role('button',name='Verify emergency request').click()
    role('bank'); activity()
    page.get_by_role('button',name='Invite matching donor').click()
    role('donor'); activity()
    page.screenshot(path=str(out/'donor-request.png'),full_page=True)
    page.get_by_role('button',name='Decline',exact=True).click()
    role('bank'); activity()
    page.get_by_role('button',name='Invite matching donor').click()
    role('donor'); activity()
    page.get_by_role('button',name='Accept',exact=True).click()
    role('bank'); activity()
    for label in ['Record screening','Record collection','Record testing','Record processing','Clear unit','Reserve unit','Issue to hospital']:
        page.get_by_role('button',name=label,exact=True).click()
    role('hospital'); activity()
    page.get_by_role('button',name='Confirm receipt').click()
    assert page.locator('.badge').inner_text()=='Fulfilled'
    page.screenshot(path=str(out/'fulfilled-request.png'),full_page=True)
    page.reload(); activity()
    assert page.locator('.badge').inner_text()=='Fulfilled'
    role('admin'); activity()
    page.get_by_role('button',name='Approve sample account').click()
    assert page.get_by_role('button',name='Account approved').is_disabled()
    role('donor')
    page.locator('#nav [data-go="profile"]').click()
    page.get_by_label('Available for invitations').uncheck()
    page.get_by_label('Blood group',exact=True).select_option('A+')
    page.reload()
    page.locator('#nav [data-go="profile"]').click()
    assert not page.get_by_label('Available for invitations').is_checked()
    assert page.get_by_label('Blood group',exact=True).input_value()=='A+'
    page.screenshot(path=str(out/'profile.png'),full_page=True)
    page.get_by_role('button',name='Toggle dark mode',exact=True).click()
    assert 'dark' in page.locator('body').get_attribute('class')
    page.screenshot(path=str(out/'dark-profile.png'),full_page=True)
    for width in [320,390,768]:
        page.set_viewport_size({'width':width,'height':844})
        for dest in ['home','find','activity','profile']:
            page.locator(f'#nav [data-go="{dest}"]').click()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,dest)
    assert not errors,errors
    print('PASS: five dashboards, full workflow, decline/reinvite, persistence, profile, theme, 320–768px layouts')
    browser.close()
