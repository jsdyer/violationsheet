// Keep transformations separate from the DOM so they can be tested directly.

export function formatWhen(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value || "date not published");
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Vancouver",
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date).replace(/\./g, "");
}

export function shortService(name) {
  return String(name || "")
    .replace(/, British Columbia, Royal Canadian Mounted Police, municipal \[[^\]]+\]/, " RCMP")
    .replace(/, British Columbia, Royal Canadian Mounted Police, rural \[[^\]]+\]/, " RCMP, rural")
    .replace(/, British Columbia, municipal \[[^\]]+\]/, "")
    .replace(/ \[[^\]]+\]$/, "");
}

function fold(text) {
  return String(text || "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
}

export function matches(services, query) {
  const words = fold(query).split(/\s+/);
  return services.filter(s => words.every(w => fold(s.name.replace("Royal Canadian Mounted Police","Royal Canadian Mounted Police RCMP")).includes(w)));
}

export function findService(services, query) {
  if (!fold(query)) return null;
  return services.find(s => fold(s.name) === fold(query)) || matches(services, query)[0] || null;
}

export function nationalRates(totals, offence, year) {
  return totals.map(t => ({code:t.code,name:t.name,total:t.total,
    rate:t.values[offence]?.[year]?.[1] ?? null})).sort((a,b)=>(b.rate ?? -1)-(a.rate ?? -1));
}

export function pointsFor(sheet, serviceId, violationId) {
  const years = Array.isArray(sheet?.years) ? sheet.years : [];
  const bucket = sheet?.cells?.[serviceId]?.[violationId] || {};
  return years.map((year) => {
    const pair = bucket[String(year)];
    return {
      year: Number(year),
      incidents: pair && pair[0] != null && pair[0] !== "" ? Number(pair[0]) : null,
      rate: pair && pair[1] != null && pair[1] !== "" ? Number(pair[1]) : null,
    };
  });
}

export function publishedEnds(points) {
  const published = (points || []).filter((point) => point.incidents != null || point.rate != null);
  return {
    latest: published.at(-1) || null,
    previous: published.slice(0,-1).filter(p => p.rate != null).at(-1) || null,
  };
}

export function rateChange(latest, previous) {
  if (!latest || !previous || latest.rate == null || previous.rate == null || previous.rate === 0) return null;
  return (latest.rate - previous.rate) / previous.rate;
}

function number(value) {
  return new Intl.NumberFormat("en-CA", { maximumFractionDigits: 2 }).format(value);
}

export function describe(serviceName, violationName, latest, previous, regionalRate, region="British Columbia") {
  if (!latest) {
    return `StatCan did not publish ${violationName.toLowerCase()} for ${serviceName} in this extract. A missing year is not counted as zero.`;
  }
  const who = shortService(serviceName);
  const bits = [];
  if (latest.incidents == null) bits.push(`${who} reported no incident count for ${violationName.toLowerCase()} in ${latest.year}.`);
  else bits.push(`${who} reported ${number(latest.incidents)} ${violationName.toLowerCase()} incidents in ${latest.year}.`);
  if (latest.rate == null) bits.push("The rate per 100,000 was not published.");
  else bits.push(`The rate was ${number(latest.rate)} per 100,000.`);
  const change = rateChange(latest, previous);
  if (change == null) bits.push(previous?.rate === 0 ? `The rate in ${previous.year} was zero, so a percentage change cannot be calculated.` : "There are too few published rates to calculate a change.");
  else {
    const percent = `${number(Math.abs(change * 100))}%`;
    bits.push(change === 0
      ? `That rate is unchanged from ${previous.year}.`
      : `That rate is ${change > 0 ? "up" : "down"} ${percent} from ${previous.year}.`);
  }
  if (region && regionalRate != null) bits.push(`${region} recorded ${number(regionalRate)} per 100,000 that year.`);
  return bits.join(" ");
}

// Honour a requested year even when its value is zero or unavailable.
export function yearPosition(points, requested) {
  const position = points.findIndex(p => String(p.year) === String(requested));
  if (position >= 0) return position;
  const {latest} = publishedEnds(points);
  return latest ? points.indexOf(latest) : points.length - 1;
}
