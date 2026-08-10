(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  if(root&&root.document)api.initialize(root.document,root);
})(typeof window!=='undefined'?window:null,function(){
  'use strict';
  const ACTIONS={
    checklist:[['approve','Approve'],['change','Change'],['defer','Defer']],
    'hld-change':[['approve','Approve'],['change','Revise'],['defer','Out of scope']],
    diagnosis:[['approve','Accept evidence'],['change','Needs verification'],['defer','Exclude']],
    status:[['approve','Acknowledge'],['change','Update'],['defer','Defer']],
    meeting:[['approve','Confirm'],['change','Correct'],['defer','Follow up']],
    options:[['approve','Approve'],['change','Change'],['defer','Defer']],
    'section-review':[['approve','Approve'],['change','Change'],['defer','Defer']]
  };

  function decodePayload(value){
    const bytes=Uint8Array.from(atob(value.trim()),character=>character.charCodeAt(0));
    return JSON.parse(new TextDecoder().decode(bytes));
  }
  function hash(value){let result=2166136261;for(let index=0;index<value.length;index++){result^=value.charCodeAt(index);result=Math.imul(result,16777619)}return(result>>>0).toString(36)}
  function itemMatchesFilter(item,filter){const changed=item.revision_state==='changed'||item.revision_state==='new';return filter==='changed'?changed:filter==='unchanged'?!changed:true}
  function storageKey(document){const origin=document.origin||{};return'subrat.plan-artifact.v2:'+hash([origin.project||'',document.source_name||'',document.revision||'',document.title||''].join('\u001f'))}
  function knownIds(document){return new Set(document.groups.flatMap(group=>group.items.map(item=>item.id)))}
  function normalizeState(value,document){
    const ids=knownIds(document),decisions={},notes={},verify={};
    if(!value||value.schema_version!==2)return null;
    Object.entries(value.decisions||{}).forEach(([id,decision])=>{if(ids.has(id)&&['approve','change','defer'].includes(decision))decisions[id]=decision});
    Object.entries(value.notes||{}).forEach(([id,note])=>{if(ids.has(id)&&typeof note==='string')notes[id]=note.slice(0,10000)});
    Object.entries(value.verify||{}).forEach(([id,note])=>{if(ids.has(id)&&typeof note==='string')verify[id]=note.slice(0,10000)});
    return{schema_version:2,decisions,notes,verify,feedback:typeof value.feedback==='string'?value.feedback.slice(0,100000):'',dirty:Boolean(value.dirty),stale:Boolean(value.stale)}
  }
  function feedbackText(document,state){
    const items=document.groups.flatMap(group=>group.items),revision=items.filter(item=>item.revision_state==='changed'||item.revision_state==='new');
    const exceptions=items.filter(item=>(state.decisions[item.id]||'approve')!=='approve');
    const verified=items.filter(item=>((state.verify||{})[item.id]||'').trim());
    const origin=document.origin||{},revisionLabel=document.revision?` revision ${document.revision}`:'';
    const lines=[`Review ${document.source_name}${revisionLabel}.`,'',`Document mode: ${document.mode_label}.`,`ID provenance: ${document.id_provenance}.`];
    if(revision.length){lines.push('','Source revision state:',...revision.map(item=>`- ${item.revision_state==='new'?'New':'Changed'} ${item.id} — ${item.title}.`))}
    lines.push('','Current review decisions:');
    if(!exceptions.length)lines.push(`- Approve all ${items.length} review points as represented.`);
    else exceptions.forEach(item=>{const decision=state.decisions[item.id],verb=decision==='change'?'Change':'Defer',note=(state.notes[item.id]||'').trim();lines.push(`- ${verb} ${item.id} — ${item.title}.${decision==='change'&&note?' '+note:''}`)});
    if(verified.length){lines.push('','Verification for done-ness:',...verified.map(item=>`- ${item.id} — ${state.verify[item.id].trim()}`))}
    if(!document.ids_are_source_authored)lines.push('','Do not treat generated artifact review IDs as identifiers authored in the source document.');
    lines.push('','Preserve the source document and stable source IDs. Do not begin implementation until explicitly requested.');
    if(origin.thread_title)lines.push('','Originating thread:',`“${origin.thread_title}”`);
    return lines.join('\n')
  }
  function create(doc,tag,className,text){const node=doc.createElement(tag);if(className)node.className=className;if(text!==undefined)node.textContent=text;return node}
  function safeLoad(view,key,document){try{return normalizeState(JSON.parse(view.localStorage.getItem(key)||'null'),document)}catch(_){return null}}
  function safeSave(view,key,state){try{view.localStorage.setItem(key,JSON.stringify(state));return true}catch(_){return false}}
  function safeRemove(view,key){try{view.localStorage.removeItem(key);return true}catch(_){return false}}
  async function copyText(view,textarea){
    try{if(view.navigator&&view.navigator.clipboard&&view.navigator.clipboard.writeText){await view.navigator.clipboard.writeText(textarea.value);return true}}catch(_){}
    textarea.focus();textarea.select();
    try{return Boolean(view.document.execCommand('copy'))}catch(_){return false}
  }
  function initialize(doc,view){
    const payload=doc.querySelector('#plan-data');if(!payload)return;
    const documentData=decodePayload(payload.textContent),items=documentData.groups.flatMap(group=>group.items),key=storageKey(documentData);
    let activeFilter='all';
    const restored=safeLoad(view,key,documentData),state=restored||{schema_version:2,decisions:{},notes:{},verify:{},feedback:'',dirty:false,stale:false};
    if(!state.verify)state.verify={};
    items.forEach(item=>{if(!state.decisions[item.id])state.decisions[item.id]='approve';if(state.notes[item.id]===undefined)state.notes[item.id]='';if(state.verify[item.id]===undefined)state.verify[item.id]=''});
    const feedback=doc.querySelector('#feedback'),status=doc.querySelector('#status'),staleBanner=doc.querySelector('#stale-banner');
    function persist(){state.feedback=feedback.value;safeSave(view,key,state)}
    function setStatus(message,error){status.textContent=message;status.classList.toggle('error',Boolean(error))}
    function updateCount(){const totals={approve:0,change:0,defer:0};items.forEach(item=>totals[state.decisions[item.id]]++);const shown=items.filter(item=>itemMatchesFilter(item,activeFilter)).length,prefix=activeFilter==='all'?`${items.length} items`:`${shown}/${items.length} shown`;doc.querySelector('#review-count').textContent=`${prefix} · ${totals.approve} approved · ${totals.change} change · ${totals.defer} defer`}
    function markStructuredChange(){if(state.dirty){state.stale=true;staleBanner.hidden=false}else{feedback.value=feedbackText(documentData,state);state.feedback=feedback.value}persist()}
    function revisionMarker(item){const slot=create(doc,'span','marker-slot');if(item.revision_state!=='changed'&&item.revision_state!=='new')return slot;const label=item.revision_state==='new'?'New in this revision':'Changed in this revision',marker=create(doc,'span','revision-marker '+item.revision_state,item.revision_state==='new'?'+':'✎');marker.setAttribute('role','img');marker.setAttribute('aria-label',label);slot.append(marker);return slot}
    function drawPlan(focusNoteId){
      const root=doc.querySelector('#plan');root.replaceChildren();
      documentData.groups.forEach(group=>{
        const visibleItems=group.items.filter(item=>itemMatchesFilter(item,activeFilter));if(!visibleItems.length)return;
        const section=create(doc,'section','group'),heading=create(doc,'div','group-head'),changed=visibleItems.some(item=>item.revision_state==='changed'||item.revision_state==='new');
        const groupSlot=create(doc,'span','marker-slot');if(changed){const marker=create(doc,'span','revision-marker changed','✎');marker.setAttribute('role','img');marker.setAttribute('aria-label','Group contains changed or new items');groupSlot.append(marker)}
        heading.append(groupSlot,create(doc,'span','item-id',group.id),create(doc,'span','group-title',group.title));section.append(heading);
        visibleItems.forEach(item=>{
          const row=create(doc,'div','item');row.dataset.decision=state.decisions[item.id];row.append(revisionMarker(item),create(doc,'span','item-id',item.id));
          const title=create(doc,'span','item-title',item.title);if(item.detail)title.append(create(doc,'small','item-detail',item.detail));if(item.source_status)title.append(create(doc,'small','source-status','Source: '+item.source_status));row.append(title);
          const actions=create(doc,'div','decision-group');actions.setAttribute('role','group');actions.setAttribute('aria-label','Review decision for '+item.id);
          (ACTIONS[documentData.mode]||ACTIONS['section-review']).forEach(([value,label])=>{const button=create(doc,'button','decision',label);button.type='button';button.setAttribute('aria-pressed',String(state.decisions[item.id]===value));button.onclick=()=>{state.decisions[item.id]=value;drawPlan(value==='change'?item.id:null);updateCount();markStructuredChange()};actions.append(button)});row.append(actions);
          const noteWrap=create(doc,'div','change-note-wrap'),label=create(doc,'label','',`Requested change for ${item.id}`),note=create(doc,'textarea','change-note');const noteId='note-'+hash(item.id);label.htmlFor=noteId;note.id=noteId;note.value=state.notes[item.id];note.oninput=()=>{state.notes[item.id]=note.value;note.classList.remove('invalid');markStructuredChange()};noteWrap.append(label,note);row.append(noteWrap);
          const verifyWrap=create(doc,'div','verify-wrap'),verifyLabel=create(doc,'label','',`Verification for ${item.id}`),verifyInput=create(doc,'input','verify-input');const verifyId='verify-'+hash(item.id);verifyLabel.htmlFor=verifyId;verifyInput.id=verifyId;verifyInput.type='text';verifyInput.placeholder='How to confirm this is done';verifyInput.value=state.verify[item.id];verifyInput.oninput=()=>{state.verify[item.id]=verifyInput.value;markStructuredChange()};verifyWrap.append(verifyLabel,verifyInput);row.append(verifyWrap);
          section.append(row);
          if(focusNoteId===item.id)view.setTimeout(()=>note.focus(),0)
        });root.append(section)
      })
    }
    function metaRow(label,value){const row=create(doc,'div','meta-row');row.append(create(doc,'span','',label),create(doc,'b','',value||'Unavailable'));return row}
    function drawOrigin(){const root=doc.querySelector('#origin'),origin=documentData.origin||{};root.replaceChildren(create(doc,'div','kicker','Source document'),create(doc,'div','source-file',documentData.source_name));const meta=create(doc,'div','meta');meta.append(metaRow('PROJECT',origin.project),metaRow('AGENT',origin.agent),metaRow('MODE',documentData.mode_label),metaRow('ITEMS',String(items.length)));root.append(meta);if(!documentData.ids_are_source_authored)root.append(create(doc,'div','id-warning',documentData.id_provenance+'. These references remain artifact-local unless the source adopts stable IDs.'));const visible=items.filter(item=>item.revision_state==='changed'||item.revision_state==='new');if(visible.length){const legend=create(doc,'div','legend'),title=create(doc,'div','kicker','Revision markers');legend.append(title);[['changed','✎','Changed since previous revision'],['new','+','New in this revision']].forEach(([kind,symbol,label])=>{if(!visible.some(item=>item.revision_state===kind))return;const row=create(doc,'div','legend-row'),marker=create(doc,'span','revision-marker '+kind,symbol);marker.setAttribute('aria-hidden','true');row.append(marker,create(doc,'span','',label));legend.append(row)});root.append(legend)}root.append(create(doc,'div','kicker','Originating thread'),create(doc,'div','origin-title',origin.thread_title||'Not supplied'))}
    function incompleteChange(){return items.find(item=>state.decisions[item.id]==='change'&&!(state.notes[item.id]||'').trim())}
    async function copy(openZed){const incomplete=incompleteChange();if(incomplete){drawPlan(incomplete.id);const note=doc.querySelector('#note-'+hash(incomplete.id));if(note)note.classList.add('invalid');setStatus(`Add a change note for ${incomplete.id} before copying.`,true);return}const copied=await copyText(view,feedback);if(!copied){setStatus('Copy failed. The feedback is selected for manual copying.',true);return}setStatus(openZed?'Copied. Opening Zed Agent Panel; return to the titled thread manually.':'Copied. Paste into the originating thread.',false);if(openZed)view.setTimeout(()=>{view.location.href='zed://agent'},150)}
    drawOrigin();drawPlan();updateCount();
    if(restored&&restored.feedback){feedback.value=restored.feedback;setStatus('Locally restored review state.',false)}else{feedback.value=feedbackText(documentData,state);state.feedback=feedback.value;persist()}
    staleBanner.hidden=!state.stale;
    const filterButtons=Array.from(doc.querySelectorAll('[data-filter]'));filterButtons.forEach(button=>{button.onclick=()=>{activeFilter=button.dataset.filter;filterButtons.forEach(candidate=>candidate.setAttribute('aria-pressed',String(candidate===button)));drawPlan();updateCount()}});
    feedback.addEventListener('input',()=>{state.dirty=true;state.stale=false;staleBanner.hidden=true;persist()});
    doc.querySelector('#regenerate').onclick=()=>{feedback.value=feedbackText(documentData,state);state.feedback=feedback.value;state.dirty=false;state.stale=false;staleBanner.hidden=true;persist();setStatus('Feedback regenerated from current decisions.',false)};
    doc.querySelector('#copy-only').onclick=()=>copy(false);doc.querySelector('#copy-open').onclick=()=>copy(true);
    doc.querySelector('#reset').onclick=()=>{safeRemove(view,key);state.decisions={};state.notes={};state.verify={};items.forEach(item=>{state.decisions[item.id]='approve';state.notes[item.id]='';state.verify[item.id]=''});state.dirty=false;state.stale=false;staleBanner.hidden=true;drawPlan();updateCount();feedback.value=feedbackText(documentData,state);persist();setStatus('Local review state reset.',false)}
  }
  return{ACTIONS,decodePayload,storageKey,normalizeState,feedbackText,itemMatchesFilter,copyText,initialize};
});
