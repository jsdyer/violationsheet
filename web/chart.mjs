// Both series use one zero-based scale. Isolated observations retain a marker.
export function drawChart(chart, series, inspect) {
  const width = Math.max(240, chart.clientWidth);
  const height = 260;
  const left = 58, right = width-19, bottom = height-32, top = 15;
  const years = series[0].points.map(p => p.year);
  const values = series.flatMap(s => s.points.map(p => p.rate).filter(Number.isFinite));
  chart.replaceChildren();
  chart.onclick = null;
  if (!values.length) {
    chart.textContent = "No rates are available for this selection.";
    return () => {};
  }
  const max = Math.max(1, ...values);
  const step = 10 ** Math.floor(Math.log10(max/4));
  const ceiling = Math.ceil(max/4/step)*step*4;
  const x = year => left + (year-years[0])/(years.at(-1)-years[0] || 1)*(right-left);
  const y = rate => bottom - rate/ceiling*(bottom-top);
  function add(parent, type, attrs, text="") {
    const node = document.createElementNS("http://www.w3.org/2000/svg",type);
    for (const [k,v] of Object.entries(attrs)) node.setAttribute(k,v);
    if (text) node.textContent = text;
    parent.append(node);
    return node;
  }
  const svg = add(chart,"svg",{viewBox:`0 0 ${width} ${height}`,fill:"currentColor","font-size":13});
  for (let i=0;i<=4;i++) {
    const rate = i*ceiling/4;
    add(svg,"line",{x1:left,x2:right,y1:y(rate),y2:y(rate),stroke:"var(--line)"});
    add(svg,"text",{x:left-6,y:y(rate)+4,"text-anchor":"end"},rate.toLocaleString("en-CA"));
  }
  const ticks = width<420 ? 2 : width<700 ? 4 : 6;
  const labels = new Set(Array.from({length:ticks+1},(_,i)=>years[Math.round(i*(years.length-1)/ticks)]));
  for (const year of labels) add(svg,"text",{x:x(year),y:bottom+21,"text-anchor":"middle"},String(year));
  const cursor = add(svg, "line", {
    y1:top, y2:bottom, stroke:"currentColor", opacity:0.65, "stroke-width":1.5
  });
  for (const {points,label,regional} of series) {
    const color = regional ? "var(--comparison)" : "var(--lineplot)";
    let path="", pen="M";
    for (const p of points) {
      if (p.rate==null) {pen="M"; continue;}
      path += `${pen}${x(p.year)},${y(p.rate)} `;
      pen="L";
    }
    add(svg,"path",{d:path,fill:"none",stroke:color,"stroke-width":2.5,"stroke-dasharray":regional?"7 4":"none"});
    for (const p of points) {
      if (p.rate==null) continue;
      const mark = regional
        ? add(svg,"rect",{x:x(p.year)-2.5,y:y(p.rate)-2.5,width:5,height:5,fill:color})
        : add(svg,"circle",{cx:x(p.year),cy:y(p.rate),r:3,fill:color});
      add(mark,"title",{},`${label} · ${p.year} · ${p.rate.toLocaleString("en-CA")} per 100,000`);
    }
  }
  const rings = add(svg, "g", {"pointer-events":"none"});
  chart.onclick = event => {
    const bounds = svg.getBoundingClientRect();
    const position = (event.clientX - bounds.left) * width / bounds.width;
    const closest = years.reduce((best, year, i) =>
      Math.abs(x(year)-position) < Math.abs(x(years[best])-position) ? i : best, 0);
    inspect(closest);
  };
  return index => {
    const pos = x(years[index]);
    cursor.setAttribute("x1", pos);
    cursor.setAttribute("x2", pos);
    rings.replaceChildren();
    for (const {points,regional} of series) {
      if (points[index].rate == null) continue;
      add(rings,"circle",{cx:pos,cy:y(points[index].rate),r:5.5,fill:"var(--surface)",
        stroke:regional?"var(--comparison)":"var(--lineplot)", "stroke-width":3});
    }
  };
}
