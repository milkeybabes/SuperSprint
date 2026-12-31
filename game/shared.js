;(()=>{
const rows=SHARED_ROWS;
const el=id=>document.getElementById('sc'+id);
let index=513;
function show(i){
 index=Math.max(0,Math.min(rows.length-1,i));
 const [ticks,score,mame,job,...cars]=rows[index];
 el('Slider').value=index+787;
 const card=(label,value)=>'<div>'+label+'<b>'+value+'</b></div>';
 el('Grid').innerHTML=card('MAME frame',index+787)+card('Driving updates',ticks)+
 card('Display · Python',score)+card('Display · MAME',mame)+
 cars.map(([x,y,l],j)=>card(['Blue','Red','Yellow','Green'][j]+' · '+l+' laps',x+' , '+y)).join('');
 const explain={
 'Foreground busy':'Driving continues while the previous redraw occupies the main program. This screen has no new pair check.',
 'Full redraw':'The display counter has wrapped. A full redraw starts and takes the next opportunity to check pairs.',
 'IRQ busy':'The old interrupt is finishing. Queued motion can appear on screen, but there is no new driving update.',
 'Wall + poll':'A wall sound and a routine sound request overlap. Watch the driving count on the next screen.',
 'Poll':'The cabinet checks in with the sound board.',
 'Coin prompt':'The scoreboard is updating the invitation to insert a coin.',
 'Score refresh':'The program is writing scores and lap digits.'};
 el('Why').textContent=(index===rows.length-1?'Blue completes lap four and wins.':explain[job]||'The driving update runs and the main program is available.')+
 (score===mame?'':' The two display readings differ here. All four cars still agree.');
}
el('Slider').oninput=()=>show(Number(el('Slider').value)-787);
el('Prev').onclick=()=>show(index-1);
el('Next').onclick=()=>show(index+1);
el('Pair').onclick=()=>show(1300-787);
el('Hold').onclick=()=>show(1412-787);
el('End').onclick=()=>show(rows.length-1);
el('Late').onclick=()=>{
 for(let n=1;n<=rows.length;n++){
  const i=(index+n)%rows.length;
  if(rows[i][1]!==rows[i][2]){show(i);break}
 }
};
show(index);
})();
