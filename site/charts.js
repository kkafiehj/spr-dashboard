const entries = Object.entries(snapshot.values)
const series = entries.slice(1).map(([date,v],i)=>[date,v,v-entries[i][1]])
const [week,level,delta] = series.at(-1)
const fmt = (v,signed=false)=>(signed && v>0?'+':'')+(v/1000).toFixed(3)
const color = v=>v<0?'#b84c2a':'#08796c'
document.querySelector('#stats').innerHTML = `
<div>Inventory<b>${fmt(level)}</b><small>million barrels</small></div>
<div>Weekly change<b style="color:${delta<0?'#ffb596':'#85ebca'}">${fmt(delta,true)}</b><small>million barrels</small></div>
<div>Week ending ${week}<br><small>EIA release ${snapshot.release}</small></div>`
document.querySelector('#stamp').textContent='Last verified snapshot · '+snapshot.verified.slice(0,16).replace('T',' ')+' UTC'+
(Date.now()-Date.parse(snapshot.release)>9*86400000?' · Data may be delayed':'')
document.querySelector('tbody').innerHTML=series.slice().reverse().map(([d,v,c])=>
`<tr><td>${d}</td><td>${fmt(v)}</td><td>${fmt(c,true)}</td></tr>`).join('')

function draw(svg,change){
  const w=svg.clientWidth, step=(w-66)/series.length
  const values=series.map(row=>row[change?2:1]/1000)
  const unit=change?2:40
  const lo=Math.floor(Math.min(...values,change?0:252.4)/unit)*unit
  const hi=Math.ceil(Math.max(...values,change?0:252.4)/unit)*unit
  const x=i=>44+step*(i+.5), y=v=>20+184*(hi-v)/(hi-lo)
  svg.setAttribute('viewBox',`0 0 ${w} 248`)
  let html=''
  for(let tick=lo;tick<=hi;tick+=unit){
    html+=`<path stroke="${tick?'#dfe8e5':'#637879'}" d="M44 ${y(tick)}H${w-20}"/><text x="35" text-anchor="end" y="${y(tick)+4}">${tick}</text>`
  }
  if(!change){
    const line=values.map((v,i)=>x(i)+','+y(v)).join(' ')
    html+=`<polygon fill="#0a897712" points="${x(0)},204 ${line} ${x(values.length-1)},204"/>
    <polyline points="${line}" fill="none" stroke="#08796c" stroke-width="3"/>
    <circle cx="${x(values.length-1)}" cy="${y(values.at(-1))}" r="5" fill="#08796c"/>`
  }
  let last=-100
  values.forEach((v,i)=>{
    const date=series[i][0]
    if(x(i)-last>72 && x(i)<w-27){
      last=x(i)
      html+=`<text x="${last}" y="232" text-anchor="middle">${date.slice(0,7)}</text>`
    }
    if(change)html+=`<rect x="${x(i)-step*.4}" y="${Math.min(y(v),y(0))}" width="${step*.8}" height="${Math.abs(y(v)-y(0))}" fill="${color(v)}"/>`
    html+=`<rect x="${x(i)-step/2}" y="16" width="${step}" height="192" fill="transparent"><title>${date} · ${fmt(series[i][change?2:1],change)} million barrels</title></rect>`
  })
  svg.innerHTML=html
}
function render(){document.querySelectorAll('svg').forEach((s,i)=>draw(s,i===1))}
render()
window.addEventListener('resize',render)
