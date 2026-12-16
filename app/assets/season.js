// The liturgical seasons and their colours, as shared by the Roman Catholic calendar and Anglican Common Worship.
// Seasons only (no feasts):
//   Advent         Advent Sunday – Dec 24            violet
//   Christmas      Dec 25 – the Baptism of the Lord   white
//   Ordinary Time  until Shrove Tuesday               green
//   Lent           Ash Wednesday – the Saturday before Palm Sunday   violet
//   Holy Week      Palm Sunday – Holy Saturday        red
//   Easter         Easter Day – the Saturday before Pentecost        white
//   Pentecost      the Day of Pentecost               red
//   Ordinary Time  until the eve of Advent Sunday     green

const DAY = 864e5;
const dayNum = (y, m, d) => Math.round(Date.UTC(y, m - 1, d) / DAY);   // whole days, free of time zones and clock changes

// Easter Day (Gregorian), by the anonymous computus
function easterDay(y) {
  const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25),
        g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4,
        l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
  return dayNum(y, Math.floor((h + l - 7 * m + 114) / 31), (h + l - 7 * m + 114) % 31 + 1);
}
const weekday = n => ((n % 7) + 7 + 4) % 7;                 // 0 = Sunday (day 0, 1 Jan 1970, was a Thursday)
const adventSunday = y => { const x = dayNum(y, 12, 25); return x - (weekday(x) || 7) - 21; };   // the fourth Sunday before Christmas
const baptismOfTheLord = y => { const e = dayNum(y, 1, 6); return e + (7 - weekday(e) || 7); };    // the Sunday after 6 January

// → { name, colour } for a Date (its local calendar day)
function seasonOf(date) {
  const y = date.getFullYear(), n = dayNum(y, date.getMonth() + 1, date.getDate());
  if (n >= adventSunday(y)) return n < dayNum(y, 12, 25) ? { name: "Advent", colour: "violet" } : { name: "Christmas", colour: "white" };
  if (n <= baptismOfTheLord(y)) return { name: "Christmas", colour: "white" };
  const E = easterDay(y);
  if (n < E - 46) return { name: "Ordinary Time", colour: "green" };
  if (n < E - 7) return { name: "Lent", colour: "violet" };
  if (n < E) return { name: "Holy Week", colour: "red" };
  if (n < E + 49) return { name: "Easter", colour: "white" };
  if (n === E + 49) return { name: "Pentecost", colour: "red" };
  return { name: "Ordinary Time", colour: "green" };
}

// the accent for each colour, on the dark and the light page (white is shown as gold: it would vanish on paper)
const SEASON_ACCENT = {
  violet: { dark: "#a98bc9", light: "#6b4a8f" },
  white:  { dark: "#d6aa5e", light: "#9a7322" },
  green:  { dark: "#8fae79", light: "#4f6d43" },
  red:    { dark: "#d65a45", light: "#a8392b" },
};

if (typeof module !== "undefined") module.exports = { seasonOf, easterDay, SEASON_ACCENT };
