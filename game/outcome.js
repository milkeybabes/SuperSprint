;(()=>{
const rows=OUTCOME_DATA,el=id=>document.getElementById('oc'+id),bar=el('Range'),road=new Image()
const first=787,last=3040,inks=['#8ee8de','#ffbd77'],colors=['#4083ff','#ff7165','#ffda46','#65d79a']
let f=1303,animation=0,then=0,cursor=f,stopAt=last
function car(t,b,j){return rows[t-first][2+b*4+j]}
function view(id,b){
 const ctx=el(id).getContext('2d'),blue=car(f,b,0)
 const scale=1+3.8*Math.max(0,Math.min(1,(f-1265)/26,(1352-f)/32))
 const a=car(f,0,0),d=car(f,1,0)
 const left=Math.max(0,Math.min(512-512/scale,(a[0]+d[0])/128+16-256/scale))
 const top=Math.max(0,Math.min(384-384/scale,496-(a[1]+d[1])/128-192/scale-6))
 function pos(c){return [(16+c[0]/64-left)*scale*1.5,(496-c[1]/64-top)*scale*1.5]}
 ctx.fillStyle='#101921';ctx.fillRect(0,0,768,576)
 ctx.imageSmoothingEnabled=false
 if(road.naturalWidth)ctx.drawImage(road,-left*scale*1.5,-top*scale*1.5,768*scale,576*scale)
 ctx.fillStyle='rgba(7,14,23,.47)';ctx.fillRect(0,0,768,576)
 for(const j of [3,1,2,0]){
  const c=car(f,b,j),[x,y]=pos(c)
  ctx.strokeStyle=j===0?inks[b]:colors[j];ctx.lineWidth=j===0?5:3;ctx.globalAlpha=j===0?1:.65;ctx.beginPath()
  for(let t=Math.max(first,f-55);t<=f;t++)ctx.lineTo(...pos(car(t,b,j)))
  ctx.stroke();ctx.globalAlpha=1
  const z=9+3*scale
  ctx.save();ctx.translate(x,y);ctx.rotate(-c[2]*Math.PI/16);ctx.scale(z,z)
  ctx.beginPath();ctx.moveTo(1.21,0);ctx.lineTo(-.9,-.72);ctx.lineTo(-.56,0);ctx.lineTo(-.9,.72);ctx.closePath()
  ctx.lineWidth=.32;ctx.strokeStyle='#09131b';ctx.stroke();ctx.fillStyle=colors[j];ctx.fill();ctx.lineWidth=.075;ctx.strokeStyle='white';ctx.stroke();ctx.restore()
 }
 el(b?'B':'A').textContent=blue[5]+' / 4 laps'
 el(id+'Stats').textContent='Blue '+blue[3]+' · Yellow '+car(f,b,2)[3]
}
function plot(){
 const ctx=el('Plot').getContext('2d'),x=t=>55+1080*(t-first)/(last-first),y=v=>153-2.22*(v-2)
 ctx.fillStyle='#15232e';ctx.fillRect(0,0,1160,182);ctx.font='17px monospace'
 for(let l=0;l<=4;l++){
  const h=y(2+15*l);ctx.fillStyle='#b7ccd3';ctx.fillText(l,22,h+6);ctx.fillStyle='#37505c';ctx.fillRect(55,h,1080,1)
 }
 for(const b of [0,1]){
  ctx.beginPath();ctx.strokeStyle=inks[b];ctx.lineWidth=3
  for(let t=first;t<=last;t++)ctx.lineTo(x(t),y(car(t,b,0)[4]))
  ctx.stroke();ctx.fillStyle=inks[b];ctx.beginPath();ctx.arc(x(f),y(car(f,b,0)[4]),6,0,2*Math.PI);ctx.fill()
 }
 ctx.fillStyle='white';ctx.fillRect(x(f),10,2,146)
 for(const t of [787,1300,1470,2011,2595,3040])ctx.fillText(t,x(t)-19,176)
}
function draw(n){
 f=Math.min(last,Math.max(first,Math.floor(n)));bar.value=f
 const [w,g]=rows[f-first]
 el('Frame').textContent='Frame '+f+' · Wheel '+w+' · Pedal '+g
 view('Left',0);view('Right',1);plot()
 el('Story').textContent=f<1300?'Same route, same controls. Watch Yellow as Blue approaches from below.':f===1300?'Yellow changes speed only on the right. The cars still line up exactly.':f===1301?'Both Yellow speeds now read 2048. Their travel angles differ by 80 internal units.':f===1302?'Blue’s positions first differ by ¼ pixel horizontally and 2 pixels vertically.':f===1303?'The knock slows Blue on the left. On the right Blue carries on at full recorded speed for this frame.':f<1435?'The same steering takes the cars along different lines. Follow the two trails into the bend.':f<1470?'The extra check puts Blue across the lap line first. Your original Blue is still on lap one.':f<2011?'Both have completed one lap. The wheel movements were recorded for the route on the left.':f<3040?'Blue keeps advancing on the left. The other run has yet to complete lap two.':'Your race ends in a win. At the same instant the other Blue has one lap and the three drones have three each.'
}
function stop(){cancelAnimationFrame(animation);animation=0;el('Play').textContent='Play'}
function jump(t){stop();draw(t)}
function tick(now){
 const speed=cursor>=1294&&cursor<1312?4:cursor>=1312&&cursor<1330?18:120
 cursor=Math.min(stopAt,cursor+Math.min(100,now-then)*speed/1000);then=now
 if(Math.floor(cursor)!==f)draw(cursor)
 if(cursor>=stopAt)stop();else animation=requestAnimationFrame(tick)
}
function start(end){stopAt=end;cursor=f;then=performance.now();el('Play').textContent='Pause';animation=requestAnimationFrame(tick)}
el('Play').onclick=()=>{if(animation)return stop();if(f===last)draw(first);start(last)}
el('Replay').onclick=()=>{jump(1294);start(1328)}
el('Prev').onclick=()=>jump(f-1);el('Next').onclick=()=>jump(f+1);bar.oninput=()=>jump(+bar.value)
for(const [k,n] of Object.entries({Check:1300,Split:1302,Hit:1303,First:1435,Lap:2011,Finish:3040}))el(k).onclick=()=>jump(n)
el('Plot').onclick=e=>{const r=el('Plot').getBoundingClientRect();jump(Math.round(first+((e.clientX-r.left)*1160/r.width-55)*(last-first)/1080))}
road.onload=()=>draw(f);road.src='data:image/png;base64,'+data[2].pic;draw(f)
})();
