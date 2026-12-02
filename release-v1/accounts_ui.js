let currentUser={username:'',role:'Viewer',must_change:false};
const isEngineer=()=>['Administrator','Engineer'].includes(currentUser.role)&&!currentUser.must_change;
const canControl=()=>['Administrator','Engineer','Operator'].includes(currentUser.role)&&!currentUser.must_change;
let topMode=localStorage.getItem('cm-navigation')!=='side';
function visibleNav(){
 if(currentUser.must_change)return {'Configuration':['Change Password']};
 const n={...nav};
 n.Configuration=isEngineer()?[...nav.Configuration,'Change Password']:['System Monitor','Change Password'];
 if(currentUser.role==='Administrator')n.Configuration.push('User Management');
 return n;
}
function applyNavigationMode(){
 $('app').classList.toggle('top-navigation',topMode);
 $('top-nav').hidden=!topMode;
 $('nav-layout').textContent=topMode?'Side menu':'Top menu';
}
function topNavigation(){
 applyNavigationMode();
 const n=visibleNav();
 const bar=$('top-nav');
 bar.replaceChildren();
 for(const [g,pages] of Object.entries(n)){
  const label=document.createElement('label');label.className='top-module';
  const select=document.createElement('select');select.setAttribute('aria-label',g);
  select.append(new Option(g,''));
  for(const p of pages)select.append(new Option(p,p));
  select.value=g===group?page:'';
  select.onchange=()=>{if(!select.value)return;group=g;page=select.value;expandedGroup=g;modelIdx=0;selectedFeature=null;render()};
  label.append(select);bar.append(label);
 }
}
function reconcilePage(){
 const n=visibleNav();
 if(!n[group]?.includes(page)){group=Object.keys(n)[0];page=n[group][0];expandedGroup=group}
 $('signed-user').textContent=currentUser.username+' · '+currentUser.role;
}
function changePasswordPage(){
 $('main').innerHTML=pagehead('Change password',currentUser.must_change?'Change your temporary password before using monitoring.':'Manage your local account password')+
 panel('Password','<div class="panelbody formgrid">'+field('old-password','Current password','','password')+field('new-password','New password','','password')+field('confirm-password','Confirm new password','','password')+'<div class="form-actions">'+btn('change-password-save','Change password','primary')+'</div></div>');
 on('change-password-save','click',()=>action(async()=>{
 const next=$('new-password').value;if(next!==$('confirm-password').value)throw Error('Passwords do not match');
 const r=await api('password',{old_password:$('old-password').value,new_password:next});
 currentUser=r.user;toast('Password changed');reconcilePage();render();
 }));
}
async function usersPage(){
 $('main').innerHTML=pagehead('User management','Administrator · local accounts and permissions')+
 panel('Accounts','<div class="panelbody formgrid">'+field('account-name','Username','')+sel('account-role','Role',['Administrator','Engineer','Operator','Viewer'],'Operator')+field('account-password','Temporary password','','password')+check('account-enabled','Account enabled',true)+'<div class="full row">'+btn('account-create','Create user','primary')+btn('account-update','Save role/status')+btn('account-reset','Reset password')+btn('account-delete','Delete user')+'</div><div class="full" id="account-table"></div></div>')+
 panel('Audit history','<div id="account-audit" class="panelbody"></div>');
 const refresh=async()=>{const r=await api('users');if(page!=='User Management'||!$('account-table'))return;
 $('account-table').innerHTML=table(['Username','Role','Enabled','Password change required'],r.users.map(u=>[u.username,u.role,u.enabled?'Yes':'No',u.must_change?'Yes':'No']));
 $('account-table').querySelectorAll('tbody tr').forEach((tr,i)=>tr.onclick=()=>{const u=r.users[i];$('account-name').value=u.username;$('account-role').value=u.role;$('account-enabled').checked=u.enabled;$('account-password').value=''});
 $('account-audit').innerHTML=table(['Time','Actor','Action','Target'],r.audit.slice().reverse().map(a=>[new Date(a.timestamp*1000).toLocaleString(),a.actor,a.event,a.target]))};
 for(const operation of ['create','update','reset','delete'])on('account-'+operation,'click',()=>action(async()=>{
 const username=$('account-name').value;if(operation==='delete'&&!confirm('Delete local account '+username+'?'))return;
 await api('users',{action:operation,username,role:$('account-role').value,password:$('account-password').value,enabled:$('account-enabled').checked});
 $('account-password').value='';await refresh();toast('Account updated');
 }));
 await refresh();
}
on('nav-layout','click',()=>{topMode=!topMode;localStorage.setItem('cm-navigation',topMode?'top':'side');render()});
