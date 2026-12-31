const entries = Object.entries(snapshot.values)
const series = entries.slice(1).map(([date,v],i)=>[date,v,v-entries[i][1]])
const [week,level,delta] = series.at(-1)
const fmt = (v,signed=false,decimals=3)=>(signed && v>0?'+':'')+(v/1000).toFixed(decimals)
const color = v=>v<0?'#b84c2a':'#08796c'
document.querySelector('#stats').innerHTML = `
<div>Inventory<b>${fmt(level,false,1)}</b><small>million barrels</small></div>
<div>Weekly change<b style="color:${delta<0?'#ffb596':'#85ebca'}">${fmt(delta,true,1)}</b><small>million barrels</small></div>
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
  const height = change ? 372 : 248
  const plotBottom = height - 44
  const x=i=>44+step*(i+.5), y=v=>20+(plotBottom-20)*(hi-v)/(hi-lo)
  svg.setAttribute('viewBox',`0 0 ${w} ${height}`)
  let html=''
  for(let tick=lo;tick<=hi;tick+=unit){
    html+=`<path stroke="${tick?'#dfe8e5':'#637879'}" d="M44 ${y(tick)}H${w-20}"/><text x="35" text-anchor="end" y="${y(tick)+4}">${tick}</text>`
  }
  if(!change){
    const thresholdY = y(252.4)
    html += `<path stroke="#a14d26" stroke-dasharray="5 4" d="M44 ${thresholdY}H${w-20}"/>
    <text x="49" y="${thresholdY-6}" fill="#914520">252.4 · Drawdown threshold</text>`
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
      html+=`<text x="${last}" y="${height-16}" text-anchor="middle">${date.slice(0,7)}</text>`
    }
    if(change)html+=`<rect x="${x(i)-step*.4}" y="${Math.min(y(v),y(0))}" width="${step*.8}" height="${Math.abs(y(v)-y(0))}" fill="${color(v)}"/>`
    html+=`<rect x="${x(i)-step/2}" y="16" width="${step}" height="${plotBottom-12}" fill="transparent"><title>${date} · ${fmt(series[i][change?2:1],change)} million barrels</title></rect>`
  })
  svg.innerHTML=html
}

const fuel = fuelSnapshot.values
const fuelRows = document.querySelector('#fuel-rows')
const fuelDate = fuel.at(-1)[0]
const [fuelWeek, gasoline, diesel] = fuel.at(-1)
const fuelPrice = value => '$' + value.toFixed(3)
document.querySelector('#fuel-date').textContent =
  'Latest observation: ' + fuelWeek + (fuelSnapshot.gasolineRelease === fuelSnapshot.dieselRelease
    ? ' · EIA release: ' + fuelSnapshot.gasolineRelease
    : ' · EIA releases: gasoline ' + fuelSnapshot.gasolineRelease + ', diesel ' + fuelSnapshot.dieselRelease)
document.querySelector('#fuel-key').innerHTML = `
<p><strong><span class="swatch"></span>Regular gasoline</strong>${fuelPrice(gasoline)} per gallon</p>
<p><strong><span class="swatch diesel"></span>On-highway diesel</strong>${fuelPrice(diesel)} per gallon</p>`
fuelRows.innerHTML = fuel.slice().reverse().map(([date, gas, diesel]) =>
  `<tr><td>${date}</td><td>${fuelPrice(gas)}</td><td>${fuelPrice(diesel)}</td></tr>`).join('')

function drawFuel(svg) {
  const width = svg.clientWidth
  const step = (width - 66) / fuel.length
  const values = fuel.flatMap(([, gas, diesel]) => [gas, diesel])
  const low = Math.floor(Math.min(...values))
  const high = Math.ceil(Math.max(...values))
  const x = i => 44 + step * (i + .5)
  const y = value => 20 + 204 * (high - value) / (high - low)
  svg.setAttribute('viewBox', `0 0 ${width} 268`)
  let markup = ''
  for (let tick = low; tick <= high; tick++) {
    markup += `<path stroke="#dfe8e5" d="M44 ${y(tick)}H${width-20}"/>
      <text x="35" y="${y(tick)+4}" text-anchor="end">$${tick}</text>`
  }
  for (const [column, color, dash] of [[1, '#08796c', 'none'], [2, '#a14d26', '6 4']]) {
    const points = fuel.map((row, i) => `${x(i)},${y(row[column])}`).join(' ')
    markup += `<polyline points="${points}" fill="none" stroke="${color}" stroke-width="2.5"
      stroke-dasharray="${dash}" stroke-linejoin="round"/>`
  }
  let lastLabel = -100
  fuel.forEach(([date, gas, diesel], i) => {
    if (x(i) - lastLabel > 72 && x(i) < width - 27) {
      lastLabel = x(i)
      markup += `<text x="${lastLabel}" y="251" text-anchor="middle">${date.slice(0,7)}</text>`
    }
    markup += `<rect x="${x(i)-step/2}" y="16" width="${step}" height="212" fill="transparent">
      <title>${date} · Gasoline ${fuelPrice(gas)} · Diesel ${fuelPrice(diesel)}</title></rect>`
  })
  svg.innerHTML = markup
}

function render() {
  draw(document.querySelector('#reserve-chart'), false)
  draw(document.querySelector('#change-chart'), true)
  drawFuel(document.querySelector('#fuel-chart'))
}
render()
window.addEventListener('resize', render)
