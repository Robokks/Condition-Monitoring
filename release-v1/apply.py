"""Integrate V1.0 desktop account and navigation features into the audited baseline."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
def change(file,pairs):
    p=root/file;s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        if s.count(a)!=1:raise RuntimeError(f'{file}: expected one anchor {a[:100]!r}; got {s.count(a)}')
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
(root/'accounts.py').write_bytes((here/'accounts.py').read_bytes())
(root/'tests/test_accounts_v1.py').write_bytes((here/'test_accounts_v1.py').read_bytes())
p=root/'web_desktop.py';s=p.read_text(encoding='utf-8')
a=s.index('    def valid_token(self,token):');b=s.index('    def save(self,c):',a)
s=s[:a]+'''    def valid_token(self,token):
        return self.accounts.principal(token) is not None
    def revoke(self,token):
        with self.lock:self.accounts.revoke(token)
    def login(self,u,p):
        return self.accounts.login(u,p)
'''+s[b:]
p.write_text(s,encoding='utf-8')
change('web_desktop.py',[
 ('from playback import timeline, read_time, parts','from playback import timeline, read_time, parts\nfrom accounts import Accounts'),
 ('self.resources=ResourceMonitor(self)','self.resources=ResourceMonitor(self);self.accounts=Accounts(self,write_json)'),
 ("        if p.path=='/api/config':return self.send(200,{'config':rt.c,'faults':FAULTS})",
 """        if p.path=='/api/config':return self.send(200,{'config':rt.c,'faults':FAULTS,'user':rt.accounts.principal(self.token())})
        principal=rt.accounts.principal(self.token())
        if not principal or principal['must_change']:return self.send(403,{'error':'Change temporary password first'})
        if p.path=='/api/users':
            if not rt.accounts.allowed(self.token(),'users'):return self.send(403,{'error':'Administrator required'})
            with rt.lock:return self.send(200,{'users':rt.accounts.list(),'audit':rt.accounts.history()})"""),
 ("            if p=='/api/logout':\n                if not rt.c['labview_control']['enabled']:rt.stop()",
 """            if p=='/api/password':return self.send(200,{'user':rt.accounts.change_password(self.token(),d)})
            if p=='/api/logout':
                if not rt.c['labview_control']['enabled'] and rt.accounts.allowed(self.token(),'stop'):rt.stop()"""),
 ("            if p=='/api/start':rt.start(d['source'])",
 """            action=p.removeprefix('/api/')
            if not rt.accounts.allowed(self.token(),action):return self.send(403,{'error':'Permission denied'})
            if p=='/api/users':return self.send(200,{'users':rt.accounts.manage(self.token(),d)})
            if p=='/api/start':rt.start(d['source'])"""),
 ("        except Exception as e:self.send(400,{'error':str(e)})",
 """        except PermissionError:self.send(403,{'error':'Permission denied'})
        except Exception as e:self.send(400,{'error':str(e)})""")
])
change('ui/app.js',[
 ('async function enter(){',(here/'accounts_ui.js').read_text(encoding='utf-8')+'\nasync function enter(){'),
 ('cfg=r.config;syncFeatureNav();faults=r.faults;','cfg=r.config;currentUser=r.user;syncFeatureNav();reconcilePage();faults=r.faults;'),
 ('function renderNavigation(){updateMenuToggle();','function renderNavigation(){topNavigation();updateMenuToggle();'),
 ('Object.entries(nav).map(([g,pages])','Object.entries(visibleNav()).map(([g,pages])'),
 ('page=nav[g][0];modelIdx=0','page=visibleNav()[g][0];modelIdx=0'),
 ("function configPage(){if(page==='LabVIEW Test Control')","function configPage(){if(page==='Change Password'){changePasswordPage();return}if(page==='User Management'){usersPage().catch(e=>toast(e.message));return}if(page==='LabVIEW Test Control')"),
 ("$('start').disabled=ext||!!state.running;$('stop').disabled=ext||!state.running;$('source').disabled=ext||!!state.running;","$('start').disabled=!canControl()||ext||!!state.running;$('stop').disabled=!canControl()||ext||!state.running;$('source').disabled=!canControl()||ext||!!state.running;")
])
# Prevent password-change-required users from bypassing navigation through stale async refresh.
change('ui/index.html',[
 ('<button id="logout">','<span id="signed-user" class="subtle"></span><button id="nav-layout">Side menu</button><button id="logout">'),
 ('</header><button id="menu-edge"','</header><nav id="top-nav" aria-label="Top navigation" hidden></nav><button id="menu-edge"'),
 ('Condition Monitoring 0.11.3','Condition Monitoring 1.0.0'),
 ('CM · v0.11.3','CM · v1.0.0')
])
change('launcher.py',[("VERSION='0.11.3'","VERSION='1.0.0'")])
with (root/'ui/style.css').open('a',encoding='utf-8') as f:f.write('''
#top-nav[hidden]{display:none!important}
#app.top-navigation,#app.top-navigation.menu-autohide,#app.top-navigation.menu-collapsed{grid-template-columns:minmax(0,1fr)!important;grid-template-rows:50px 46px minmax(0,1fr) 28px!important}
#app.top-navigation header{grid-row:1;grid-column:1}
#app.top-navigation #top-nav{grid-row:2;grid-column:1;display:flex;align-items:center;gap:8px;padding:5px 12px;border-bottom:1px solid var(--grid);background:var(--card);overflow-x:auto}
#app.top-navigation #floating-menu,#app.top-navigation #menu-edge{display:none!important}
#app.top-navigation main{grid-row:3;grid-column:1;padding:10px 12px}
#app.top-navigation footer{grid-row:4;grid-column:1}
.top-module{flex:0 0 auto;min-width:130px;margin:0!important}
.top-module select{max-width:235px;min-height:32px}
#signed-user{white-space:nowrap;max-width:180px;overflow:hidden;text-overflow:ellipsis}
''')
# Existing side-drawer regression is retained by explicitly selecting its optional layout.
p=root/'tests/browser_smoke.py';s=p.read_text(encoding='utf-8')
anchor="                    page.mouse.move(1100,400);"
if s.count(anchor)!=1:raise RuntimeError('Legacy menu test anchor')
s=s.replace(anchor,"                    page.locator('#nav-layout').click();\n"+anchor,1)
p.write_text(s,encoding='utf-8')
print('V1.0 local RBAC and top navigation applied')
